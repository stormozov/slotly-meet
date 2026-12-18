from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.v1.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/me", tags=["me"])


@router.get("")
async def get_me(current_user: Annotated[User, Depends(get_current_user)]):
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "first_name": current_user.first_name,
        "last_name": current_user.last_name,
    }
