"""
CentralNIC ETL Pipeline - Processes CentralNIC bot log files.

"""
import pandas as pd, json
import numpy as np
from util import insert_data, normalise_error_dict
from pathlib import Path
from datetime import datetime
import hashlib
import gzip
from db_connection import get_engine


engine = get_engine()

# This is the main function to process and write data
def write(folder_path, bot, connection, opening_time):
    """
    Processes a list of JSONL files and writes bot-specific tables, based on table names retrieved from the BOT_TABLE for a given bot.

    Args:
        folder_path: Folder for all files to be uploaded.
        bot (str): Bot identifier to fetch bot-specific table names.
        connection (object): Database connection object (SQLAlchemy).
        opening_time (datetime): opening time of the registry

    Database Tables Populated:
        - success: Stores timestamps of successful create commands, used to compute success rate, attempts per success, and daily success distributions.
        - attempts: Stores all create attempt commands with timestamps and RTT values, used to compute median RTT, success rate, attempts per success, and RTT histograms.
        - audit: Tracks input file paths processed each day for ETL auditability and compliance verification.
        - error: Stores each type of error message with its count and latest timestamp, used to populate the dashboard’s error table.
        - domain: Stores each domain’s total attempts, success status, and date, used to calculate success rate and attempts-per-success.
        - domain_drop_time: Stores the drop time for each domain, used as the reference timestamp for comparing attempts against the drop moment.
        - success_fail_drop_time: Stores the timing difference between each attempt and the domain’s drop time, along with whether the domain eventually succeeded. Used for “Successful vs Failed Creates Around Drop Time” charts.
        - domain_event: Stores domain-level counts of command events per day, used to populate the domain event visual.
        - domain_log: Maps each domain to its exported JSON log file, enabling quick access to detailed per-domain logs for debugging.

    Raises:
        ValueError: If no entry is found for the given bot.
        ValueError: If the file path does not lead to a json file.
    """

    #Reading all json from json files into a dataframe
    FOLDER = Path(folder_path, 'Input', 'CentralNIC_Log_Files')
    paths = sorted(FOLDER.glob("*.txt*"))
    
    records = []
    print("Starting ETL Process for CentralNIC")
    for fp in paths[:25]:
        # Open txt.fz folders
        if fp.suffix == ".gz":
                # Open gzipped file in text mode
                with gzip.open(fp, mode="rt", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        line_json = json.loads(line)
                        line_json['file_path'] = fp
                        records.append(line_json)
        # Open txt files
        else:
            # Open regular text file
            with fp.open(encoding="utf-8", errors="ignore") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    line_json = json.loads(line)
                    line_json['file_path'] = fp
                    records.append(line_json)
    
    # Prepare dataframe
    json_df = pd.DataFrame(records)
    json_df = json_df.sort_values(by="ts")
    json_df['date'] = pd.to_datetime(json_df['ts'], unit='s').dt.date
    json_df['datetime'] = pd.to_datetime(json_df['ts'], unit='s', errors='coerce')
    json_df['bot'] = bot
    json_df = json_df.rename(columns={"RTT": "rtt"})



    #success_df stores the create commands that were successful. This is stored in the database.
    success_df = json_df[json_df['msg'] == 'Domain created by us'].copy()
    success_df["hours_from_opening"] = (success_df["datetime"] - opening_time).dt.total_seconds() / 3600
    print('Writing data into success')
    insert_data('success', connection, success_df[["bot", "ts", "date", "hours_from_opening"]], ['bot', 'ts', 'date'])



    #attempts_df stores all create commands that were sent in the logs file. This is stored in the database.
    attempts_df = json_df[json_df["msg"].str.contains("processing", case=False, na=False)].copy() 
    attempts_df["hours_from_opening"] = (attempts_df["datetime"] - opening_time).dt.total_seconds() / 3600
    print('Writing data into attempts')
    insert_data('attempts', connection, attempts_df[["bot", "ts", "date", "hours_from_opening", "rtt"]], ['bot', 'ts', 'date'])



    #audit_df maps all the date-bot keys with the respective name of the input json file. This is stored in the final database.
    audit_df = json_df.groupby('date').agg({
        'file_path': 'first',
        'bot': 'first'
    }).reset_index()
    audit_df['file_path'] = audit_df['file_path'].astype(str)
    print('Writing data into audit')
    insert_data('audit', connection, audit_df, ['file_path'])



    #error table stores all the errors related data. This is stored in the final database.
    error_df = json_df[json_df['error'].notna()].reset_index(drop = True)
    error_count_df = error_df.groupby(['error', 'date'])['error'].count().reset_index(name='count')

    # Different types of error descriptions
    error_mapping = {
        "already registered": "already registered",
        "drop queue": "in drop queue",
        "not found": "not found",
        "does not exist": "does not exist"
    }

    # Normalize and extract error_id in error_count_df
    error_count_df['error_description'] = error_count_df['error'].apply(lambda x: normalise_error_dict(x, error_mapping))
    error_count_df['error_id'] = error_count_df['error'].str.extract(r'EPP result code (\d+)')[0]

    # Aggregate to ensure unique mapping
    error_count_df_unique = (
        error_count_df.groupby(['error_description', 'date'], as_index=False)
        .agg({'error_id': 'first', 'count': 'sum'})
    )
    
    # Prepare error_df
    error_df['latest_timestamp'] = pd.to_datetime(error_df['ts'], unit='s')
    error_df['date'] = error_df['latest_timestamp'].dt.date
    error_df['error_description'] = error_df['error'].apply(lambda x: normalise_error_dict(x, error_mapping))
    error_df = error_df[['latest_timestamp', 'date', 'error_description', 'bot']].merge(
        error_count_df_unique[['error_description', 'date', 'error_id', 'count']],
        on=['error_description', 'date'],
        how='inner'
    )
    error_df = error_df[['error_id', 'error_description', 'count', 'latest_timestamp', 'date', 'bot']]

    # No nulls for error_id, fill with -1 if any
    error_df['error_id'] = error_df['error_id'].fillna(-1).astype(int)

    # Remove duplicates by description
    latest_error_df = error_df.sort_values('latest_timestamp', ascending=False) \
                            .drop_duplicates(subset=['error_description', 'date'], keep='first')
    
    latest_error_df = latest_error_df.rename(columns={'error_description': 'description'})
    print('Writing data into error')
    insert_data('error', connection, latest_error_df, ['description', 'date', 'bot'])



    #The below is the preprocessing necessary to store the command types and domain in a single column in the json dataframe
    json_df = json_df.sort_values(by="ts")
    attempted_domains = json_df[json_df["msg"] == "processing"]["DOMAIN"].unique().tolist()
    json_df["command_type"] = json_df.apply(lambda row:
                                                'failed create' if pd.notna(row['error'])
                                                else 'create' if 'processing' in str(row['msg']).lower() 
                                                else 'successful create' if 'domain created by us' in str(row['msg']).lower()
                                                else 'check domain availability' if 'check' in str(row['msg']).lower()
                                                else 'domain info' if 'domain info response' in str(row['msg']).lower()
                                                else 'general', axis = 1
                                           )
    
    # --------- THIS IS OUTDATED CODE ---------
    # for idx, row in json_df.iterrows():
    #     for domain in attempted_domains:
    #         if (
    #             (row.get('domain') == domain) or
    #             (row.get('DOMAIN') == domain) or
    #             (pd.notna(row.get('error')) and domain in row['error'])
    #         ):
    #             json_df.loc[idx, "domain"] = domain
    # -----------------------------------------

    # Regex pattern to extract domain from error
    domain_pattern = r"([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})"

    # Extraction
    json_df['error_domain'] = json_df['error'].str.extract(domain_pattern)

    # Then pick the first available value among 'domain', 'DOMAIN', 'error_domain'
    json_df['domain'] = json_df[['domain', 'DOMAIN', 'error_domain']].bfill(axis=1).iloc[:, 0]

    #domain table
    domain_df = json_df.groupby("domain", as_index=False).agg(
        attempts = ("command_type", lambda x: (x == "create").sum()),
        is_success = ("command_type", lambda x: x.str.contains("successful create", case=False, na=False).any()),
        date = ("date", lambda x: x.max()), # This is timestamp rather than date to take note
    )
    domain_df['bot'] = bot
    print("Inserting into domain table")
    insert_data('domain', connection, domain_df, ['bot', 'domain', 'date'])



    # Domains and their drop times, create a table to reference in the future.
    domain_drop_time = json_df[json_df["START_DOMAIN"].notna() & json_df["DROP_TIME"].notna()][["START_DOMAIN", "bot","DROP_TIME"]].drop_duplicates()
    domain_drop_time = domain_drop_time.rename(columns={"START_DOMAIN": "domain", "DROP_TIME": "droptime"})
    domain_drop_time['droptime'] = domain_drop_time['droptime'].apply(lambda x: x / 1000)  # Convert milliseconds to seconds
    print("Inserting into domain_drop_time table")
    insert_data('domain_drop_time', connection, domain_drop_time, ['domain'])

    # Use the data from the domain_drop_time table to map the drop time to the domain, so that we can calculate the time difference.
    full_mapping = pd.read_sql("SELECT domain, droptime FROM domain_drop_time WHERE bot = 'CentralNIC'", engine)
    drop_time_map = full_mapping.set_index('domain')['droptime'].to_dict()

    domain_success_map = pd.read_sql("SELECT domain, is_success FROM domain WHERE bot = 'CentralNIC'", engine)
    domain_success_map = domain_success_map.set_index('domain')['is_success'].to_dict()
    
    json_df['drop_time'] = json_df['domain'].map(drop_time_map)
    json_df['is_success'] = json_df['domain'].map(domain_success_map)


    print(json_df[(json_df['is_success'] == True) & (json_df['drop_time'].notna())])
    json_df['ts_diff_drop_time'] = (json_df['ts'] - json_df['drop_time']) * 1000  # Convert to milliseconds

    # Filter rows first
    success_fail_drop_time = json_df[
        (json_df['command_type'] == 'create') &
        (json_df['ts_diff_drop_time'].notna()) &
        (json_df['bot'].notna()) &
        (json_df['date'].notna()) &
        (json_df['is_success'].notna())
    ][['is_success', 'ts_diff_drop_time', 'bot', 'date','command_type']]

    # Generate deterministic event_id to serve as primay key
    success_fail_drop_time['event_id'] = success_fail_drop_time.apply(
        lambda x: hashlib.md5(f"{str(x['bot'])}_{str(x['command_type'])}_{str(x['date'])}_{x.name}".encode()).hexdigest(),
        axis=1
    )
    print("Inserting into success_fail_drop_time table")
    insert_data('success_fail_drop_time', connection, success_fail_drop_time[['event_id', 'is_success', 'ts_diff_drop_time', 'bot', 'date']], ['event_id'])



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

# CentralNIC runs forever, so we set opening and closing time to NaT
opening_time = pd.NaT
write('.', 'CentralNIC', engine, opening_time)
print('Finish ETL Process for CentralNIC')