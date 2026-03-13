import sqlalchemy
from google.cloud.sql.connector import Connector, IPTypes
import pg8000
import os
from dotenv import load_dotenv
import json
from psqlconn import engine

def create_table():
    create_query = sqlalchemy.text("""
        CREATE TABLE IF NOT EXISTS agentic_table (
            id SERIAL PRIMARY KEY,
            data JSON
        );
    """)
    try:
        with engine.connect() as conn:
            conn.execute(create_query)
            conn.commit()
            print("Table 'agentic_table' created.")
    except Exception as e:
        print(f"Failed to create table: {e}")
