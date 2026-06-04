from __future__ import annotations

from httpx import AsyncClient

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
USERS = "/api/v1/users"


async def _make_user(client: AsyncClient, email: str, role: str = "customer") -> None:
    resp = await client.post(
        REGISTER, json={"email": email, "password": "supersecret", "role": role}
    )
    assert resp.status_code == 201, resp.text


async def _admin_token(client: AsyncClient) -> str:
    await _make_user(client, "admin@example.com", role="admin")
    resp = await client.post(
        LOGIN, data={"username": "admin@example.com", "password": "supersecret"}
    )
    return resp.json()["access_token"]


async def test_list_users_is_paginated(client: AsyncClient) -> None:
    token = await _admin_token(client)
    for i in range(4):
        await _make_user(client, f"user{i}@example.com")
    # 4 customers + 1 admin = 5 total
    headers = {"Authorization": f"Bearer {token}"}

    resp = await client.get(f"{USERS}?page=1&page_size=2", headers=headers)
    assert resp.status_code == 200
    body = resp.json()

    assert len(body["data"]) == 2
    pg = body["meta"]["pagination"]
    assert pg["page"] == 1
    assert pg["page_size"] == 2
    assert pg["total_items"] == 5
    assert pg["total_pages"] == 3
    assert pg["has_next"] is True
    assert pg["has_previous"] is False


async def test_list_users_last_page(client: AsyncClient) -> None:
    token = await _admin_token(client)
    for i in range(4):
        await _make_user(client, f"user{i}@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    resp = await client.get(f"{USERS}?page=3&page_size=2", headers=headers)
    body = resp.json()
    pg = body["meta"]["pagination"]
    assert len(body["data"]) == 1
    assert pg["has_next"] is False
    assert pg["has_previous"] is True


async def test_list_users_requires_admin(client: AsyncClient) -> None:
    # A customer token must not be able to list users.
    await _make_user(client, "cust@example.com")
    login = await client.post(
        LOGIN, data={"username": "cust@example.com", "password": "supersecret"}
    )
    token = login.json()["access_token"]
    resp = await client.get(USERS, headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403


async def test_page_size_over_max_rejected(client: AsyncClient) -> None:
    token = await _admin_token(client)
    resp = await client.get(f"{USERS}?page_size=1000", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 422
