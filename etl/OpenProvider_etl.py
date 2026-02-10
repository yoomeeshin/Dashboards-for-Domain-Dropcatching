"""
OpenProvider ETL Pipeline - Processes OpenProvider bot log files.

"""
import pandas as pd, json
import numpy as np
from util import insert_data
from pathlib import Path
from datetime import datetime
import hashlib
from db_connection import get_engine


engine = get_engine()

# This is the main function to process and write data
def write(folder_path, bot, connection, opening_time):
    """
    Processes raw registry log files and populates the relevant ETL tables for this bot.
    
    Args:
        folder_path: Folder for all files to be uploaded
        bot (str): Bot identifier to fetch bot-specific table names
        connection (object): Database connection object (SQLAlchemy)
        opening_time (datetime): opening time of the registry
        closing_time (datetime): closing time of the registry

    Database Tables Populated:
        - success: Stores timestamps of successful create commands, used to compute success rate, attempts per success, and daily success distributions.
        - attempts: Stores all create attempt commands, including timestamps and RTT metrics, used to compute median RTT, success rate, attempts per success, and RTT histograms.
        - audit: Tracks input file paths processed each day for ETL auditability and compliance verification.
        - error: Stores each type of error message with its count and latest timestamp, used to populate the dashboard’s error table.
        - domain: Stores each domain’s total attempts, success status, and date, used to calculate success rate and attempts-per-success.
        - domain_event: Stores domain level counts of command events per day, used to populate the domain event visual.
        - domain_drop_time: Stores the drop time for each domain, used as the reference timestamp for comparing attempts against the drop moment.
        - success_fail_drop_time: Stores the timing difference between each attempt and the domain’s drop time, along with whether the attempt succeeded, used for “Successful vs Failed Creates Around Drop Time” charts.
        - whois: Stores WHOIS command times and availability results for each domain, used to analyse WHOIS accuracy and timing.
        - domain_log: Maps each domain to its exported JSON log file, enabling quick access to detailed per-domain logs for debugging.

    Raises:
        ValueError: If no entry is found for the given bot.
        ValueError: If the file path does not lead to a json file.
    """

    # Reading all json from json files into a dataframe
    FOLDER = Path(folder_path, 'Input', 'OpenProvider_Log_Files') 
    paths = sorted(FOLDER.glob("*.txt"))

    records = []
    print("Starting ETL Process for OpenProvider")
    print("Reading JSON files from:", FOLDER)
    for fp in paths:
        with fp.open(encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                # lines are JSON objects per README
                try:
                    row = json.loads(line)
                except Exception:
                    # skip malformed lines but keep going
                    continue
                row['file_path'] = str(fp)      # keep original path for audit
                if row:
                    records.append(row)

    if not records:
        # No logs to process; still leave graceful prints
        print("No log lines found under", FOLDER)
        return

    json_df = pd.DataFrame(records)
    json_df = json_df.sort_values(by="ts")

    # Prepare the dataset
    json_df['date'] = pd.to_datetime(json_df['ts'], unit='s', errors='coerce').dt.date
    json_df['datetime'] = pd.to_datetime(json_df['ts'], unit='s', errors='coerce')
    json_df['bot'] = bot
    json_df = json_df.sort_values(by="ts")


    # --- ADDED/UPDATED (OpenProvider README):
    # Normalize message into a string column to make matching easier with the README phrasing.
    json_df["msg_str"] = json_df["msg"].astype(str)



    # storing rtt into the original dataframe so that we can store the rtt fields under the create column
    # NOTE: OpenProvider logs don't include explicit send/receive timestamps; keep column and set NaN for attempts.
    # As discussed with Meelan, Approx RTT = Time success comamnd - Time create sent command
    # create_sent = json_df[json_df["msg_str"].str.contains(r"^\s*Sending Create for", case=False, na=False)][
    #     ["domain", "ts", "datetime"]
    # ].rename(columns={"ts": "ts_create", "datetime": "datetime_create"})

    # create_success = json_df[json_df["msg_str"].str.contains(r"^\s*Create Successful for", case=False, na=False)][
    #     ["domain", "ts", "datetime"]
    # ].rename(columns={"ts": "ts_success", "datetime": "datetime_success"})

    # # Merge by domain (inner join: only domains that have both events)
    # rtt_df = pd.merge(create_sent, create_success, on="domain", how="inner")

    # # Compute RTT (in seconds)
    # rtt_df["rtt"] = (rtt_df["ts_success"] - rtt_df["ts_create"])*1000



    # Ensure there is a 'domain' column; README shows domain field present on create logs.
    if "domain" not in json_df.columns:
        json_df["domain"] = pd.NA

    # ----------------------------
    # success table
    # ----------------------------
    # success_df stores the create commands that were successful. This is stored in the database.
    # Per README: success lines look like:  msg: "Create Successful for", with domain.
    success_df = json_df[json_df["msg_str"].str.contains(r"^\s*Create Successful", case=False, na=False)].copy()
    success_df["hours_from_opening"] = (success_df["datetime"] - opening_time).dt.total_seconds() / 3600
    success_df["bot"] = bot
    print('Writing data into success')
    if not success_df.empty:
        insert_data('success', connection, success_df[["bot", "ts", "date", "hours_from_opening"]], ['bot', 'ts', 'date'])
    else:
        print("No successful creates found, skipping insert for success table.")



    # ----------------------------
    # attempts table
    # ----------------------------
    # attempts_df stores all create commands that were sent in the logs file. This is stored in the database.
    # Per README: attempts use: msg: "Sending Create for", with domain
    attempts_df = json_df[json_df["msg_str"].str.contains(r"^\s*Sending Create", case=False, na=False)].copy()
    attempts_df["hours_from_opening"] = (attempts_df["datetime"] - opening_time).dt.total_seconds() / 3600
    attempts_df["bot"] = bot

    # Merge attempts with success by domain (left join: keep all attempts)
    attempts_df = attempts_df.merge(success_df, on="domain", how="left", suffixes=('', '_success'))

    # Compute RTT (difference in seconds between success and attempt)
    attempts_df["rtt"] = (attempts_df["ts_success"] - attempts_df["ts"]) * 1000
    attempts_df["rtt"] = attempts_df["rtt"].fillna(0)


    print('Writing data into attempts')
    if not attempts_df.empty:
        insert_data('attempts', connection, attempts_df[["bot", "ts", "date", "hours_from_opening", "rtt"]], ['bot', 'ts', 'date'])
    else:
        print("No attempts found, skipping insert for attempts table.")



    # ----------------------------
    # audit table (file mapping)
    # ----------------------------
    audit_df = json_df.groupby('date', dropna=True).agg({
        'file_path': 'first',
    }).reset_index()
    audit_df['file_path'] = audit_df['file_path'].astype(str)
    audit_df['bot'] = bot

    print('Writing data into audit')
    if not audit_df.empty:
        insert_data('audit', connection, audit_df, ['file_path'])
    else:
        print("No audit rows to insert.")



    # ----------------------------
    # error table
    # ----------------------------
    # Per README: failures are "Create Unsuccessful for", with domain. 
    fail_df = json_df[json_df["msg_str"].str.contains(r"^\s*Create Unsuccessful", case=False, na=False)].copy()

    if not fail_df.empty:
        fail_df['count'] = fail_df.groupby(['msg_str', 'date'])['msg_str'].transform('count')

        error_df = pd.DataFrame({
            'latest_timestamp': fail_df['datetime'],
            'date': fail_df['date'],
            'description': fail_df['msg_str'],   # keep original message
            'error_id': -1,                   # README examples do not include numeric EPP code
            'count': fail_df['count']        
        })

        error_df = (
            error_df.groupby(['description', 'date'], as_index=False)
            .agg({
                'error_id': 'first',
                'count': 'sum',
                'latest_timestamp': 'max'  # or min, depending on your use case
            })
        )
        error_df['bot'] = bot
        latest_error_df = error_df.sort_values('latest_timestamp', ascending=True) \
                                  .drop_duplicates(subset=['description', 'date'], keep='last')

        print('Writing data into error')
        insert_data('error', connection, latest_error_df, ['description', 'date', 'bot'])
    else:
        print('No errors found, skipping insert for error table.')



    # ----------------------------
    # Command type classification for domain_event + domain rollups
    # ----------------------------
    # The below is the preprocessing necessary to store the command types and domain in a single column in the json dataframe
    # --- UPDATED mapping (OpenProvider README message forms)
    def map_command_type(m):
        s = str(m)
        if "Create Unsuccessful" in s:
            return "failed create"
        if "Create Successful" in s:
            return "successful create"
        if "Sending Create" in s:
            return "create"
        if "hello" in s.lower():
            return "hello"
        return "general"

    json_df["command_type"] = json_df["msg_str"].map(map_command_type)

    # --- Domain attribution: prefer explicit 'domain' field; keep fallbacks intact
    # attempted_domains = set(json_df.loc[
    #     json_df["msg_str"].str.contains(r"^\s*Sending Create", case=False, na=False) &
    #     json_df["domain"].notna(),
    #     "domain"
    # ].astype(str).tolist())

    print("Getting domains")
    # Keep your previous heuristics if domain is not set
    # for idx, row in json_df.iterrows():
    #     if pd.notna(row.get('domain')):
    #         continue
    json_df['domain'] = json_df['domain'].fillna(json_df['Domain'])

    print("Done getting domains")

   
    # ----------------------------
    # domain table
    # ----------------------------
    domain_df = json_df.groupby("domain", dropna=True, as_index=False).agg(
        attempts=("command_type", lambda x: (x == "create").sum()),
        is_success=("command_type", lambda x: x.str.contains("successful create", case=False, na=False).any()),
        date=("date", lambda x: x.max()),  # last seen date for that domain
    )
    domain_df['bot'] = bot
    if not domain_df.empty:
        print("Inserting into domain table")
        insert_data('domain', connection, domain_df, ['bot', 'domain', 'date'])
    else:
        print("No domain rows to insert.")


    # ----------------------------
    # domain_drop_time table
    # ----------------------------
    domain_drop_time = json_df[(json_df["domain"].notna()) &
                                (json_df["msg_str"] == "Domain is available! Adding to Create Channel")][["domain", "bot","ts"]].drop_duplicates()
    domain_drop_time = domain_drop_time.rename(columns={"ts": "droptime"})
    print("Inserting into domain_drop_time table")
    insert_data('domain_drop_time', connection, domain_drop_time, ['domain'])



    # Use the data from the domain_drop_time table to map the drop time to the domain, so that we can calculate the time difference.
    # It is to be noted that for Open Provider, we are calculating the difference in time for WhoIs commands
    full_mapping = pd.read_sql("SELECT domain, droptime FROM domain_drop_time WHERE bot = 'OpenProvider'", engine)
    drop_time_map = full_mapping.set_index('domain')['droptime'].to_dict()

    domain_success_map = pd.read_sql("SELECT domain, is_success FROM domain WHERE bot = 'OpenProvider'", engine)
    domain_success_map = domain_success_map.set_index('domain')['is_success'].to_dict()

    json_df['drop_time'] = json_df['domain'].map(drop_time_map)
    json_df['is_success'] = json_df['domain'].map(domain_success_map)

    # Filter starting WHOIS runs
    whois_start = json_df[json_df['msg'].str.contains("Starting WHOIS Run", case=False, na=False)].copy()
    whois_start = whois_start[['ts']].reset_index()
    whois_start.rename(columns={'ts': 'start_time', 'index': 'start_idx'}, inplace=True)

    # Filter domain availability results
    availability_msgs = json_df[json_df['msg'].str.contains(r"Domain is (?:not )?available", case=False, na=False)].copy()
    availability_msgs = availability_msgs[['date', 'domain', 'msg', 'drop_time', 'is_success']].reset_index()
    availability_msgs.rename(columns={'index': 'result_idx'}, inplace=True)
    availability_msgs = availability_msgs[availability_msgs['drop_time'].notna()]

    # Assign each availability result to the nearest preceding WHOIS run
    availability_msgs['start_time'] = None
    availability_msgs['run_idx'] = None

    for i, row in availability_msgs.iterrows():
    # find the last WHOIS run before this result
        prev_runs = whois_start[whois_start['start_idx'] <= row['result_idx']]
        if not prev_runs.empty:
            last_run = prev_runs.iloc[-1]
            availability_msgs.at[i, 'start_time'] = last_run['start_time']
            availability_msgs.at[i, 'run_idx'] = last_run['start_idx']
    
    # Compute time difference in ms
    availability_msgs['ts_diff_drop_time'] = (availability_msgs['drop_time'] - availability_msgs['start_time']) * 1000

    # Classify run outcome
    availability_msgs['command_type'] = availability_msgs['msg'].apply(lambda x: 'not available' if 'not available' in x else 'available')
    availability_msgs['bot'] = bot

    availability_msgs = availability_msgs[
        (availability_msgs['command_type'].notna()) &
        (availability_msgs['ts_diff_drop_time'].notna()) &
        (availability_msgs['bot'].notna()) &
        (availability_msgs['date'].notna()) &
        (availability_msgs['is_success'].notna())
    ][['is_success', 'ts_diff_drop_time', 'bot', 'date','command_type']]

    # Generate deterministic event_id to serve as primay key
    availability_msgs['event_id'] = availability_msgs.apply(
        lambda x: hashlib.md5(f"{str(x['bot'])}_{str(x['command_type'])}_{str(x['date'])}_{x.name}".encode()).hexdigest(),
        axis=1
    )
    print("Inserting into success_fail_drop_time table")
    insert_data('success_fail_drop_time', connection,
                 availability_msgs[["event_id", "bot", "is_success", "ts_diff_drop_time", "date"]], ['event_id'])



    # ----------------------------
    # domain_event table
    # ----------------------------
    domain_event_df = json_df[json_df["domain"].notna()][["domain", "command_type", "date", "datetime"]].copy()
    if not domain_event_df.empty:
        domain_event_df['time'] = pd.to_datetime(domain_event_df['datetime'], errors='coerce').dt.time
        domain_event = (
            domain_event_df
            .groupby(['domain', 'command_type', 'date'])
            .size()
            .reset_index(name='count')
        )
        domain_event['bot'] = bot
        print('writing into domain_event table')
        insert_data('domain_event', connection, domain_event, ['bot', 'domain', 'date', 'command_type'])
    else:
        print("No domain_event rows to insert.")



    # WhoIs table
    # first add df, to get the first time a whois job was added for each domain
    first_add_df = json_df[json_df["msg_str"].str.contains("Adding Whois Job for")][["ts", "date", "domain"]]

    # Since json_df is sorted by ts, we can just take the first occurrence per domain
    first_add_df = first_add_df.groupby("domain", as_index=False).first()
    first_add_df['drop_time'] = pd.to_datetime(first_add_df['ts'] + 120, unit='s').dt.time # drop time is 2 minutes after adding whois job
    first_add_df['drop_time_date'] = pd.to_datetime(first_add_df['date']).dt.date

    # Availability df from the messages
    availability_df = json_df[(json_df["msg_str"].str.contains("Domain is available")) |
                             (json_df["msg_str"].str.contains("Domain is not available"))][["ts", "domain", "msg_str"]]
    availability_df["whois_sent_time"] = pd.to_datetime(availability_df["ts"], unit='s').dt.time
    availability_df["outcome"] = availability_df["msg_str"].str.contains("Domain is available")

    def pick_first_success_or_last_fail(group):
        # If any success exists, return the first one
        success_rows = group[group['outcome'] == True]
        if not success_rows.empty:
            return success_rows.nsmallest(1, 'ts')  # earliest success
        # Otherwise return the latest failure
        return group[group['outcome'] == False].nlargest(1, 'ts')

    availability_first_df = (
        availability_df
        .sort_values("ts")  
        .groupby("domain", as_index=False)
        .apply(pick_first_success_or_last_fail)
        .reset_index(drop=True)
    )

    # Merge on domain (inner join so only domains appearing in both tables remain)
    merged_df = pd.merge(
        first_add_df[['domain', 'drop_time', 'drop_time_date']],
        availability_first_df[['domain', 'whois_sent_time', 'outcome']],
        on='domain',
        how='inner'
    )
    merged_df = merged_df.drop_duplicates()
    merged_df['bot'] = bot
    print("Inserting into whois table")
    insert_data('whois', connection, merged_df, ['domain', 'drop_time_date'])



    # ----------------------------
    # domain_log table (save per-domain JSON to Output/<domain>/...)
    # ----------------------------
    # domain logs table
    attempted_domains_all = set(json_df.loc[json_df["domain"].notna(), "domain"].astype(str).tolist())
    domain_log_df = pd.DataFrame({
        "name": list(attempted_domains_all),
    })

    for domain in attempted_domains_all:
        specific_domain_df = json_df[json_df["domain"] == domain].copy()

        # cast objects to string to ensure JSON serialization
        for col in specific_domain_df.select_dtypes(include=['object', 'string']):
            specific_domain_df[col] = specific_domain_df[col].astype(str)
        specific_domain_df['date'] = datetime.now().date()

        # Create folder if it doesn't exist
        domain_folder = Path(folder_path, 'Output', domain)
        domain_folder.mkdir(parents=True, exist_ok=True)

        # Domain name with current date - date is to show the last time when we touched the file.
        file_name = f"{domain}_{datetime.now().date()}.json"
        file_path = domain_folder / file_name

        # Only save if the file does not exist (avoid noise)
        if not file_path.exists():
            specific_domain_df.to_json(file_path, orient="records", lines=True, indent=4)
            print(f"Saved JSON: {file_path}")
        else:
            print(f"File already exists, skipping: {file_path}")
        domain_log_df.loc[domain_log_df['name'] == domain, 'output_file_path'] = str(file_path)

    if not domain_log_df.empty:
        print('Writing into domain logs table')
        insert_data('domain_log', connection, domain_log_df, ['name', 'output_file_path'])
    else:
        print("No domain logs to write.")


opening_time = pd.NaT
# Run the ETL for OpenProvider
write('.', 'OpenProvider', engine, opening_time)
print('Finish ETL Process for OpenProvider')