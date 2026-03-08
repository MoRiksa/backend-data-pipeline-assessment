import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    flask_host: str = os.getenv("FLASK_HOST", "0.0.0.0")
    flask_port: int = int(os.getenv("FLASK_PORT", "5000"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    data_file: Path = Path(
        os.getenv("CUSTOMERS_FILE_PATH", str(BASE_DIR / "data" / "customers.json"))
    )


settings = Settings()
