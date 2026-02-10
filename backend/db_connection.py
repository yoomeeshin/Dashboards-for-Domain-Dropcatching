from sqlalchemy import create_engine
import os
import time
from sqlalchemy.exc import OperationalError

def get_engine():

    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_HOST = os.getenv("DB_HOST")
    DB_PORT = os.getenv("DB_PORT")
    DB_NAME = os.getenv("DB_NAME")

    def wait_for_db(max_retries = 10, delay = 3):
        retries = 0
        while retries < max_retries:
            try:
                DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
                engine = create_engine(DATABASE_URL)
                conn = engine.connect()
                conn.close()
                print("Database connected!")
                return engine 
            except OperationalError:
                print(f"DB not ready, retrying in {delay}s...")
                time.sleep(delay)
                retries += 1
        raise Exception("Failed to connect to the database after several retries.")

    engine = wait_for_db()
    return engine