'''THIS FILE IS USED FOR SETTING UP THE DATABASE CONNECTION AND SESSION MANAGEMENT.
IT LOADS THE DATABASE URL FROM THE .env FILE, CREATES THE SQLALCHEMY ENGINE,
 AND PROVIDES A SESSIONMAKER FOR DATABASE OPERATIONS.'''
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
PROJECT_DIR = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_DIR / ".env")

import os

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing from .env")

engine = create_engine(
    DATABASE_URL,
    connect_args={"connect_timeout": 5},
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)
import app.services.ledger_protection