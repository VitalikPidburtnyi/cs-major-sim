from psycopg import Connection, connect
from psycopg.conninfo import make_conninfo

from cs_major_sim.config import DatabaseConfig


def build_conninfo(config: DatabaseConfig) -> str:
    return make_conninfo(
        host=config.host,
        port=config.port,
        dbname=config.dbname,
        user=config.user,
        password=config.password,
    )


def get_connection(config: DatabaseConfig) -> Connection:
    return connect(build_conninfo(config))
