import os
from dataclasses import dataclass, field

from dotenv import load_dotenv


@dataclass(frozen=True, kw_only=True)
class DatabaseConfig:
    host: str
    port: int
    dbname: str
    user: str
    password: str = field(repr=False)

    def __post_init__(self) -> None:
        if not self.dbname.strip():
            raise ValueError("Database name must not be an empty string.")

        if not self.user.strip():
            raise ValueError("Username must not be an empty string.")

        if not self.password.strip():
            raise ValueError("Password must not be an empty string.")

        if not self.host.strip():
            raise ValueError("Host must not be an empty string.")

        if (
            isinstance(self.port, bool)
            or not isinstance(self.port, int)
            or not (1 <= self.port <= 65535)
        ):
            raise ValueError("Port must be an integer between 1 and 65535.")


def load_db_config(
    dbname_override: str | None = None, use_dotenv: bool = True
) -> DatabaseConfig:
    if use_dotenv:
        load_dotenv()

    pg_dbname = (
        dbname_override if dbname_override is not None else os.environ["POSTGRES_DB"]
    )
    pg_user = os.environ["POSTGRES_USER"]
    pg_password = os.environ["POSTGRES_PASSWORD"]

    pg_host = os.getenv("POSTGRES_HOST")
    raw_port = os.getenv("POSTGRES_PORT")

    if not pg_host:
        pg_host = "127.0.0.1"
    if not raw_port:
        raw_port = "5432"

    try:
        pg_port = int(raw_port)
    except ValueError as e:
        raise ValueError(
            f"Port must be a valid integer, got POSTGRES_PORT = {raw_port!r}"
        ) from e

    return DatabaseConfig(
        host=pg_host, port=pg_port, dbname=pg_dbname, user=pg_user, password=pg_password
    )
