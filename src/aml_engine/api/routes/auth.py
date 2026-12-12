from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy import select

from aml_engine.database.connection import session_scope
from aml_engine.security.auth import create_token, hash_password, require_user, verify_password
from aml_engine.security.models import UserModel

router = APIRouter(prefix="/auth", tags=["auth"])


class Creds(BaseModel):
    username: str
    password: str


class ProfileUpdate(BaseModel):
    display_name: str = ""
    email: str = ""
    theme_preference: str = "system"


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


def _user_payload(user: UserModel) -> dict:
    roles = [r.strip() for r in (user.roles or "").split(",") if r.strip()]
    return {
        "username": user.username,
        "display_name": user.display_name or user.username,
        "email": user.email or "",
        "roles": roles,
        "theme_preference": user.theme_preference or "system",
    }


def _set_auth_cookie(response: Response, token: str) -> None:
    # HttpOnly cookie for browser/UI navigation; API clients can continue using Bearer tokens.
    response.set_cookie(
        key="aml_access_token",
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,
        path="/",
        max_age=60 * 60 * 12,
    )


def _clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(key="aml_access_token", path="/")


@router.post("/bootstrap")
def bootstrap(body: Creds, response: Response):
    with session_scope() as s:
        existing = s.scalar(select(UserModel).limit(1))
        if existing:
            # dev convenience: allow resetting the single existing admin password by username match
            users = list(s.scalars(select(UserModel)).all())
            if len(users) == 1 and users[0].username == body.username:
                users[0].password_hash = hash_password(body.password)
                token = create_token(users[0].username, [r.strip() for r in (users[0].roles or "").split(",") if r.strip()])
                _set_auth_cookie(response, token)
                return {"status": "ok", "username": body.username, "reset": True}
            raise HTTPException(status_code=400, detail="users already exist; use the existing account or reset the DB (delete data/aml.db)")
        user = UserModel(
            username=body.username,
            password_hash=hash_password(body.password),
            roles="admin,compliance_officer,analyst",
            display_name=body.username,
        )
        s.add(user)
    token = create_token(body.username, ["admin", "compliance_officer", "analyst"])
    _set_auth_cookie(response, token)
    return {"status": "ok", "username": body.username}


@router.post("/login")
def login(body: Creds, response: Response):
    with session_scope() as s:
        user = s.get(UserModel, body.username)
        if not user:
            user = s.scalar(select(UserModel).where(UserModel.email == body.username))
        if not user or not verify_password(body.password, user.password_hash):
            raise HTTPException(status_code=401, detail="invalid credentials")
        roles = [r.strip() for r in (user.roles or "").split(",") if r.strip()]
        token = create_token(user.username, roles)
        payload = _user_payload(user)
        payload.update({"access_token": token, "token_type": "bearer"})
        _set_auth_cookie(response, token)
        return payload


@router.post("/logout")
def logout(response: Response):
    _clear_auth_cookie(response)
    return {"status": "ok"}


@router.get("/me")
def me(user: dict = Depends(require_user)):
    with session_scope() as s:
        row = s.get(UserModel, user["sub"])
        if not row:
            raise HTTPException(status_code=404, detail="user not found")
        return _user_payload(row)


@router.patch("/me")
def update_me(body: ProfileUpdate, user: dict = Depends(require_user)):
    if body.theme_preference not in {"system", "dark", "light"}:
        raise HTTPException(status_code=400, detail="invalid theme preference")
    with session_scope() as s:
        row = s.get(UserModel, user["sub"])
        if not row:
            raise HTTPException(status_code=404, detail="user not found")
        row.display_name = (body.display_name or row.username).strip()
        row.email = (body.email or "").strip()
        row.theme_preference = body.theme_preference
        s.add(row)
        s.flush()
        return _user_payload(row)


@router.post("/change-password")
def change_password(body: PasswordChange, user: dict = Depends(require_user)):
    if len(body.new_password) < 8:
        raise HTTPException(status_code=400, detail="password must be at least 8 characters")
    with session_scope() as s:
        row = s.get(UserModel, user["sub"])
        if not row or not verify_password(body.current_password, row.password_hash):
            raise HTTPException(status_code=400, detail="current password is incorrect")
        row.password_hash = hash_password(body.new_password)
        s.add(row)
        return {"status": "ok"}


@router.get("/users")
def list_users(user: dict = Depends(require_user)):
    roles = set(user.get("roles", []))
    if not roles.intersection({"admin", "compliance_officer"}):
        raise HTTPException(status_code=403, detail="insufficient role")
    with session_scope() as s:
        rows = s.scalars(select(UserModel).order_by(UserModel.username)).all()
        return [_user_payload(r) for r in rows]
