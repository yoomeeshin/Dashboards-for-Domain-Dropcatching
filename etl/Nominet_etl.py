"""
Nominet ETL Pipeline - Processes Nominet bot log files.

"""
import pandas as pd
import numpy as np
from util import insert_data
from pathlib import Path
from datetime import datetime
import json
import re
import hashlib
from db_connection import get_engine


engine = get_engine()


def write(folder_path, bot, connection, opening_time):
    """
    Processes a list of JSONL files and writes bot-specific tables, based on table names retrieved from the BOT_TABLE for a given bot.

    Args:
        folder_path: Folder for all files to be uploaded.
        bot (str): Bot identifier to fetch bot-specific table names.
        connection (object): Database connection object (SQLAlchemy).
        opening_time (datetime): opening time of the registry

    Database Tables Populated:
        - domain_drop_time: Stores the drop time for each domain, used as the reference timestamp for comparing attempts against the drop moment.
        - success:Stores timestamps of successful create commands, used to compute success rate, attempts per success, and daily success distributions.
        - attempts: Stores all create attempt commands with timestamps and RTT values, used to compute median RTT, success rate, attempts per success, and RTT histograms.
        - audit:Tracks input file paths processed each day for ETL auditability and compliance verification.
        - error: Stores each type of error message with its count and latest timestamp, used to populate the dashboard’s error table.
        - domain: Stores each domain’s total attempts, success status, and date, used to calsculate success rate and attempts-per-success.
        - success_fail_drop_time:Stores the timing difference between each attempt and the domain’s drop time, along with whether the domain eventually succeeded. Used for “Successful vs Failed Creates Around Drop Time” charts.
        - domain_event: Stores domain level counts of command events per day, used to populate the domain event visual.
        - workers: Stores average RTT per worker/thread based on create-send events, used to monitor worker timing performance.
        - domain_log: Maps each domain to its exported JSON log file, enabling quick access to detailed per-domain logs for debugging.

    Raises:
        ValueError: If no entry is found for the given bot.
        ValueError: If the file path does not lead to a json file.
    """


    # --- Folder setup ---
    logFileFolder = Path(folder_path, "Input", "Nominet_Log_Files")
    sorted_logFileFolder = sorted(logFileFolder.rglob("*.txt"))

    # --- Define message types ---
    target_msgs = {
        "domain created by us",
        "send create async",
        "received create response",
        "connection error",
        "create error",
        "count release for"
    }

    filtered_rows = []

    # --- Parse and filter JSON lines ---
    for file_path in sorted_logFileFolder:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as file:
            for line in file:
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue
                msg_val = data.get("msg", "").strip().lower()
                if msg_val in target_msgs:
                    data["file_path"] = str(file_path)
                    filtered_rows.append(data)

    print(f"Total rows kept with matching 'msg': {len(filtered_rows)}")

    # --- Normalize keys ---
    for row in filtered_rows:
        if "domains" in row and isinstance(row["domains"], str):
            row["domain"] = row.pop("domains")
        elif "DOMAIN" in row and isinstance(row["DOMAIN"], str):
            row["domain"] = row.pop("DOMAIN")
        if "domain" not in row:
            row["domain"] = None
        
        
        if "Command Send Time Unix" in row:
            row["command_send_time_unix"] = row.pop("Command Send Time Unix")
        if "Command Send Time" in row:
            row["command_send_time"] = row.pop("Command Send Time")
        if "Command received Time" in row:
            row["command_received_time"] = row.pop("Command received Time")
        if "Command received time UNIX" in row:
            row["command_received_time_unix"] = row.pop("Command received time UNIX")
        if "RESPONSE" in row:
            row["response"] = row.pop("RESPONSE")
        
        # ---  Normalize drop time key (any capitalization variant like dropTIme, DropTime) ---
        for key in list(row.keys()):
            if key.lower() == "droptime":
                row["drop_time"] = row.pop(key)

    # --- Build DataFrame ---
    json_data = pd.DataFrame(filtered_rows)
    json_data["msg"] = json_data["msg"].str.lower()

    # --- Timestamp conversions ---
    json_data["command_send_time_unix_converted"] = pd.to_datetime(
        json_data["command_send_time_unix"], unit="ns", errors="coerce"
    )
    json_data["command_received_time_unix_converted"] = pd.to_datetime(
        json_data["command_received_time_unix"], unit="ns", errors="coerce"
    )
    json_data["datetime"] = pd.to_datetime(json_data["ts"], unit="s", errors="coerce")
    json_data["date"] = json_data["datetime"].dt.date
    json_data["bot"] = bot
    

    #
    # ===================== Drop Time DB =====================
    #

    drop_df = json_data[json_data["msg"].str.contains("count release for", case=False, na=False)].copy()
    
    #this step is useless actually
    for col in list(drop_df.columns):
        if col.lower() == "droptime":
            drop_df.rename(columns={col: "drop_time"}, inplace=True)


    # 4Keep only domain and drop_time columns
    drop_df = drop_df[["domain", "drop_time"]].dropna(subset=["domain"])

    # if multiple entries per domain → take latest drop_time
    drop_df = (
        drop_df.sort_values("drop_time", ascending=False)
            .drop_duplicates(subset=["domain"], keep="first")
            .reset_index(drop=True)
    )
    
    #add the bot for schema
    drop_df["bot"] = "Nominet"
    drop_df.rename(columns={"drop_time": "droptime"}, inplace=True)

    # Insert into DB
    print("Inserting into Drop Time table...")
    try:
        insert_data(
            "domain_drop_time",
            connection,
            drop_df[["domain", "bot", "droptime"]],
            ["domain"]
        )
        print("success_fail_drop_time inserted successfully!\n")
    except Exception as e:
        print(f"Failed Drop Time Table insert: {e}\n")

    #
    # ===================== SUCCESS DB =====================
    #
    success_df = json_data[json_data["msg"].str.contains("domain created by us", na=False)].copy()
    success_df["hours_from_opening"] = (success_df["datetime"] - opening_time).dt.total_seconds() / 3600
    
    print("Inserting into SUCCESS table...")
    try:
        insert_data("success", connection, success_df[["bot", "ts", "date", "hours_from_opening"]], ["bot", "ts", "date"])
        print("SUCCESS table insert OK\n")
    except Exception as e:
        print(f"Failed SUCCESS insert: {e}\n")

    #
    # ===================== ATTEMPTS DB =====================
    #
    send_df = json_data[json_data["msg"].str.contains("send create async", na=False)].copy()
    send_df["rtt_ms"] = (
        send_df["command_received_time_unix_converted"] - send_df["command_send_time_unix_converted"]
    ).dt.total_seconds() * 1000
    send_df["hours_from_opening"] = (send_df["datetime"] - opening_time).dt.total_seconds() / 3600

    attempts_df = send_df[["bot", "ts", "date", "hours_from_opening", "rtt_ms"]].rename(columns={"rtt_ms": "rtt"})

    print("Inserting into ATTEMPTS table...")
    try:
        insert_data("attempts", connection, attempts_df, ["bot", "ts", "date"])
        print("ATTEMPTS table insert OK\n")
    except Exception as e:
        print(f"Failed ATTEMPTS insert: {e}\n")

    #
    # ===================== AUDIT DB =====================
    #
    audit_df = json_data.groupby("date", as_index=False).agg({"file_path": "first"})
    audit_df["file_path"] = audit_df["file_path"].astype(str).str.replace(
        r"^.*Nominet_Log_Files[\\/]", "", regex=True
    )
    audit_df["bot"] = bot

    print("Inserting into AUDIT table...")
    try:
        insert_data("audit", connection, audit_df, ["file_path"])
        print("AUDIT table insert OK\n")
    except Exception as e:
        print(f"Failed AUDIT insert: {e}\n")

    #
    # ===================== ERROR DB =====================
    #
    err_df = json_data[json_data["level"].str.lower() == "error"].copy()

    def parse_error_info(err_text):
        if not isinstance(err_text, str):
            return pd.Series([None, None])
        match = re.search(r"result code (\d+):\s*(.*)", err_text)
        if match:
            return pd.Series([match.group(1), match.group(2)])
        return pd.Series([None, None])

    err_df[["error_id", "description"]] = err_df["error"].apply(parse_error_info)
    err_df["count"] = err_df.groupby(["description", "date", "bot"])["description"].transform("count")

    latest_error_df = (
        err_df.sort_values("datetime", ascending=False)
        .drop_duplicates(subset=["description"], keep="first")
        [["datetime", "date", "description", "error_id", "count", "bot"]]
        .rename(columns={"datetime": "latest_timestamp"})
    )

    print("Inserting into ERROR table...")
    try:
        insert_data("error", connection, latest_error_df, ["description", "date", "bot"])
        print("ERROR table insert OK\n")
    except Exception as e:
        print(f"Failed ERROR insert: {e}\n")

    #
    # ===================== DOMAIN DB =====================
    #
    attempt_counts = (
        send_df.groupby(["domain", "date", "bot"], as_index=False).agg(attempts=("msg", "count"))
    )
    success_domains = json_data[
        json_data["msg"].str.contains("domain created by us", na=False)
    ][["domain", "date", "bot"]].drop_duplicates()

    domain_df = pd.merge(
        attempt_counts, success_domains.assign(is_success=True), on=["domain", "date", "bot"], how="left"
    ) 
    domain_df["is_success"] = domain_df["is_success"].fillna(False).astype(bool)

    print("Inserting into DOMAIN table...")
    try:
        insert_data("domain", connection, domain_df, ["domain", "date", "bot"])
        print("DOMAIN table insert OK\n")
    except Exception as e:
        print(f"Failed DOMAIN insert: {e}\n")



    #
    # ===================== Success_Fail Drop Time DB =====================
    #
    #create a dict for easy mapping
    drop_time_map = pd.read_sql("SELECT domain, droptime FROM domain_drop_time WHERE bot = 'Nominet'", engine)
    drop_time_map = drop_time_map.set_index('domain')['droptime'].to_dict()

    domain_success_map = pd.read_sql("SELECT domain, is_success FROM domain WHERE bot = 'Nominet'", engine)
    domain_success_map = domain_success_map.set_index('domain')['is_success'].to_dict()

    # map each domain to its drop time
    json_data["drop_time"] = json_data["domain"].map(drop_time_map)
    json_data["is_success"] = json_data["domain"].map(domain_success_map)

    # calculate the time difference between send timing and domain drop time (the units here are in ms)
    json_data["ts_diff_drop_time"] = ((json_data["ts"]) - (json_data["drop_time"])) * 1000

    # Define command_type column based on msg to make it easy to filter in the next step
    json_data["command_type"] = json_data["msg"].apply(
        lambda x: "successful create" if "domain created by us" in x
        else "create" if "send create async" in x
        else "failed create" if "create error" in x
        else "general"
    )

    # filter sucessful send creates
    # ------------ IMPORTANT TO TAKE NOTE OF ------------
    # commands with message "create error" do not contain domain field. There is no way for us to track it as well.
    success_fail_drop_time = json_data[
        json_data["command_type"].isin(["create"])
    ][["command_type", "ts_diff_drop_time", "bot", "date", "is_success"]].copy()

    success_fail_drop_time = json_data[
        (json_data['command_type'] == 'create') &
        (json_data['ts_diff_drop_time'].notna()) &
        (json_data['bot'].notna()) &
        (json_data['date'].notna()) &
        (json_data['is_success'].notna())
    ][['is_success', 'ts_diff_drop_time', 'bot', 'date','command_type']]
    
    success_fail_drop_time["event_id"] = success_fail_drop_time.apply(
        lambda x: hashlib.md5(
            f"{x['bot']}_{x['command_type']}_{x['date']}_{x.name}".encode()
        ).hexdigest(),
        axis=1
    )
    
    
    print("🟡 Inserting into success_fail_drop_time table...")
    try:
        insert_data(
            "success_fail_drop_time",
            connection,
            success_fail_drop_time[["event_id", "is_success", "ts_diff_drop_time", "bot", "date"]],
            ["event_id"]
        )
        print("success_fail_drop_time inserted successfully!\n")
    except Exception as e:
        print(f"❌ Failed success_fail_drop_time insert: {e}\n")


        
    #
    # ===================== DOMAIN_EVENT DB =====================
    #
    print("Preparing DOMAIN_EVENT table...")

    # Filter rows that have valid domain + command_type
    domain_event_df = json_data[json_data["domain"].notna()].copy()

    # Ensure 'command_type' exists (some may not be filled from above)
    # We'll classify them similarly to success_fail_drop_time section
    domain_event_df["command_type"] = domain_event_df["msg"].apply(
        lambda x: "successful create" if isinstance(x, str) and "domain created by us" in x.lower()
        else "create" if isinstance(x, str) and "send create async" in x.lower()
        else "connection error" if isinstance(x, str) and "connection error" in x.lower()
        else "create error" if isinstance(x, str) and "create error" in x.lower()
        else "release" if isinstance(x, str) and "count release for" in x.lower()
        else None
    )

    # Keep only meaningful rows
    domain_event_df = domain_event_df[domain_event_df["command_type"].notna()]

    # Add a 'time' column extracted from datetime
    domain_event_df["time"] = domain_event_df["datetime"].dt.time

    # Group by domain, command_type, and date
    domain_event = (
        domain_event_df
        .groupby(["domain", "command_type", "date"], as_index=False)
        .size()
        .rename(columns={"size": "count"})
    )

    # Add bot column for schema consistency
    domain_event["bot"] = bot

    # Reorder columns for clarity
    domain_event = domain_event[["bot", "domain", "command_type", "date", "count"]]

    print("Inserting into DOMAIN_EVENT table...")
    try:
        insert_data("domain_event", connection, domain_event, ["bot", "domain", "date", "command_type"])
        print("DOMAIN_EVENT table insert OK\n")
    except Exception as e:
        print(f"Failed DOMAIN_EVENT insert: {e}\n")


    #
    # ===================== WORKERS DB =====================
    #
    send_df["thread_num"] = pd.to_numeric(send_df["thread"], errors="coerce").fillna(-1).astype(int)
    send_df["worker"] = np.where(
        send_df["thread_num"] >= 0,
        send_df["thread_num"].map(lambda n: f"Thread-{n:02d}"),
        "Thread-NA",
    )

    worker_df = send_df.groupby(["date", "bot", "worker"], as_index=False).agg(mean_rtt=("rtt_ms", "mean"))
    worker_df["mean_rtt"] = worker_df["mean_rtt"].round(3)
    # print(worker_df.head())
    print("🟡 Inserting into WORKER table...")
    try:
        insert_data("workers", connection, worker_df, ["date", "bot", "worker"])
        print("WORKER table insert OK\n")
    except Exception as e:
        print(f"Failed WORKER insert: {e}\n")



    # ===================== Domain Event DB =====================
    #
    domain_event_df = json_data[json_data["domain"].notna()][["domain", "command_type", "date", "datetime"]]
    domain_event_df['time'] = domain_event_df['datetime'].dt.time
    domain_event = (
        domain_event_df
        .groupby(['domain', 'command_type', 'date'])
        .size()
        .reset_index(name='count')
    )
    domain_event['bot'] = bot
    print('writing into domain_event table')
    insert_data('domain_event', connection, domain_event, ['bot', 'domain', 'date', 'command_type'])


    #
    # ===================== DOMAIN_LOG DB =====================
    # Probably have to make consistent
    run_date = pd.Timestamp.today().strftime("%Y-%m-%d")
    output_folder = Path(folder_path, "Output", "Nominet_Domain_Log_Files")
    output_folder.mkdir(parents=True, exist_ok=True)

    domain_log_entries = []
    for domain in json_data["domain"].dropna().unique():
        domain_rows = json_data[json_data["domain"] == domain]
        output_path = output_folder / f"{domain}_{run_date}.json"
        domain_rows.to_json(output_path, orient="records", lines=True)
        domain_log_entries.append({"name": domain, "outputfilepath": str(output_path)})

    domain_log_df = pd.DataFrame(domain_log_entries)
    domain_log_df = domain_log_df.rename(columns={"outputfilepath": "output_file_path"})
    print("Inserting into DOMAIN_LOG table...")
    try:
        insert_data("domain_log", connection, domain_log_df, ["name","output_file_path"])
        print("DOMAIN_LOG table insert OK\n")
    except Exception as e:
        print(f"Failed DOMAIN_LOG insert: {e}\n")

    print("Finished ETL process for", bot)
    print("=====================================\n")


# --- Test Run ---
if __name__ == "__main__":
    opening_time = pd.NaT
    write(".", "Nominet", engine, opening_time)
