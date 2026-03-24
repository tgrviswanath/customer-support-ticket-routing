import httpx
from app.core.config import settings

NLP_URL = settings.NLP_SERVICE_URL


async def route_ticket(text: str) -> dict:
    async with httpx.AsyncClient() as client:
        r = await client.post(
            f"{NLP_URL}/api/v1/nlp/route",
            json={"text": text},
            timeout=60.0,
        )
        r.raise_for_status()
        return r.json()


async def route_batch(tickets: list[str]) -> list:
    async with httpx.AsyncClient() as client:
        r = await client.post(
            f"{NLP_URL}/api/v1/nlp/route/batch",
            json={"tickets": tickets},
            timeout=120.0,
        )
        r.raise_for_status()
        return r.json()
