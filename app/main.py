from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.database.postgres import create_tables
from app.api import auth, users, projects, agents, sessions
from app.websocket import chat


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_tables()
    yield


app = FastAPI(
    title="Agent Backend API",
    description="Backend para plataforma multi-agente con proyectos y sesiones",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router,     prefix="/api/auth",     tags=["Auth"])
app.include_router(users.router,    prefix="/api/users",    tags=["Users"])
app.include_router(projects.router, prefix="/api/projects", tags=["Projects"])
app.include_router(agents.router,   prefix="/api/agents",   tags=["Agents"])
app.include_router(sessions.router, prefix="/api/sessions", tags=["Sessions"])
app.include_router(chat.router,     prefix="/ws",           tags=["WebSocket"])


@app.get("/")
async def root():
    return {"message": "Agent Backend API v2.0.0", "status": "running"}


@app.get("/health")
async def health():
    return {"status": "ok"}
