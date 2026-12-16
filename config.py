import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-development-secret-key")
    DATABASE = os.path.join(os.path.dirname(__file__), "banking.db")
