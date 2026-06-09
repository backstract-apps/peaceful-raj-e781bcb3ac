

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

engine = create_engine(
     "sqlite+libsql:///embedded.db",
     connect_args={
         "sync_url": "libsql://coll-e8c6ba0836864a4d90d8a55aed737ceb-mayson.aws-ap-south-1.turso.io",
         "auth_token": "eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.eyJpYXQiOjE3ODA5OTUyNjIsInAiOnsicm9hIjp7Im5zIjpbIjAxOWVhYjk3LTAxMDEtN2NkMi04YmY0LTU2YzQxYjM1MzZkMCJdfSwicnciOnsibnMiOlsiMDE5ZWFiOTctMDEwMS03Y2QyLThiZjQtNTZjNDFiMzUzNmQwIl19fSwicmlkIjoiM2I3ZjE4OWQtMzU2ZS00NTNiLTgyZDgtZmMyNTA4NDNkZGUyIn0.X_bjKowi667yiZuPAwNU0ZIaPTs2yYP433qQYkXRxlner5Kdgt_Cp4xGFUFU_NWU6Z82J738Ut6UvSk9n4QICg",
     },
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)
Base = declarative_base()

