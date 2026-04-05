import asyncio
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.core.service import predict

router = APIRouter(prefix="/api/v1/nlp", tags=["ticket-routing"])


class TicketInput(BaseModel):
    text: str


class BatchInput(BaseModel):
    tickets: list[str]


@router.post("/route")
async def route_ticket(body: TicketInput):
    if not body.text.strip():
        raise HTTPException(status_code=400, detail="text cannot be empty")
    try:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, predict, body.text)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/route/batch")
async def route_batch(body: BatchInput):
    if not body.tickets:
        raise HTTPException(status_code=400, detail="tickets list cannot be empty")
    try:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, lambda: [predict(t) for t in body.tickets])
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
