import importlib.util
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent


def load(name: str):
    spec = importlib.util.spec_from_file_location(f"{name}_app", ROOT / "services" / name / "app.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


calc = load("calculator")
gw = load("gateway")
calc_client = TestClient(calc.app)


async def calc_backed_client():
    transport = httpx.ASGITransport(app=calc.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://calculator") as c:
        yield c


gw.app.dependency_overrides[gw.get_client] = calc_backed_client
gw_client = TestClient(gw.app)


@pytest.mark.parametrize("op,a,b,expected", [
    ("add", 2, 3, 5), ("subtract", 10, 4, 6), ("multiply", 3, 4, 12),
    ("divide", 9, 2, 4.5), ("power", 2, 10, 1024), ("modulo", 10, 3, 1),
])
def test_calculator_operations(op, a, b, expected):
    r = calc_client.post("/calculate", json={"operation": op, "a": a, "b": b})
    assert r.status_code == 200
    assert r.json()["result"] == expected


@pytest.mark.parametrize("op", ["divide", "modulo"])
def test_division_by_zero(op):
    r = calc_client.post("/calculate", json={"operation": op, "a": 1, "b": 0})
    assert r.status_code == 400


def test_unknown_operation_rejected():
    r = calc_client.post("/calculate", json={"operation": "sqrt", "a": 1, "b": 0})
    assert r.status_code == 422


def test_gateway_post():
    r = gw_client.post("/api/v1/calculate", json={"operation": "add", "a": 1.5, "b": 2})
    assert r.status_code == 200 and r.json()["result"] == 3.5


def test_gateway_get_shortcut():
    r = gw_client.get("/api/v1/multiply", params={"a": 6, "b": 7})
    assert r.status_code == 200 and r.json()["result"] == 42


def test_gateway_passes_errors_through():
    assert gw_client.get("/api/v1/divide", params={"a": 1, "b": 0}).status_code == 400
    assert gw_client.get("/api/v1/nope", params={"a": 1, "b": 2}).status_code == 422


def test_gateway_health_and_operations():
    assert gw_client.get("/health").json()["calculator"] == "ok"
    assert "add" in gw_client.get("/api/v1/operations").json()["operations"]


def test_gateway_upstream_down():
    async def dead_client():
        async with httpx.AsyncClient(base_url="http://127.0.0.1:1", timeout=0.5) as c:
            yield c
    gw.app.dependency_overrides[gw.get_client] = dead_client
    try:
        assert gw_client.post("/api/v1/calculate",
                              json={"operation": "add", "a": 1, "b": 2}).status_code == 503
        assert gw_client.get("/health").json()["calculator"] == "down"
    finally:
        gw.app.dependency_overrides[gw.get_client] = calc_backed_client
