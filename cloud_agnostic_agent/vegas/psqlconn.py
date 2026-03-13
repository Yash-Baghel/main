import sqlalchemy
from google.cloud.sql.connector import Connector, IPTypes
import pg8000
import os
from dotenv import load_dotenv
import json

# Configuration (replace with your actual values)
instance_connection_name = "sample-project-461810:us-central1:agenticai-nova"
db_user = "yash"
db_pass = "nova"
db_name = "agenticai"
db_port = 5432

def init_connection_engine():
    def getconn():
        connector = Connector()
        conn = connector.connect(
            "my-project-hcl-461810:us-central1:nova",
            "pg8000",
            user=db_user,
            password=db_pass,
            db=db_name,
            ip_type=IPTypes.PUBLIC,
            port=db_port
        )
        return conn

    # The connection string for SQLAlchemy should still be postgresql+pg8000://
    # The actual host is handled by the connector's getconn function
    engine = sqlalchemy.create_engine(
        "postgresql+pg8000://",
        creator=getconn,
    )
    return engine

engine = init_connection_engine()
