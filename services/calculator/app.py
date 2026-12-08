"""Calculator service: does the arithmetic. Internal service, called by the gateway."""
import math
import operator
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

Op = Literal["add", "subtract", "multiply", "divide", "power", "modulo"]

OPERATIONS = {
    "add": operator.add,
    "subtract": operator.sub,
    "multiply": operator.mul,
    "divide": operator.truediv,
    "power": operator.pow,
    "modulo": operator.mod,
}


class CalcRequest(BaseModel):
    operation: Op
    a: float
    b: float


class CalcResponse(BaseModel):
    operation: Op
    a: float
    b: float
    result: float


app = FastAPI(title="calculator-service", version="1.0.0")


def compute(operation: str, a: float, b: float) -> float:
    if operation in ("divide", "modulo") and b == 0:
        raise HTTPException(status_code=400, detail="Division by zero is not allowed")
    try:
        result = OPERATIONS[operation](a, b)
    except (OverflowError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid calculation: {exc}")
    if isinstance(result, complex):
        raise HTTPException(status_code=400, detail="Result is not a real number")
    if not math.isfinite(result):
        raise HTTPException(status_code=400, detail="Result is too large")
    return result


@app.get("/health")
def health():
    return {"status": "ok", "service": "calculator"}


@app.get("/operations")
def operations():
    return {"operations": list(OPERATIONS)}


@app.post("/calculate", response_model=CalcResponse)
def calculate(req: CalcRequest):
    return CalcResponse(
        operation=req.operation, a=req.a, b=req.b,
        result=compute(req.operation, req.a, req.b),
    )
