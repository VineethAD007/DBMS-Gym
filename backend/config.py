from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")


class Config:
    DEBUG = os.getenv("FLASK_DEBUG", "false").strip().lower() == "true"
    TESTING = False
    JSON_SORT_KEYS = False
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY")
