"""
Authentication API routes.
Handles login, token refresh, and registration.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import AuthenticationException, DuplicateException
from app.core.logging import get_logger
from app.schemas.auth import (
    LoginRequest,
    MessageResponse,
    TokenRefreshRequest,
    TokenResponse
)
from app.schemas.user import UserCreate, UserResponse
from app.services.auth_service import AuthService
from app.services.user_service import UserService

logger = get_logger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register new user",
    description="Create a new user account with email, username, and password."
)
async def register(
    user_data: UserCreate,
    db: DbSession
) -> UserResponse:
    """
    Register a new user.
    
    - **email**: Valid email address (unique)
    - **username**: 3-50 alphanumeric characters (unique)
    - **password**: Min 8 chars with uppercase, lowercase, number, special char
    - **full_name**: Optional full name
    """
    logger.info(f"Registration request for email: {user_data.email}")
    
    try:
        user_service = UserService(db)
        user = await user_service.create_user(user_data)
        logger.info(f"User registered successfully: {user.id}")
        return UserResponse.model_validate(user)
    except DuplicateException as e:
        logger.warning(f"Registration failed - duplicate: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=e.message
        )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login user",
    description="Authenticate with username/email and password to receive tokens."
)
async def login(
    credentials: LoginRequest,
    db: DbSession
) -> TokenResponse:
    """
    Authenticate user and return JWT tokens.
    
    - **username_or_email**: Username or email address
    - **password**: User's password
    
    Returns access token and refresh token.
    """
    logger.info(f"Login attempt: {credentials.username_or_email}")
    
    try:
        auth_service = AuthService(db)
        tokens = await auth_service.authenticate(
            username_or_email=credentials.username_or_email,
            password=credentials.password
        )
        return tokens
    except AuthenticationException as e:
        logger.warning(f"Login failed: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=e.message,
            headers={"WWW-Authenticate": "Bearer"}
        )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token",
    description="Get new access token using refresh token."
)
async def refresh_token(
    request: TokenRefreshRequest,
    db: DbSession
) -> TokenResponse:
    """
    Refresh access token.
    
    - **refresh_token**: Valid refresh token from login
    
    Returns new access and refresh tokens.
    """
    logger.debug("Token refresh request")
    
    try:
        auth_service = AuthService(db)
        tokens = await auth_service.refresh_access_token(request.refresh_token)
        return tokens
    except AuthenticationException as e:
        logger.warning(f"Token refresh failed: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=e.message,
            headers={"WWW-Authenticate": "Bearer"}
        )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user",
    description="Get the currently authenticated user's profile."
)
async def get_me(current_user: CurrentUser) -> UserResponse:
    """
    Get current authenticated user's profile.
    
    Requires valid access token in Authorization header.
    """
    logger.debug(f"Profile request for user: {current_user.id}")
    return UserResponse.model_validate(current_user)


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Logout user",
    description="Logout current user (client should discard tokens)."
)
async def logout(current_user: CurrentUser) -> MessageResponse:
    """
    Logout current user.
    
    Note: Since we use stateless JWTs, this endpoint is mainly for
    documentation. The client should discard tokens on logout.
    For production, consider implementing token blacklisting.
    """
    logger.info(f"User logged out: {current_user.id}")
    return MessageResponse(
        message="Successfully logged out. Please discard your tokens.",
        success=True
    )
