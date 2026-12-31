import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]
SECRET_KEY = os.environ["SECRET_KEY"]
SESSION_MAX_AGE = 12 * 3600
INGEST_KEY = os.environ.get("INGEST_KEY", "")