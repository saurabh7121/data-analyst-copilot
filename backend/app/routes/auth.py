from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.schemas.auth import (
    AuthResponse,
    ForgotPasswordRequest,
    GoogleAuthRequest,
    LoginRequest,
    MessageResponse,
    ResetPasswordRequest,
    SignupRequest,
    UserPublic,
)
from app.services.auth_service import AuthException, auth_service, decode_access_token

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> UserPublic:
    """FastAPI dependency that validates the Bearer JWT and returns the authenticated user."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error_code": "NOT_AUTHENTICATED", "message": "Authentication required."},
        )
    try:
        return decode_access_token(credentials.credentials)
    except AuthException as ae:
        raise HTTPException(
            status_code=ae.status_code,
            detail={"error_code": ae.error_code, "message": ae.message},
        )


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def signup(payload: SignupRequest):
    try:
        token, user = await auth_service.signup(payload.full_name, payload.email, payload.password)
        return AuthResponse(access_token=token, user=user)
    except AuthException as ae:
        raise HTTPException(
            status_code=ae.status_code,
            detail={"error_code": ae.error_code, "message": ae.message},
        )


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest):
    try:
        token, user = await auth_service.login(payload.email, payload.password)
        return AuthResponse(access_token=token, user=user)
    except AuthException as ae:
        raise HTTPException(
            status_code=ae.status_code,
            detail={"error_code": ae.error_code, "message": ae.message},
        )


@router.post("/google", response_model=AuthResponse)
async def google_login(payload: GoogleAuthRequest):
    try:
        token, user = await auth_service.google_login(payload.id_token)
        return AuthResponse(access_token=token, user=user)
    except AuthException as ae:
        raise HTTPException(
            status_code=ae.status_code,
            detail={"error_code": ae.error_code, "message": ae.message},
        )


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(payload: ForgotPasswordRequest):
    dev_token = await auth_service.request_password_reset(payload.email)
    return MessageResponse(
        message="If an account with that email exists, a password reset token has been generated.",
        reset_token_dev=dev_token,
    )


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(payload: ResetPasswordRequest):
    try:
        await auth_service.reset_password(payload.token, payload.new_password)
        return MessageResponse(message="Password has been reset successfully. You can now sign in.")
    except AuthException as ae:
        raise HTTPException(
            status_code=ae.status_code,
            detail={"error_code": ae.error_code, "message": ae.message},
        )


@router.get("/me", response_model=UserPublic)
async def get_me(current_user: UserPublic = Depends(get_current_user)):
    return current_user
