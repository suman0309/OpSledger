from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import Base, engine
from app.models import entities  # noqa: F401
from app.routers.ops import router as ops_router

from app.routers.knowledge import router as knowledge_router

from app.routers.agent import router as agent_router

Base.metadata.create_all(bind=engine)
app = FastAPI(title="OpsLedger API", version="0.1.0")




app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "https://op-sledger.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



app.include_router(ops_router)

app.include_router(knowledge_router)

app.include_router(agent_router)

@app.get("/health")
def health():
    return {"status": "ok", "service": "opsledger"}
