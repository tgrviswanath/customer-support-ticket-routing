from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.core.service import route_ticket, route_batch
import httpx

router = APIRouter(prefix="/api/v1", tags=["tickets"])


class TicketInput(BaseModel):
    text: str


class BatchInput(BaseModel):
    tickets: list[str]


def _handle(e: Exception):
    if isinstance(e, httpx.ConnectError):
        raise HTTPException(status_code=503, detail="NLP service unavailable")
    if isinstance(e, httpx.HTTPStatusError):
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    raise HTTPException(status_code=500, detail=str(e))


@router.post("/route")
async def route(body: TicketInput):
    try:
        return await route_ticket(body.text)
    except Exception as e:
        _handle(e)


@router.post("/route/batch")
async def route_batch_endpoint(body: BatchInput):
    try:
        return await route_batch(body.tickets)
    except Exception as e:
        _handle(e)
