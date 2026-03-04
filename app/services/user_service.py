"""
User service containing business logic for user operations.
Handles CRUD operations and user management.
"""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    DatabaseException,
    DuplicateException,
    NotFoundException,
    ValidationException
)
from app.core.logging import get_logger
from app.core.security import get_password_hash, verify_password
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate

logger = get_logger(__name__)


class UserService:
    """Service class for user-related operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_user(self, user_data: UserCreate) -> User:
        """
        Create a new user.
        
        Args:
            user_data: User creation data
            
        Returns:
            Created user object
            
        Raises:
            DuplicateException: If email or username already exists
            DatabaseException: If database operation fails
        """
        logger.info(f"Creating new user with email: {user_data.email}")
        
        # Check for existing user
        existing = await self._get_by_email_or_username(
            email=user_data.email,
            username=user_data.username
        )
        
        if existing:
            if existing.email == user_data.email:
                raise DuplicateException("User", "email", user_data.email)
            raise DuplicateException("User", "username", user_data.username)
        
        # Create user with hashed password
        user = User(
            email=user_data.email,
            username=user_data.username,
            hashed_password=get_password_hash(user_data.password),
            full_name=user_data.full_name,
            bio=user_data.bio
        )
        
        try:
            self.db.add(user)
            await self.db.commit()
            await self.db.refresh(user)
            logger.info(f"User created successfully: {user.id}")
            return user
        except IntegrityError as e:
            await self.db.rollback()
            logger.error(f"Database integrity error creating user: {e}")
            raise DuplicateException("User", "email or username", user_data.email)
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creating user: {e}")
            raise DatabaseException("Failed to create user")
    
    async def get_by_id(self, user_id: str) -> User:
        """
        Get user by ID.
        
        Args:
            user_id: User's UUID
            
        Returns:
            User object
            
        Raises:
            NotFoundException: If user not found
        """
        logger.debug(f"Fetching user by ID: {user_id}")
        
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            logger.warning(f"User not found: {user_id}")
            raise NotFoundException("User", user_id)
        
        return user
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()
    
    async def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        result = await self.db.execute(
            select(User).where(User.username == username)
        )
        return result.scalar_one_or_none()
    
    async def _get_by_email_or_username(
        self,
        email: str,
        username: str
    ) -> Optional[User]:
        """Get user by email or username."""
        result = await self.db.execute(
            select(User).where(
                or_(User.email == email, User.username == username)
            )
        )
        return result.scalar_one_or_none()
    
    async def get_by_email_or_username(self, identifier: str) -> Optional[User]:
        """Get user by email or username (single identifier)."""
        result = await self.db.execute(
            select(User).where(
                or_(
                    User.email == identifier,
                    User.username == identifier.lower()
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def update_user(
        self,
        user_id: str,
        update_data: UserUpdate
    ) -> User:
        """
        Update user profile.
        
        Args:
            user_id: User's UUID
            update_data: Fields to update
            
        Returns:
            Updated user object
            
        Raises:
            NotFoundException: If user not found
            DuplicateException: If new email/username conflicts
        """
        logger.info(f"Updating user: {user_id}")
        
        user = await self.get_by_id(user_id)
        
        # Get non-None update fields
        update_dict = update_data.model_dump(exclude_unset=True)
        
        if not update_dict:
            logger.debug("No fields to update")
            return user
        
        # Check for duplicate email/username
        if "email" in update_dict and update_dict["email"] != user.email:
            existing = await self.get_by_email(update_dict["email"])
            if existing:
                raise DuplicateException("User", "email", update_dict["email"])
        
        if "username" in update_dict and update_dict["username"] != user.username:
            existing = await self.get_by_username(update_dict["username"])
            if existing:
                raise DuplicateException("User", "username", update_dict["username"])
        
        # Apply updates
        for field, value in update_dict.items():
            setattr(user, field, value)
        
        try:
            await self.db.commit()
            await self.db.refresh(user)
            logger.info(f"User updated successfully: {user_id}")
            return user
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error updating user: {e}")
            raise DatabaseException("Failed to update user")
    
    async def change_password(
        self,
        user_id: str,
        current_password: str,
        new_password: str
    ) -> bool:
        """
        Change user's password.
        
        Args:
            user_id: User's UUID
            current_password: Current password for verification
            new_password: New password to set
            
        Returns:
            True if password changed successfully
            
        Raises:
            NotFoundException: If user not found
            ValidationException: If current password is incorrect
        """
        logger.info(f"Changing password for user: {user_id}")
        
        user = await self.get_by_id(user_id)
        
        if not verify_password(current_password, user.hashed_password):
            logger.warning(f"Invalid current password for user: {user_id}")
            raise ValidationException("Current password is incorrect")
        
        user.hashed_password = get_password_hash(new_password)
        
        try:
            await self.db.commit()
            logger.info(f"Password changed for user: {user_id}")
            return True
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error changing password: {e}")
            raise DatabaseException("Failed to change password")
    
    async def delete_user(self, user_id: str) -> bool:
        """
        Delete a user.
        
        Args:
            user_id: User's UUID
            
        Returns:
            True if user deleted successfully
            
        Raises:
            NotFoundException: If user not found
        """
        logger.info(f"Deleting user: {user_id}")
        
        user = await self.get_by_id(user_id)
        
        try:
            await self.db.delete(user)
            await self.db.commit()
            logger.info(f"User deleted: {user_id}")
            return True
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error deleting user: {e}")
            raise DatabaseException("Failed to delete user")
    
    async def list_users(
        self,
        page: int = 1,
        page_size: int = 20,
        is_active: Optional[bool] = None
    ) -> tuple[list[User], int]:
        """
        List users with pagination.
        
        Args:
            page: Page number (1-indexed)
            page_size: Number of items per page
            is_active: Filter by active status
            
        Returns:
            Tuple of (users list, total count)
        """
        logger.debug(f"Listing users: page={page}, size={page_size}")
        
        # Build query
        query = select(User)
        count_query = select(func.count(User.id))
        
        if is_active is not None:
            query = query.where(User.is_active == is_active)
            count_query = count_query.where(User.is_active == is_active)
        
        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination
        offset = (page - 1) * page_size
        query = query.order_by(User.created_at.desc()).offset(offset).limit(page_size)
        
        result = await self.db.execute(query)
        users = result.scalars().all()
        
        return list(users), total
    
    async def update_last_login(self, user_id: str) -> None:
        """Update user's last login timestamp."""
        user = await self.get_by_id(user_id)
        user.last_login = datetime.now(timezone.utc)
        await self.db.commit()
        logger.debug(f"Updated last login for user: {user_id}")
    
    async def deactivate_user(self, user_id: str) -> User:
        """Deactivate a user account."""
        logger.info(f"Deactivating user: {user_id}")
        user = await self.get_by_id(user_id)
        user.is_active = False
        await self.db.commit()
        await self.db.refresh(user)
        return user
    
    async def activate_user(self, user_id: str) -> User:
        """Activate a user account."""
        logger.info(f"Activating user: {user_id}")
        user = await self.get_by_id(user_id)
        user.is_active = True
        await self.db.commit()
        await self.db.refresh(user)
        return user
