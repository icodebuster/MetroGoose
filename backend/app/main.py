"""MetroGoose API. Run with: uvicorn app.main:app --reload"""
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from .api import auth, data, money, planning, settings, spending
from .config import get_settings
from .db import get_db

s = get_settings()
app = FastAPI(title="MetroGoose API", version="0.1.0", description="Household money: bank statements, receipts, categories and planning.")
app.add_middleware(CORSMiddleware, allow_origins=s.cors_list, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

for r in (auth.router, money.router, planning.router, spending.router, data.router, settings.router):
    app.include_router(r)


@app.get("/api/health", tags=["health"])
def health(db: Session = Depends(get_db)):
    """For load balancers and uptime checks. No login needed."""
    db.execute(text("select 1"))
    return {"status": "ok", "app": s.app_name}
