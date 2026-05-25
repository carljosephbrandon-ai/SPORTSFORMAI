from psycopg import connect as pg_connect

from .config import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER


def db_connect():
    return pg_connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
    )
