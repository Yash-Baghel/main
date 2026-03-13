import sqlalchemy
from google.cloud.sql.connector import Connector, IPTypes
import pg8000
import os
from dotenv import load_dotenv
import json  # Required to dump dict to JSON string
from psqlconn import engine

def insert_json_data(json_data):
    # json_data = {
    #     "id": 1,
    #     "name": "Yash Baghel",
    #     "email": "yash@example.com"
    # }

    insert_query = sqlalchemy.text("""
        INSERT INTO agentic_table (data) VALUES (:data)
    """)
    try:
        with engine.connect() as conn:
            conn.execute(insert_query, {"data": json.dumps(json_data)})
            conn.commit()
            print("JSON data inserted.")
    except Exception as e:
        print(f"Error inserting JSON data: {e}")
