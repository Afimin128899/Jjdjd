import os

BOT_TOKEN = os.getenv("BOT_TOKEN")
FLYER_API_KEY = os.getenv("FLYER_API_KEY")

DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "password")
DB_NAME = os.getenv("DB_NAME", "botdb")
DB_HOST = os.getenv("DB_HOST", "localhost")

ADMIN_ID = int(os.getenv("ADMIN_ID"))
