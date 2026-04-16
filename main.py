from fastapi import FastAPI
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from contextlib import asynccontextmanager
from services.sync_service import sync_orders

scheduler = AsyncIOScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Corre al arrancar
    await sync_orders()
    # Programa cada 30 min
    scheduler.add_job(sync_orders, "interval", minutes=30)
    scheduler.start()
    yield
    scheduler.shutdown()

app = FastAPI(lifespan=lifespan)

@app.post("/sync/orders")
async def trigger_sync():
    result = await sync_orders()
    return result

@app.get("/health")
async def health():
    return {"status": "ok"}