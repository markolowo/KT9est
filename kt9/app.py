import hashlib
import secrets

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, EmailStr, Field

app = FastAPI(title="Profile service")
router = APIRouter(prefix="/api")

users = {}
tokens = {}


class RegisterData(BaseModel):
    username: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=6, max_length=100)
    email: EmailStr
    name: str = Field(min_length=1, max_length=100)


class LoginData(BaseModel):
    username: str
    password: str


class ProfileUpdate(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=100)


class Profile(BaseModel):
    username: str
    email: str
    name: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000).hex()


def issue_token(username):
    token = secrets.token_hex(32)
    tokens[token] = username
    return Token(access_token=token)


def current_username(authorization: str = Header(default="")):
    token = authorization.removeprefix("Bearer ").strip()
    username = tokens.get(token)
    if not username:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Нужен действительный токен")
    return username


def to_profile(username):
    user = users[username]
    return Profile(username=username, email=user["email"], name=user["name"])


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=Token)
async def register(data: RegisterData):
    if data.username in users:
        raise HTTPException(status.HTTP_409_CONFLICT, "Пользователь уже существует")

    salt = secrets.token_bytes(16)
    users[data.username] = {
        "salt": salt,
        "password_hash": hash_password(data.password, salt),
        "email": data.email,
        "name": data.name,
    }
    return issue_token(data.username)


@router.post("/login", response_model=Token)
async def login(data: LoginData):
    user = users.get(data.username)
    if not user or hash_password(data.password, user["salt"]) != user["password_hash"]:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Неверное имя пользователя или пароль")
    return issue_token(data.username)


@router.get("/profile", response_model=Profile)
async def get_profile(username: str = Depends(current_username)):
    return to_profile(username)


@router.put("/profile", response_model=Profile)
async def update_profile(data: ProfileUpdate, username: str = Depends(current_username)):
    users[username]["email"] = data.email
    users[username]["name"] = data.name
    return to_profile(username)


app.include_router(router)
