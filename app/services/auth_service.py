"""
Authentication service for handling login and token operations.
"""
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AuthenticationException
from app.core.logging import get_logger
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password
)
from app.models.user import User
from app.schemas.auth import TokenResponse
from app.services.user_service import UserService

logger = get_logger(__name__)
settings = get_settings()


class AuthService:
    """Service class for authentication operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_service = UserService(db)
    
    async def authenticate(
        self,
        username_or_email: str,
        password: str
    ) -> TokenResponse:
        """
        Authenticate user and return tokens.
        
        Args:
            username_or_email: User's username or email
            password: User's password
            
        Returns:
            Token response with access and refresh tokens
            
        Raises:
            AuthenticationException: If credentials are invalid
        """
        logger.info(f"Authentication attempt for: {username_or_email}")
        
        # Find user
        user = await self.user_service.get_by_email_or_username(username_or_email)
        
        if not user:
            logger.warning(f"User not found: {username_or_email}")
            raise AuthenticationException("Invalid credentials")
        
        # Check if account is active
        if not user.is_active:
            logger.warning(f"Inactive account login attempt: {user.id}")
            raise AuthenticationException("Account is deactivated")
        
        # Verify password
        if not verify_password(password, user.hashed_password):
            logger.warning(f"Invalid password for user: {user.id}")
            raise AuthenticationException("Invalid credentials")
        
        # Update last login
        await self.user_service.update_last_login(user.id)
        
        # Generate tokens
        access_token = create_access_token(subject=user.id)
        refresh_token = create_refresh_token(subject=user.id)
        
        logger.info(f"User authenticated successfully: {user.id}")
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
    
    async def refresh_access_token(self, refresh_token: str) -> TokenResponse:
        """
        Refresh access token using refresh token.
        
        Args:
            refresh_token: Valid refresh token
            
        Returns:
            New token response
            
        Raises:
            AuthenticationException: If refresh token is invalid
        """
        logger.debug("Refreshing access token")
        
        payload = decode_token(refresh_token)
        
        if not payload:
            raise AuthenticationException("Invalid refresh token")
        
        if payload.get("type") != "refresh":
            raise AuthenticationException("Invalid token type")
        
        user_id = payload.get("sub")
        
        # Verify user still exists and is active
        try:
            user = await self.user_service.get_by_id(user_id)
            if not user.is_active:
                raise AuthenticationException("Account is deactivated")
        except Exception:
            raise AuthenticationException("User not found")
        
        # Generate new tokens
        access_token = create_access_token(subject=user_id)
        new_refresh_token = create_refresh_token(subject=user_id)
        
        logger.info(f"Access token refreshed for user: {user_id}")
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
    
    async def get_current_user(self, token: str) -> User:
        """
        Get current user from access token.
        
        Args:
            token: JWT access token
            
        Returns:
            User object
            
        Raises:
            AuthenticationException: If token is invalid
        """
        payload = decode_token(token)
        
        if not payload:
            raise AuthenticationException("Invalid or expired token")
        
        if payload.get("type") != "access":
            raise AuthenticationException("Invalid token type")
        
        user_id = payload.get("sub")
        
        try:
            user = await self.user_service.get_by_id(user_id)
        except Exception:
            raise AuthenticationException("User not found")
        
        if not user.is_active:
            raise AuthenticationException("Account is deactivated")
        
        return user
