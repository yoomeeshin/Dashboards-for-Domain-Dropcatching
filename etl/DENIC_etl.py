"""
DENIC ETL Pipeline - Processes DENIC bot log files.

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
        - success: Stores timestamps of successful create commands, used to compute success rate, attempts per success, and daily success distributions.
        - attempts: Stores all create attempt commands with timestamps and RTT values, used to compute median RTT, success rate, attempts per success, and RTT histograms.
        - create: Stores the first and last successful create timestamps per day, used to visualise daily timing patterns.
        - audit: Tracks input file paths processed each day for ETL auditability and compliance verification.
        - error: Stores each type of error message with its count and latest timestamp, used to populate the dashboard’s error table.
        - domain: Stores each domain’s total attempts, success status, and date, used to calculate success rate and attempts-per-success.
        - domain_event: Stores domain-level counts of command events per day, used to populate the domain event visual.
        - domain_log: Maps each domain to its exported JSON log file, enabling quick access to detailed per-domain logs for debugging.

    Raises:
        ValueError: If no entry is found for the given bot.
        ValueError: If the file path does not lead to a json file.
    """

    #Reading all json from json files into a dataframe
    FOLDER = Path(folder_path, 'Input', 'DENIC_Log_Files')
    paths = sorted(FOLDER.glob("*.txt"))

    records = []
    print("Starting ETL Process for DENIC")
    print("Reading JSON files from:", FOLDER)
    for fp in paths:
        with fp.open(encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                obj = json.loads(line)
                obj['file_path'] = fp
                records.append(obj)

    json_df = pd.DataFrame(records)



    # Sort and create date/datetime fields
    json_df = json_df.sort_values(by="ts")
    json_df['date'] = pd.to_datetime(json_df['ts'], unit='s', errors='coerce').dt.date
    json_df['datetime'] = pd.to_datetime(json_df['ts'], unit='s', errors='coerce')
    


    #success_df stores the create commands that were successful. This is stored in the database.
    # [UPDATED] Include “Domain created response” and RESPONSE.RESULT: success
    success_mask = (
        json_df["msg"].str.contains(r"Domain created by us", case=False, na=False)
    )
    success_df = json_df[success_mask].copy()
    success_df["hours_from_opening"] = (success_df["datetime"] - (success_df["datetime"].dt.normalize() + pd.to_timedelta(opening_time.strftime('%H:%M:%S')))).dt.total_seconds() / 3600
    success_df["bot"] = bot

    print('Writing data into success')
    insert_data('success', connection, success_df[["bot", "ts", "date", "hours_from_opening"]], ['bot', 'ts', 'date'])



    #attempts_df stores all create commands that were sent in the logs file. This is stored in the database.
    starts = json_df[json_df["msg"].str.contains("create command start", case=False)].copy()
    sents = json_df[json_df["msg"].str.contains("create command sent", case=False)].copy()

    starts = starts.sort_values(["domain", "ts"]).reset_index(drop=True)
    sents = sents.sort_values(["domain", "ts"]).reset_index(drop=True)

    starts = starts.rename(columns={"ts": "ts_start"})
    sents = sents.rename(columns={"ts": "ts_sent"})

    paired = pd.merge_asof(
        sents.sort_values(["domain", "ts_sent"]),
        starts.sort_values(["domain", "ts_start"]),
        by="domain",
        left_on="ts_sent",
        right_on="ts_start",
        direction="backward",
        suffixes=("_sent", "_start")
    )

    paired["rtt"] = (paired["ts_sent"] - paired["ts_start"]) * 1000


    paired["bot"] = bot
    paired["datetime"] = paired["datetime_sent"]
    paired["ts"] = paired["ts_sent"]
    paired["date"] = paired["date_sent"]
    paired["hours_from_opening"] = (paired["datetime"] - (paired["datetime"].dt.normalize() + pd.to_timedelta(opening_time.strftime('%H:%M:%S')))).dt.total_seconds() / 3600
    

    print('Writing data into attempts')
    insert_data('attempts', connection, paired[["bot", "ts", "date", "hours_from_opening", "rtt"]], ['bot', 'ts', 'date'])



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
    if not success_df.empty:
        create_df = pd.merge(
            daily_first_df,
            daily_last_df,
            on="date",
            how="inner"
        )
        create_df['bot'] = bot
        print('Writing data into create')
        insert_data('create', connection, create_df, ['bot', 'date'])
    else:
        print('No successful creates — skipping create table for this batch')




    #audit_df maps all the date-bot keys with the respective name of the input json file. This is stored in the final database.
    audit_df = json_df.groupby('date').agg({
        'file_path': 'first',
    }).reset_index()
    audit_df['file_path'] = audit_df['file_path'].astype(str)
    audit_df['bot'] = bot

    print('Writing data into audit')
    insert_data('audit', connection, audit_df, ['file_path'])



    #error table stores all the errors related data. This is stored in the final database.
    json_df['error'] = json_df['RESPONSE'].apply(lambda x: x if isinstance(x, str) and 'error' in x.lower() else None)
    json_df['error_id'] = json_df['error'].str.extract(r'ERROR: (\d+)')[0]
    error_df = json_df[json_df['error'].notna()].reset_index(drop = True)
    error_count_df = error_df.groupby(['error_id', 'date']).agg(
        error_description = ('error', lambda x: x.str.extract(r'ERROR:(.*?)(?=\[|$)')[0].iloc[-1] if not x.isna().all() else None),
        count = ('error', 'count')
    ).reset_index()

    error_count_df['key'] = list(zip(error_count_df['error_id'], error_count_df['date']))
    error_df['key'] = list(zip(error_df['error_id'], error_df['date']))

    error_df = pd.DataFrame({
        'latest_timestamp': pd.to_datetime(error_df['ts'], unit='s'),
        'date': pd.to_datetime(error_df['ts'], unit='s').dt.date,
        'description': error_df['key'].map(error_count_df.set_index('key')['error_description']),
        'error_id': error_df['key'].map(error_count_df.set_index('key')['error_id']),
        'count': error_df['key'].map(error_count_df.set_index('key')['count']),
        'bot': bot
    })

    latest_error_df = error_df.sort_values('latest_timestamp', ascending=True) \
                            .drop_duplicates(subset=['description', 'date'], keep='first')


    print('Writing data into error')
    insert_data('error', connection, latest_error_df, ['description', 'date', 'bot'])





    #The below is the preprocessing necessary to store the command types and domain in a single column in the json dataframe
    attempted_domains = json_df["domain"].dropna().unique()

    json_df["command_type"] = json_df.apply(lambda row: 'Domain created by us' if 'Domain created by us' in str(row['msg'])
                                                else 'create command start' if 'create command start' in str(row['msg']).lower() 
                                                else 'create command sent' if 'create command sent' in str(row['msg']).lower()
                                                else 'standard send create' if 'standard send create' in str(row['msg']).lower()
                                                else 'Job Added to queue' if 'Job Added to queue' in str(row['msg'])
                                                else 'Domain created response success' if (('Domain created response' in str(row['msg'])) & ('RESULT: success' in str(row['RESPONSE'])))
                                                else 'Domain created response failure' if (('Domain created response' in str(row['msg'])) & ('RESULT: failed' in str(row['RESPONSE'])))
                                                else 'error' if pd.notna(row['error'])
                                                else 'Domain Already Registered' if 'Domain Already Registered' in str(row['msg'])
                                                else 'general', axis = 1
                                            )
    

    for idx, row in json_df.iterrows():
        for domain in attempted_domains:
            if (
                (row.get('domain') == domain) or
                (row.get('DOMAIN') == domain) or
                (row.get('Domain name') == domain) or
                (row.get('domains') == domain) or
                (pd.notna(row.get('RESPONSE')) and domain in row['RESPONSE']) or
                (pd.notna(row.get('msg')) and domain in row['msg'])
            ):
                json_df.loc[idx, "domain"] = domain



    #domain table
    domain_df = json_df.groupby(["domain", "date"], as_index=False).agg(
        attempts = ("command_type", lambda x: (x == "create command sent").sum()),
        is_success = ("command_type", lambda x: x.str.contains("Domain created by us", case=False, na=False).any())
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



opening_time = datetime(2025, 5, 1, 2, 0, 0)
closing_time = datetime(2025, 5, 1, 4, 0, 0)
write('.', 'DENIC', engine, opening_time, closing_time)
print('Finish ETL Process for DENIC')
