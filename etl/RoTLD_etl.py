"""
RoTLD ETL Pipeline - Processes RoTLD bot log files.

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
    Processes raw registry log files and populates the relevant ETL tables for this bot.

    Args:
        folder_path: Folder for all files to be uploaded.
        bot (str): Bot identifier to fetch bot-specific table names.
        connection (object): Database connection object (SQLAlchemy).
        opening_time (datetime): Opening time of the registry.
        closing_time (datetime): Closing time of the registry.

    Database Tables Populated:
        - success: Stores timestamps of successful create commands, used to calculate success rate, attempts per success, and daily success distributions.
        - attempts: Stores all create attempts with timestamps and RTT values, used to compute median RTT, success rate, attempts per success, and RTT histograms.
        - create: Stores the day’s first and last successful create timestamps and their deltas from opening time, used for Type 2 timing analysis.
        - audit: Tracks which input log files were processed each day for ETL auditing and verification.
        - error: Stores each type of error message with its count and latest timestamp, used to populate the dashboard’s error table.
        - domain: Stores each domain’s total attempts, success status, and date, used to calculate success rate and attempts-per-success.
        - domain_event: Stores daily counts of domain-level events such as create, successful create, and failed create.
        - domain_log: Maps each domain to its exported JSON log file, enabling quick access to detailed per-domain logs.

    Raises:
        ValueError: If no entry is found for the given bot.
        ValueError: If the file path does not lead to a json file.
    """


    #Reading all json from json files into a dataframe
    FOLDER = Path(folder_path, 'Input', 'RoTLD_Log_Files')
    paths = sorted(FOLDER.glob("*.txt"))
    
    records = []
    print("Starting ETL Process for RoTLD")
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

    #storing rtt into the original dataframe so that we can store the rtt fields under the create column
    #Convert from seconds to milliseconds for consistency with other ETLs (RoTLD uses seconds)
    json_df["rtt"] = (json_df["recv"] - json_df["send"]) * 1000

    #success_df stores the create commands that were successful. This is stored in the database.
    success_df = json_df[json_df['msg'] == 'Domain created by us'].copy()
    success_df["hours_from_opening"] = (success_df["datetime"] - (success_df["datetime"].dt.normalize() + pd.to_timedelta(opening_time.strftime('%H:%M:%S')))).dt.total_seconds() / 3600
    success_df["bot"] = bot

    print('Writing data into success')
    if not success_df.empty:
        insert_data(
            'success',
            connection,
            success_df[["bot", "ts", "date", "hours_from_opening"]],
            ['bot', 'ts', 'date']
        )
    else:
        print("⚠️ No successful create entries found for RoTLD, skipping success insert.")
    
    #attempts_df stores all create commands that were sent in the logs file. This is stored in the database.
    #Filter for "Create command sent" from logs w/ rec/send fields, not from Adapter 
    #Must have valid send/recv fields for RTT calculation
    attempts_df = json_df[
        (json_df["msg"] == "Create command sent") & 
        (json_df["send"].notna()) & 
        (json_df["recv"].notna())
    ].copy()
    attempts_df["hours_from_opening"] = (attempts_df["datetime"] - (attempts_df["datetime"].dt.normalize() + pd.to_timedelta(opening_time.strftime('%H:%M:%S')))).dt.total_seconds() / 3600
    attempts_df["bot"] = bot

    print('Writing data into attempts')
    insert_data('attempts', connection, attempts_df[["bot", "ts", "date", "hours_from_opening", "rtt"]], ['bot', 'ts', 'date'])

    #storing first create commands for the day under daily_first_df
    daily_first_df = success_df.loc[
        success_df.groupby("date")["hours_from_opening"].idxmin(),
        ["date", "hours_from_opening", "ts"]
    ].rename(columns={"hours_from_opening": "first_create_delta", "ts": "first_successful_create"})

    #storing last create commands for the day under daily_last_df
    daily_last_df = success_df.loc[
        success_df.groupby("date")["hours_from_opening"].idxmax(),
        ["date", "hours_from_opening", "ts"]
    ].rename(columns={"hours_from_opening": "last_create_delta", "ts": "last_successful_create"})


    #create_df which stores the first create and last create commands of the day. This is stored in the database.
    create_df = pd.merge(
        daily_first_df, 
        daily_last_df, 
        on="date",
        how="inner"
    )
    create_df['bot'] = bot
    print('Writing data into create') #got not success so this is null.
    insert_data('create', connection, create_df, ['bot', 'date'])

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
    error_count_df = error_df.groupby(['error', 'date'])['error'].count().reset_index(name='count')

    #Create composite key (error, date) for precise mapping between dataframes
    error_count_df['key'] = list(zip(error_count_df['error'], error_count_df['date']))
    error_df['key'] = list(zip(error_df['error'], error_df['date']))

    error_count_df = pd.DataFrame({
        'key': error_count_df['key'],
        'error_description': error_count_df['error'],
        #'error_id': error_count_df['error'].str.extract(r'EPP result code (\d+)')[0],
        'error_id': pd.to_numeric(error_count_df['error'].str.extract(r'EPP result code (\d+)')[0], errors='coerce').fillna(-1).astype(int),
        'count': error_count_df['count'],
        'date': error_count_df['date']
    })

    error_df = pd.DataFrame({
        'latest_timestamp': pd.to_datetime(error_df['ts'], unit='s'),
        'date': pd.to_datetime(error_df['ts'], unit='s').dt.date,
        'description': error_df['error'],
        'error_id': error_df['key'].map(error_count_df.set_index('key')['error_id']),
        'count': error_df['key'].map(error_count_df.set_index('key')['count']),
        'bot': bot
    })

    latest_error_df = error_df.sort_values('latest_timestamp', ascending=True) \
                            .drop_duplicates(subset=['description', 'date'], keep='first')

    print('Writing data into error')
    insert_data('error', connection, latest_error_df, ['description', 'date', 'bot'])


    #The below is the preprocessing necessary to store the command types and domain in a single column in the json dataframe
    json_df = json_df.sort_values(by="ts")
    
    #Consolidate domain field from multiple possible column names (domain, DOMAIN, domains)
    json_df["domain"] = json_df[["domain", "DOMAIN", "domains"]].bfill(axis=1).iloc[:, 0]
    
    attempted_domains = json_df["domain"].dropna().unique()

    #Classify command types based on log messages
    json_df["command_type"] = json_df.apply(lambda row: 'error' if pd.notna(row['error'])
                                                else 'create' if 'create command sent' in str(row['msg']).lower() 
                                                else 'received create response' if 'received create response' in str(row['msg']).lower()
                                                else 'successful create' if 'domain created by us' in str(row['msg']).lower()
                                                else 'domain creation list' if 'domains to be created' in str(row['msg']).lower()
                                                else 'general', axis = 1
                                            )

    #domain table
    domain_df = json_df.groupby("domain", as_index=False).agg(
        attempts = ("command_type", lambda x: (x == "create").sum()),
        is_success = ("command_type", lambda x: x.str.contains("successful create", case=False, na=False).any()),
        date = ("date", lambda x: x.max()),
    )

    domain_df['bot'] = bot
    print("Inserting into domain table")
    insert_data('domain', connection, domain_df, ['bot', 'domain', 'date'])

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

    # #worker table
    # hello_rtt = json_df[json_df["msg"].str.contains("hello", case=False, na=False)].copy()
    # worker_df = hello_rtt.groupby(["date", "thread"]).agg(
    #     mean_rtt = ("rtt", "mean"),
    # ).reset_index()
    # worker_df['bot'] = bot
    # worker_df = worker_df.rename(columns = {'thread': 'worker'})

    # print('writing into workers table')
    # insert_data('workers', connection, worker_df, ['bot', 'date', 'worker'])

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

# RoTLD running times from Bot Running Times.txt
# Original: Midnight EEST (July 9, 00:00 EEST) = July 8, 21:00 UTC
# Original: 12:30 AM EEST (July 9, 00:30 EEST) = July 8, 21:30 UTC
opening_time = datetime(2025, 7, 8, 21, 0, 0)  # 21:00 UTC (Midnight EEST)
closing_time = datetime(2025, 7, 8, 21, 30, 0)  # 21:30 UTC (12:30 AM EEST)
write('.', 'RoTLD', engine, opening_time, closing_time)
print('Finish ETL Process for RoTLD')