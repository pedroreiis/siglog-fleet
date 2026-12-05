from contextlib import contextmanager
from psycopg import connect
from psycopg.rows import dict_row
from .config import settings


@contextmanager
def transaction():
    with connect(settings.dsn, row_factory=dict_row) as conn:
        with conn.transaction():
            yield conn


@contextmanager
def connection():
    with connect(settings.dsn, row_factory=dict_row) as conn:
        yield conn

