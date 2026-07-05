from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, journal
from app.database import connect_to_db, close_db_connection
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_db()
    yield
    await close_db_connection()

app = FastAPI(title="eJournal API", lifespan=lifespan)

# ====== НАСТРОЙКА CORS (ДОБАВЬТЕ ЭТОТ БЛОК) ======
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["*"],
)
# ==================================================

app.include_router(auth.router)
app.include_router(journal.router)

@app.get("/")
async def root():
    return {"message": "eJournal API работает"}