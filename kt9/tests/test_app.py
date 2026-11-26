import pytest

from conftest import auth, new_user_data

pytestmark = pytest.mark.asyncio


async def test_register(event_loop, client):
    data = new_user_data()

    response = await client.post("/register", json=data)

    assert response.status_code == 201
    assert "access_token" in response.json()


async def test_login(event_loop, client, registered_user):
    data = {"username": registered_user["username"], "password": registered_user["password"]}

    response = await client.post("/login", json=data)

    assert response.status_code == 200
    assert "access_token" in response.json()


async def test_get_profile(event_loop, client, registered_user):
    response = await client.get("/profile", headers=auth(registered_user["token"]))

    assert response.status_code == 200
    assert response.json() == {
        "username": registered_user["username"],
        "email": registered_user["email"],
        "name": "Test User",
    }


async def test_update_profile(event_loop, client, registered_user):
    new_email = f"new_{registered_user['email']}"
    data = {"email": new_email, "name": "Test User 2"}

    response = await client.put("/profile", headers=auth(registered_user["token"]), json=data)

    assert response.status_code == 200
    assert response.json() == {"username": registered_user["username"], "email": new_email, "name": "Test User 2"}

    profile = await client.get("/profile", headers=auth(registered_user["token"]))
    assert profile.json()["name"] == "Test User 2"


async def test_register_duplicate_username_returns_409(event_loop, client, registered_user):
    response = await client.post("/register", json=new_user_data() | {"username": registered_user["username"]})

    assert response.status_code == 409


@pytest.mark.parametrize(
    "field, value",
    [
        ("email", "not-an-email"),
        ("password", "123"),
        ("username", "ab"),
        ("username", "bad name!"),
        ("name", ""),
    ],
)
async def test_register_with_invalid_data_returns_422(event_loop, client, field, value):
    data = new_user_data() | {field: value}

    response = await client.post("/register", json=data)

    assert response.status_code == 422


async def test_login_with_wrong_password_returns_401(event_loop, client, registered_user):
    response = await client.post("/login", json={"username": registered_user["username"], "password": "wrong"})

    assert response.status_code == 401


async def test_login_unknown_user_returns_401(event_loop, client):
    response = await client.post("/login", json={"username": "nobody_here", "password": "testpass"})

    assert response.status_code == 401


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer fake-token"}], ids=["no-token", "fake-token"])
async def test_profile_without_valid_token_returns_401(event_loop, client, headers):
    response = await client.get("/profile", headers=headers)

    assert response.status_code == 401


async def test_update_profile_with_invalid_email_returns_422(event_loop, client, registered_user):
    response = await client.put(
        "/profile", headers=auth(registered_user["token"]), json={"email": "broken", "name": "X"}
    )

    assert response.status_code == 422


async def test_password_is_not_returned_in_profile(event_loop, client, registered_user):
    response = await client.get("/profile", headers=auth(registered_user["token"]))

    assert "password" not in response.text
    assert registered_user["password"] not in response.text


async def test_users_see_only_their_own_profile(event_loop, client, registered_user):
    other_user = new_user_data()
    other_token = (await client.post("/register", json=other_user)).json()["access_token"]

    response = await client.get("/profile", headers=auth(other_token))

    assert response.json()["username"] == other_user["username"]
    assert response.json()["username"] != registered_user["username"]


@pytest.mark.xfail(strict=True, reason="Дефект APP-1: email не проверяется на уникальность")
async def test_register_duplicate_email_returns_409(event_loop, client, registered_user):
    data = new_user_data() | {"email": registered_user["email"]}

    response = await client.post("/register", json=data)

    assert response.status_code == 409
