import os

import psycopg2

DB_CONFIG = {
    "host": os.environ.get("APS_DB_HOST", "localhost"),
    "port": int(os.environ.get("APS_DB_PORT", "5432")),
    "dbname": os.environ.get("APS_DB_NAME", "mini_aps"),
    "user": os.environ.get("APS_DB_USER", "postgres"),
    "password": os.environ.get("APS_DB_PASSWORD", "postgres"),
}


def get_connection():
    return psycopg2.connect(**DB_CONFIG)
