from pydantic import BaseModel


class LoginRequest(BaseModel):
    # Accept enterprise/internal domains (e.g. ".local") without email-validator restrictions.
    email: str
    password: str
    otp: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict


class RefreshRequest(BaseModel):
    refresh_token: str


class SwitchRoleRequest(BaseModel):
    target_role: str
    refresh_token: str | None = None


class RegisterRequest(BaseModel):
    email: str
    username: str
    full_name: str
    password: str


class PermissionsResponse(BaseModel):
    effective_role: str
    is_impersonating: bool
    original_role: str | None
    accessible_pages: list[str]
    api_permissions: list[str]
