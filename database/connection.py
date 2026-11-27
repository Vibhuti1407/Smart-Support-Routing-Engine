import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker


def _get_database_url() -> str:
  url = os.getenv("DATABASE_URL")
  if url:
    return url.replace("postgres://", "postgresql://", 1)

  try:
    import streamlit as st

    if "DATABASE_URL" in st.secrets:
      return str(st.secrets["DATABASE_URL"]).replace(
          "postgres://", "postgresql://", 1
      )
  except Exception:
    pass

  base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
  db_path = os.path.join(base_dir, "data", "project_db.sqlite")
  return f"sqlite:///{db_path}"


DATABASE_URL = _get_database_url()
connect_args = (
    {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
)

engine = create_engine(
    DATABASE_URL, connect_args=connect_args, pool_pre_ping=True
)
Base = declarative_base()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db_session():
  return SessionLocal()