import os
import tomllib
from pathlib import Path

import psycopg


def get_database_url():

    environment_url = os.environ.get("DATABASE_URL")

    if environment_url:
        return environment_url

    secrets_path = (
        Path(__file__).resolve().parent.parent
        / ".streamlit"
        / "secrets.toml"
    )

    with open(secrets_path, "rb") as secrets_file:
        secrets = tomllib.load(secrets_file)

    return secrets["DATABASE_URL"]


def create_connection():

    try:
        connection = psycopg.connect(get_database_url())
        print("Database connected successfully!")
        return connection

    except (psycopg.Error, OSError, KeyError, tomllib.TOMLDecodeError) as error:
        print("Database connection failed:", error)
        return None
