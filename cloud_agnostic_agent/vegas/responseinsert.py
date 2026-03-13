import json
from langchain.schema import BaseMessage, HumanMessage, AIMessage
import sqlalchemy
from google.cloud.sql.connector import Connector, IPTypes
import pg8000
import os
from dotenv import load_dotenv
from psqlconn import engine

def serialize_message(msg: BaseMessage):
    return {
        "type": msg.__class__.__name__,
        "content": msg.content,
        "id": getattr(msg, 'id', None),
        "name": getattr(msg, 'name', None),
        "metadata": {
            "response_metadata": msg.response_metadata if hasattr(msg, 'response_metadata') else {},
            "additional_kwargs": msg.additional_kwargs if hasattr(msg, 'additional_kwargs') else {},
            "usage_metadata": getattr(msg, 'usage_metadata', {})
        }
    }

def insert_langchain_json(raw_data):
    serializable_data = prepare_serializable_data(raw_data)

    insert_query = sqlalchemy.text("""
        INSERT INTO agentic_table (data) VALUES (:data)
    """)
    try:
        with engine.connect() as conn:
            conn.execute(insert_query, {"data": json.dumps(serializable_data)})
            conn.commit()
            print("Serialized langchain message inserted.")
    except Exception as e:
        print(f"Error inserting data: {e}")

# Prepare & insert
def prepare_serializable_data(original_data):
    messages = original_data["supervisor"]["messages"]
    return {
        "supervisor": {
            "messages": [serialize_message(m) for m in messages]
        }
    }

# insert_langchain_json(raw_data)
