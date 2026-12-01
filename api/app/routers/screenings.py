from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, File, Form, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.routers.deps import CurrentUser
from app.services.screening import ScreeningRecord, ScreeningService

router = APIRouter(prefix="/api/v1/screenings", tags=["screenings"])


class ScreeningCreatedOut(BaseModel):
    screening_id: str
    status: str


class ScreeningOut(BaseModel):
    screening_id: str
    status: str
    mode: str
    created_at: str
    completed_at: str | None
    error: dict[str, Any] | None


class ScreeningDetailOut(BaseModel):
    screening: ScreeningOut
    predictions: list[dict[str, Any]]


def _service(request: Request) -> ScreeningService:
    service: ScreeningService = request.app.state.screening_service
    return service


def _detail(record: ScreeningRecord) -> ScreeningDetailOut:
    return ScreeningDetailOut(
        screening=ScreeningOut(
            screening_id=record.screening_id,
            status=record.status,
            mode=record.mode,
            created_at=record.created_at,
            completed_at=record.completed_at,
            error=record.error,
        ),
        predictions=record.predictions,
    )


@router.get("/models")
async def list_models(request: Request, user: CurrentUser) -> list[dict[str, Any]]:
    return await _service(request).list_models()


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ScreeningCreatedOut)
async def create_screening(
    request: Request,
    user: CurrentUser,
    image: Annotated[UploadFile, File()],
    mode: Annotated[Literal["primary", "compare"], Form()] = "primary",
    model_version_id: Annotated[str | None, Form()] = None,
) -> ScreeningCreatedOut:
    service = _service(request)
    data = await image.read(service.max_bytes + 1)
    record = await service.submit(
        str(user.user_id), data, image.content_type, mode, model_version_id
    )
    return ScreeningCreatedOut(screening_id=record.screening_id, status=record.status)


@router.get("/explanations/{name}")
async def explanation(
    request: Request,
    name: str,
    expires: Annotated[int, Query()],
    signature: Annotated[str, Query(min_length=64, max_length=64)],
) -> FileResponse:
    path = _service(request).explanation_file(name, expires, signature)
    return FileResponse(
        path, media_type="image/png", headers={"Cache-Control": "private, max-age=60"}
    )


@router.get("/{screening_id}", response_model=ScreeningDetailOut)
async def get_screening(
    request: Request, user: CurrentUser, screening_id: str
) -> ScreeningDetailOut:
    return _detail(_service(request).get(screening_id, str(user.user_id)))
