"""API gateway: the public entry point. Forwards requests to the calculator service."""
import os
from typing import AsyncIterator

import httpx
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

CALCULATOR_URL = os.getenv("CALCULATOR_URL", "http://localhost:8001")
TIMEOUT = float(os.getenv("UPSTREAM_TIMEOUT", "5"))

app = FastAPI(title="calculator-gateway", version="1.0.0")


class CalcRequest(BaseModel):
    operation: str
    a: float
    b: float


async def get_client() -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(base_url=CALCULATOR_URL, timeout=TIMEOUT) as client:
        yield client


async def forward(client: httpx.AsyncClient, method: str, path: str, **kwargs):
    try:
        resp = await client.request(method, path, **kwargs)
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Calculator service unavailable")
    return JSONResponse(status_code=resp.status_code, content=resp.json())


@app.get("/health")
async def health(client: httpx.AsyncClient = Depends(get_client)):
    try:
        resp = await client.get("/health")
        upstream = "ok" if resp.status_code == 200 else "degraded"
    except httpx.HTTPError:
        upstream = "down"
    return {"status": "ok", "service": "gateway", "calculator": upstream}


@app.get("/api/v1/operations")
async def operations(client: httpx.AsyncClient = Depends(get_client)):
    return await forward(client, "GET", "/operations")


@app.post("/api/v1/calculate")
async def calculate(req: CalcRequest, client: httpx.AsyncClient = Depends(get_client)):
    return await forward(client, "POST", "/calculate", json=req.model_dump())


@app.get("/api/v1/{operation}")
async def calculate_get(operation: str, a: float, b: float,
                        client: httpx.AsyncClient = Depends(get_client)):
    """Shortcut, e.g. GET /api/v1/add?a=2&b=3"""
    return await forward(client, "POST", "/calculate",
                         json={"operation": operation, "a": a, "b": b})
