"""/api/v1/auth/* (SDS Appendix B; SD1, SD2). Tokens travel only in httpOnly cookies.

* ``access_token``: JWT, 15 minutes, ``Path=/``.
* ``refresh_token``: opaque, 7 days, ``Path=/api/v1/auth`` (sent only to refresh and logout).

Both are ``HttpOnly; SameSite=Lax``; ``Secure`` follows ``COOKIE_SECURE``.
"""

from __future__ import annotations

from secrets import compare_digest

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import RedirectResponse

from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import ACCESS_TOKEN_TTL, REFRESH_TOKEN_TTL
from app.routers.deps import ACCESS_COOKIE, REFRESH_COOKIE, AuthServiceDep
from app.schemas.auth import (
    AccountStatusOut,
    AuthConfigOut,
    EmailIn,
    EmptyOut,
    GoogleSignInIn,
    LoginIn,
    PasswordResetConfirmIn,
    RegisterIn,
    RegisterOut,
    SessionOut,
    TokenIn,
)
from app.services.auth import Session

AUTH_PREFIX = "/api/v1/auth"
REFRESH_COOKIE_PATH = AUTH_PREFIX

router = APIRouter(prefix=AUTH_PREFIX, tags=["auth"])


def _set_session_cookies(response: Response, settings: Settings, session: Session) -> None:
    response.set_cookie(
        ACCESS_COOKIE,
        session.tokens.access_token,
        max_age=int(ACCESS_TOKEN_TTL.total_seconds()),
        path="/",
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )
    response.set_cookie(
        REFRESH_COOKIE,
        session.tokens.refresh_token,
        max_age=int(REFRESH_TOKEN_TTL.total_seconds()),
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )


def clear_session_cookies(response: Response, settings: Settings) -> None:
    for name, path in ((ACCESS_COOKIE, "/"), (REFRESH_COOKIE, REFRESH_COOKIE_PATH)):
        response.delete_cookie(
            name, path=path, httponly=True, secure=settings.cookie_secure, samesite="lax"
        )


def _session_out(session: Session) -> SessionOut:
    return SessionOut(
        user_id=session.user.user_id, role=session.user.role, full_name=session.user.full_name
    )


@router.get("/config", summary="Public auth configuration for the SPA (gap: not in the SDS)")
async def auth_config(request: Request) -> AuthConfigOut:
    settings: Settings = request.app.state.settings
    return AuthConfigOut(
        google_client_id=settings.google_client_id or None,
        demo_mode=settings.is_demo,
        email_delivery=settings.email_configured,
    )


def require_email_delivery(request: Request) -> None:
    settings: Settings = request.app.state.settings
    if settings.app_env == "production" and not settings.email_configured:
        raise AppError(503, "EMAIL_UNAVAILABLE", "Email delivery is temporarily unavailable.")


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    summary="UC-USR-01 register",
    dependencies=[Depends(require_email_delivery)],
)
async def register(body: RegisterIn, service: AuthServiceDep) -> RegisterOut:
    user = await service.register(body)
    return RegisterOut(user_id=user.user_id, account_status=user.account_status)


@router.post("/verify-email", summary="UC-USR-01 step 5: verify the email address")
async def verify_email(body: TokenIn, service: AuthServiceDep) -> AccountStatusOut:
    return AccountStatusOut(account_status=await service.verify_email(body.token))


@router.post(
    "/verify-email/resend",
    status_code=status.HTTP_202_ACCEPTED,
    summary="UC-USR-01 5a: resend the verification email (gap: not in the SDS)",
    dependencies=[Depends(require_email_delivery)],
)
async def resend_verification(body: EmailIn, service: AuthServiceDep) -> EmptyOut:
    await service.resend_verification(body.email)
    return EmptyOut()


@router.post("/login", summary="UC-USR-02 log in")
async def login(
    body: LoginIn, request: Request, response: Response, service: AuthServiceDep
) -> SessionOut:
    session = await service.login(body.email, body.password)
    _set_session_cookies(response, request.app.state.settings, session)
    return _session_out(session)


@router.post("/refresh", summary="UC-USR-02 step 5: rotate the refresh token")
async def refresh(request: Request, response: Response, service: AuthServiceDep) -> SessionOut:
    session = await service.rotate_refresh_token(request.cookies.get(REFRESH_COOKIE))
    _set_session_cookies(response, request.app.state.settings, session)
    return _session_out(session)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="UC-USR-02 step 6: log out")
async def logout(request: Request, service: AuthServiceDep) -> Response:
    await service.logout(request.cookies.get(REFRESH_COOKIE))
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_session_cookies(response, request.app.state.settings)
    return response


@router.post(
    "/password-reset/request",
    status_code=status.HTTP_202_ACCEPTED,
    summary="UC-USR-03 request a reset link (generic reply)",
    dependencies=[Depends(require_email_delivery)],
)
async def password_reset_request(body: EmailIn, service: AuthServiceDep) -> EmptyOut:
    await service.request_password_reset(body.email)
    return EmptyOut()


@router.post(
    "/password-reset/confirm",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="UC-USR-03 set a new password",
)
async def password_reset_confirm(body: PasswordResetConfirmIn, service: AuthServiceDep) -> Response:
    await service.confirm_password_reset(body.token, body.new_password)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/google", summary="Google sign-in with a GIS ID token (gap: not in the SDS)")
async def google_sign_in(
    body: GoogleSignInIn, request: Request, response: Response, service: AuthServiceDep
) -> SessionOut:
    session = await service.google_sign_in(body.id_token)
    _set_session_cookies(response, request.app.state.settings, session)
    return _session_out(session)


@router.post("/google/callback", summary="Google Identity Services redirect callback")
async def google_callback(request: Request, service: AuthServiceDep) -> RedirectResponse:
    settings: Settings = request.app.state.settings
    base = settings.public_app_url.rstrip("/")
    failure = RedirectResponse(f"{base}/login?google=failed", status_code=303)
    async with request.form(max_fields=8, max_files=0, max_part_size=12_000) as form:
        csrf = form.get("g_csrf_token")
        cookie = request.cookies.get("g_csrf_token", "")
        credential = form.get("credential")
        if (
            not isinstance(csrf, str)
            or not csrf
            or not compare_digest(csrf.encode(), cookie.encode())
        ):
            return failure
        if not isinstance(credential, str) or not 0 < len(credential) <= 8192:
            return failure
        try:
            session = await service.google_sign_in(credential)
        except AppError:
            return failure
    response = RedirectResponse(f"{base}/screening", status_code=303)
    response.headers["Cache-Control"] = "no-store"
    _set_session_cookies(response, settings, session)
    return response
