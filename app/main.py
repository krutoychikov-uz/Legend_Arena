from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import AsyncSessionLocal, Base, engine
from app.routers import arena, collection, gacha, leaderboard, missions, profile
from app.seed import seed_heroes

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:
        await seed_heroes(session)
    yield


app = FastAPI(title="LEGEND ARENA API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(profile.router)
app.include_router(collection.router)
app.include_router(gacha.router)
app.include_router(arena.router)
app.include_router(missions.router)
app.include_router(leaderboard.router)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/health")
async def health_check():
    return {"status": "ok", "game": "LEGEND ARENA"}


@app.get("/")
async def serve_mini_app():
    return FileResponse(str(STATIC_DIR / "index.html"))
