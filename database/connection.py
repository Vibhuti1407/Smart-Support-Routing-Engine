import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

def _get_database_url() -> str:
  # 1. Check standard environment variable first
  url = os.getenv("DATABASE_URL")
  if url:
    # Some hosts provide postgres:// instead of postgresql://
    return url.replace("postgres://", "postgresql://", 1)

  # 2. Check Streamlit secrets if running inside Streamlit
  try:
    import streamlit as st

    if "DATABASE_URL" in st.secrets:
      return str(st.secrets["DATABASE_URL"]).replace(
          "postgres://", "postgresql://", 1
      )
  except Exception:
    pass

  # 3. Fallback to local SQLite file
  base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
  db_path = os.path.join(base_dir, "data", "project_db.sqlite")
  return f"sqlite:///{db_path}"


DATABASE_URL = _get_database_url()
connect_args = (
    {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
)

engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db_session():
  return SessionLocal()