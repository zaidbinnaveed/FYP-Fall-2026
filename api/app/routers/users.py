"""/api/v1/users/me (SDS Appendix B; SD12). PATCH and DELETE arrive with Phase D1."""

from __future__ import annotations

from fastapi import APIRouter

from app.core.errors import AppError
from app.routers.deps import AuthServiceDep, CurrentUser
from app.schemas.auth import MeOut, UserOut

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.get("/me", summary="SD12: the signed-in user and profile")
async def me(user: CurrentUser, service: AuthServiceDep) -> MeOut:
    return MeOut(
        user=UserOut(
            user_id=user.user_id,
            full_name=user.full_name,
            email=user.email,
            role=user.role,
            phone=user.phone,
            account_status=user.account_status,
            created_at=user.created_at,
        ),
        profile=await service.get_profile(user),
    )


@router.get("/admin-access")
async def admin_access(user: CurrentUser) -> dict[str, bool]:
    if user.role != "admin":
        raise AppError(403, "FORBIDDEN", "Administrator access is required.")
    return {"authorized": True}
