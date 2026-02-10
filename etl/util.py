from sqlalchemy import Table, MetaData
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError

# This function upserts data into the specified table, avoiding duplicates based on index_elements
def insert_data(table, connection, data, index_elements):
    # Step 1: Reflect the existing table
    metadata = MetaData()
    table = Table(table, metadata, autoload_with=connection)

    # Step 2: Convert DataFrame to list of dicts
    records = data.to_dict(orient='records')

    # Step 3: Create an insert statement
    insert_stmt = insert(table).values(records)

    # Step 4: Use ON CONFLICT DO NOTHING to avoid duplicates
    # Make sure your table has a UNIQUE constraint, e.g., on ('bot', 'ts')
    upsert_stmt = insert_stmt.on_conflict_do_nothing(
        index_elements=index_elements  # columns that define uniqueness
    )

    # Step 5: Execute the upsert
    try:
        with connection.begin() as conn:
            conn.execute(upsert_stmt)
        print(f"Upsert successful for {table}")
    except SQLAlchemyError as e:
        # Rollback if failed
        print(f"Upsert failed for {table}:", e)

# This function normalizes error messages based on a provided mapping
def normalise_error_dict(msg: str, error_mapping) -> str:
    msg_lower = msg.lower()
    for key, label in error_mapping.items():
        if key in msg_lower:
            return label
    return "other error"