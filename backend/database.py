import os

from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv


load_dotenv()
db = SQLAlchemy()

def get_database_url():
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    host = os.getenv("DB_HOST")
    port = os.getenv("DB_PORT")
    database = os.getenv("DB_NAME")

    return( f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{database}")