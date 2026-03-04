"""
User management API routes.
Handles CRUD operations for users.
"""
from math import ceil
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CurrentUser, DbSession, SuperUser
from app.core.exceptions import (
    DatabaseException,
    DuplicateException,
    NotFoundException,
    ValidationException
)
from app.core.logging import get_logger
from app.schemas.auth import MessageResponse
from app.schemas.user import (
    PasswordChange,
    UserListResponse,
    UserResponse,
    UserUpdate
)
from app.services.user_service import UserService

logger = get_logger(__name__)

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "",
    response_model=UserListResponse,
    summary="List all users",
    description="Get paginated list of all users (superuser only)."
)
async def list_users(
    db: DbSession,
    current_user: SuperUser,
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    is_active: Optional[bool] = Query(None, description="Filter by active status")
) -> UserListResponse:
    """
    List all users with pagination.
    
    - **page**: Page number (starts from 1)
    - **page_size**: Number of items per page (max 100)
    - **is_active**: Optional filter by active status
    
    Requires superuser privileges.
    """
    logger.info(f"List users request by superuser: {current_user.id}")
    
    user_service = UserService(db)
    users, total = await user_service.list_users(
        page=page,
        page_size=page_size,
        is_active=is_active
    )
    
    return UserListResponse(
        users=[UserResponse.model_validate(u) for u in users],
        total=total,
        page=page,
        page_size=page_size,
        pages=ceil(total / page_size) if total > 0 else 1
    )


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get user by ID",
    description="Get a specific user's profile by their ID."
)
async def get_user(
    user_id: str,
    db: DbSession,
    current_user: CurrentUser
) -> UserResponse:
    """
    Get user by ID.
    
    Regular users can only view their own profile.
    Superusers can view any profile.
    """
    logger.debug(f"Get user request: {user_id} by {current_user.id}")
    
    # Non-superusers can only view their own profile
    if not current_user.is_superuser and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own profile"
        )
    
    try:
        user_service = UserService(db)
        user = await user_service.get_by_id(user_id)
        return UserResponse.model_validate(user)
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message
        )


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update user",
    description="Update user profile information."
)
async def update_user(
    user_id: str,
    update_data: UserUpdate,
    db: DbSession,
    current_user: CurrentUser
) -> UserResponse:
    """
    Update user profile.
    
    Regular users can only update their own profile.
    Superusers can update any profile.
    
    All fields are optional - only provided fields will be updated.
    """
    logger.info(f"Update user request: {user_id} by {current_user.id}")
    
    # Non-superusers can only update their own profile
    if not current_user.is_superuser and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own profile"
        )
    
    try:
        user_service = UserService(db)
        user = await user_service.update_user(user_id, update_data)
        logger.info(f"User updated: {user_id}")
        return UserResponse.model_validate(user)
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message
        )
    except DuplicateException as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=e.message
        )


@router.post(
    "/{user_id}/change-password",
    response_model=MessageResponse,
    summary="Change password",
    description="Change user's password (requires current password)."
)
async def change_password(
    user_id: str,
    password_data: PasswordChange,
    db: DbSession,
    current_user: CurrentUser
) -> MessageResponse:
    """
    Change user's password.
    
    Users can only change their own password.
    Requires current password for verification.
    """
    logger.info(f"Password change request for user: {user_id}")
    
    # Users can only change their own password
    if current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only change your own password"
        )
    
    try:
        user_service = UserService(db)
        await user_service.change_password(
            user_id=user_id,
            current_password=password_data.current_password,
            new_password=password_data.new_password
        )
        logger.info(f"Password changed for user: {user_id}")
        return MessageResponse(message="Password changed successfully")
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message
        )
    except ValidationException as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message
        )


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete user",
    description="Permanently delete a user account."
)
async def delete_user(
    user_id: str,
    db: DbSession,
    current_user: CurrentUser
) -> None:
    """
    Delete user account.
    
    Regular users can only delete their own account.
    Superusers can delete any account.
    """
    logger.info(f"Delete user request: {user_id} by {current_user.id}")
    
    # Non-superusers can only delete their own account
    if not current_user.is_superuser and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own account"
        )
    
    try:
        user_service = UserService(db)
        await user_service.delete_user(user_id)
        logger.info(f"User deleted: {user_id}")
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message
        )


@router.post(
    "/{user_id}/deactivate",
    response_model=UserResponse,
    summary="Deactivate user",
    description="Deactivate a user account (superuser only)."
)
async def deactivate_user(
    user_id: str,
    db: DbSession,
    current_user: SuperUser
) -> UserResponse:
    """
    Deactivate a user account.
    
    Deactivated users cannot log in.
    Requires superuser privileges.
    """
    logger.info(f"Deactivate user request: {user_id} by {current_user.id}")
    
    try:
        user_service = UserService(db)
        user = await user_service.deactivate_user(user_id)
        logger.info(f"User deactivated: {user_id}")
        return UserResponse.model_validate(user)
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message
        )


@router.post(
    "/{user_id}/activate",
    response_model=UserResponse,
    summary="Activate user",
    description="Activate a deactivated user account (superuser only)."
)
async def activate_user(
    user_id: str,
    db: DbSession,
    current_user: SuperUser
) -> UserResponse:
    """
    Activate a user account.
    
    Requires superuser privileges.
    """
    logger.info(f"Activate user request: {user_id} by {current_user.id}")
    
    try:
        user_service = UserService(db)
        user = await user_service.activate_user(user_id)
        logger.info(f"User activated: {user_id}")
        return UserResponse.model_validate(user)
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message
        )
