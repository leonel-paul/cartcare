from sqlalchemy import create_engine

from app.config import settings

# pre_ping replaces connections Neon closed while the database was idle.
engine = create_engine(settings.sqlalchemy_database_url, pool_pre_ping=True)
