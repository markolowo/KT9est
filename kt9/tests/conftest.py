import os
import uuid

import httpx
import pytest_asyncio

from app import app

API_URL = os.environ.get("API_URL")


def new_user_data():
    username = f"user_{uuid.uuid4().hex[:8]}"
    return {
        "username": username,
        "password": "testpass",
        "email": f"{username}@example.com",
        "name": "Test User",
    }


@pytest_asyncio.fixture
async def client():
    if API_URL:
        async with httpx.AsyncClient(base_url=API_URL, timeout=15) as real_client:
            yield real_client
    else:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver/api") as app_client:
            yield app_client


@pytest_asyncio.fixture
async def registered_user(client):
    data = new_user_data()
    response = await client.post("/register", json=data)
    data["token"] = response.json()["access_token"]
    return data


def auth(token):
    return {"Authorization": f"Bearer {token}"}
