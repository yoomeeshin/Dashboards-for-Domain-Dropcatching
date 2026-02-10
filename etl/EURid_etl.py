"""
EURid ETL Pipeline - Processes EURid bot log files.

"""
import pandas as pd, json
import numpy as np
from util import insert_data
from pathlib import Path
from datetime import datetime
from db_connection import get_engine


engine = get_engine()

# This is the main function to process and write data
def write(folder_path, bot, connection, opening_time, closing_time):
    """
    Processes a list of JSONL files and writes bot-specific tables, based on table names retrieved from the BOT_TABLE for a given bot.

    Args:
        folder_path: Folder for all files to be uploaded.
        bot (str): Bot identifier to fetch bot-specific table names.
        connection (object): Database connection object (SQLAlchemy).
        opening_time (datetime): opening time of the registry
        closing_time (datetime): closing time of the registry

    Database Tables Populated:
        - audit: Tracks input file paths processed each day for ETL auditability and compliance verification.
        - error: Stores each type of error message with its count and latest timestamp, used to populate the dashboard’s error table.
        - domain: Stores each domain’s total attempts, success status, availability timestamp, and date, used to calculate success rate and attempts-per-success.
        - success: Stores timestamps of successful create commands, using availability timestamps as the reference time for delta calculations.
        - attempts: Stores all create attempts with timestamps and deltas from domain availability time, used to compute median RTT and attempt timing patterns.
        - domain_event: Stores domain-level counts of command events per day, used to populate the domain event visual.
        - domain_log: Maps each domain to its exported JSON log file, enabling quick access to detailed per-domain logs for debugging.
        - date_table: Stores daily aggregated metrics such as average WHOIS timing and success rate, used for high-level time-series analysis.

    Raises:
        ValueError: If no entry is found for the given bot.
        ValueError: If the file path does not lead to a json file.
    """

    #Reading all json from json files into a dataframe
    FOLDER = Path(folder_path, 'Input', 'EURid_Log_Files')
    paths = sorted(FOLDER.glob("*.txt"))
    
    records = []
    print("Starting ETL Process for EURid")
    print("Reading JSON files from:", FOLDER)
    for fp in paths:
        with fp.open(encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                line = json.loads(line)
                line['file_path'] = fp
                if line:
                    records.append(line)
    
    json_df = pd.DataFrame(records)
    json_df = json_df.sort_values(by="ts")
    json_df['date'] = pd.to_datetime(json_df['ts'], unit='s').dt.date
    json_df['datetime'] = pd.to_datetime(json_df['ts'], unit='s', errors='coerce')



    #audit_df maps all the date-bot keys with the respective name of the input json file. This is stored in the final database.
    audit_df = json_df.groupby('date').agg({
        'file_path': 'first',
    }).reset_index()
    audit_df['file_path'] = audit_df['file_path'].astype(str)
    audit_df['bot'] = bot

    print('Writing data into audit')
    insert_data('audit', connection, audit_df, ['file_path'])



    #error table stores all the errors related data. This is stored in the final database.
    error_df = json_df[json_df['error'].notna()].reset_index(drop = True)
    error_count_df = error_df.groupby('error')['error'].count().reset_index(name='count')

    error_count_df = pd.DataFrame({
        'error_description': error_count_df['error'],
        'error_id': (error_count_df['error'].str.extract(r'EPP result code (\d+)')[0]).fillna(-1),
        'count': error_count_df['count']
    })

    error_df = pd.DataFrame({
        'latest_timestamp': pd.to_datetime(error_df['ts'], unit='s'),
        'date': pd.to_datetime(error_df['ts'], unit='s').dt.date,
        'description': error_df['error'],
        'error_id': error_df['error'].map(error_count_df.set_index('error_description')['error_id']),
        'count': error_df['error'].map(error_count_df.set_index('error_description')['count']),
        'bot': bot
    })

    latest_error_df = error_df.sort_values('latest_timestamp', ascending=True) \
                            .drop_duplicates(subset=['description'], keep='first')

    print('Writing data into error')
    insert_data('error', connection, latest_error_df, ['description', 'date', 'bot'])




    #The below is the preprocessing necessary to store the command types and domain in a single column in the json dataframe
    attempted_domains = json_df["domain"].dropna().unique()

    json_df["command_type"] = json_df.apply(lambda row: 'error' if pd.notna(row['error'])
                                                else 'create' if 'create command sent' in str(row['msg']).lower() 
                                                else 'failed create' if 'Domain create command failed!' in str(row['msg'])
                                                else 'successful create' if 'domain created by us' in str(row['msg']).lower()
                                                else 'check' if ('response' in str(row['msg']).lower() and row['body'] is not None)
                                                else 'domain available' if 'Domain is available! Informing create' in str(row['msg'])
                                                else 'general', axis = 1
                                            )
    
    

    def find_domain(row, attempted_domains):
        for domain in attempted_domains:
            if (
                (row.get('domain') == domain) or
                (row.get('DOMAIN') == domain) or
                (domain in row['response buffer'] if pd.notna(row.get('response buffer')) else False) or
                (domain in row['body'] if pd.notna(row.get('body')) else False) or
                (domain in row['msg'] if pd.notna(row.get('msg')) else False)
            ):
                return domain
        return None
    
    json_df["domain"] = json_df.apply(find_domain, axis=1, args=(attempted_domains,))

    #domain table
    domain_df = json_df.groupby(["domain", "date"], as_index=False).agg(
        attempts = ("command_type", lambda x: (x == "create").sum()),
        is_success = ("command_type", lambda x: x.str.contains("successful create", case=False, na=False).any())
    )

    available_timestamp = json_df[json_df["command_type"] == "domain available"].groupby("domain", as_index=False)["ts"].max()
    available_timestamp = available_timestamp.rename(columns={"ts": "available_timestamp"})
    domain_df = domain_df.merge(available_timestamp, on="domain", how="left", suffixes=("", "_available"))

    domain_df['bot'] = bot
    print("Inserting into domain table")
    insert_data('domain', connection, domain_df, ['bot', 'domain', 'date'])



    #success_df stores the create commands that were successful. This is stored in the database.
    success_df = json_df[json_df['msg'] == 'Domain created by us'].copy()
    success_df = success_df.merge(
        domain_df[["domain", "bot", "available_timestamp"]],
        on=["domain"],
        how="left"
    )

    success_df["hours_from_opening"] = (success_df["datetime"] - pd.to_datetime(success_df["available_timestamp"], unit='s')).dt.total_seconds() / 3600

    print('Writing data into success')
    insert_data('success', connection, success_df[["bot", "ts", "date", "hours_from_opening"]], ['bot', 'ts', 'date'])



    #attempts_df stores all create commands that were sent in the logs file. This is stored in the database.
    attempts_df = json_df[json_df["msg"].str.contains("create command sent", case=False, na=False)].copy()
    attempts_df = attempts_df.merge(
        domain_df[["domain", "bot", "available_timestamp"]],
        on=["domain"],
        how="left"
    )

    attempts_df["hours_from_opening"] = (attempts_df["datetime"] - pd.to_datetime(attempts_df["available_timestamp"], unit='s')).dt.total_seconds() / 3600

    print('Writing data into attempts')
    insert_data('attempts', connection, attempts_df[["bot", "ts", "date", "hours_from_opening"]], ['bot', 'ts', 'date'])



    #domain_event table
    domain_event_df = json_df[json_df["domain"].notna()][["domain", "command_type", "date", "datetime"]]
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



    #domain logs table
    domain_log_df = pd.DataFrame({
        "name": list(attempted_domains),
    })

    for domain in attempted_domains:
        specific_domain_df = json_df[json_df["domain"] == domain].copy()

        for col in specific_domain_df.select_dtypes(include=['object']):
            specific_domain_df[col] = specific_domain_df[col].astype(str)
        specific_domain_df['date'] = datetime.now().date()

        # Create folder if it doesn't exist
        domain_folder = Path(folder_path, 'Output', domain) 
        domain_folder.mkdir(parents=True, exist_ok=True)

        # Domain name with current date - date is to show the last time when we touched the file.
        file_name = f"{domain}_{datetime.now().date()}.json"
        file_path = domain_folder / file_name

        # Only save if the file does not exist
        if not file_path.exists():
            specific_domain_df.to_json(file_path, orient="records", lines=True, indent=4)
            print(f"Saved JSON: {file_path}")
        else:
            print(f"File already exists, skipping: {file_path}")
        domain_log_df.loc[domain_log_df['name'] == domain, 'output_file_path'] = str(file_path)
    
    print('Writing into domain logs table')
    insert_data('domain_log', connection, domain_log_df, ['name', 'output_file_path'])



    #date_table
    stats_df = json_df[json_df["command_type"].str.contains("check", case=False, na=False)].copy()

    def average_time_diff(group):
        if len(group) < 2:
            return None  # or 0, or np.nan — can't compute diff with <2 rows
        time_diffs = group["datetime"].diff().dropna().dt.total_seconds()
        return time_diffs.mean()

    
    stats_df = stats_df.groupby("domain", as_index=False).apply(
        lambda g: pd.Series({
            "average_whois": average_time_diff(g)
        })
    ).reset_index(drop=True)

    merged_df = domain_df.merge(stats_df, on="domain", how="left")

    date_stats_df = merged_df.groupby("date", as_index=False).agg(
        average_whois = ("average_whois", "mean"),
        success_rate = ("is_success", "mean")
    )

    date_stats_df['bot'] = bot

    print('Writing into date_table')
    insert_data('date_table', connection, date_stats_df, ['date', 'bot'])



opening_time = datetime(2025, 5, 1, 00, 0, 0)
closing_time = datetime(2025, 5, 1, 23, 59, 59)
write('.', 'EURid', engine, opening_time, closing_time)
print('Finish ETL Process for EURid')