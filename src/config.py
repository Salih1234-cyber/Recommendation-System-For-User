import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class DBConfig:
    host: str = os.getenv("POSTGRES_HOST", "localhost")
    port: int = int(os.getenv("POSTGRES_PORT", "5432"))
    dbname: str = os.getenv("POSTGRES_DB", "rec_system_db")
    user: str = os.getenv("POSTGRES_USER", "rec_user")
    password: str = os.getenv("POSTGRES_PASSWORD", "rec_password")