from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from sqlalchemy.exc import IntegrityError

from app.config.settings import settings
from app.exception import AccessDeniedError
from app.routers.dependencies.auth_dependencies import (
    Auth,
    CurrentUserId,
    RefreshCookie,
    Users,
    check_origin,
)
from app.schemas.user import (
    ChangePasswordRequest,
    ConfirmDeletionRequest,
    CurrentPasswordRequest,
    EmailCodeRequest,
    EmailRequest,
    LoginRequest,
    PasswordResetRequest,
    UserProfileUpdate,
    UserRead,
    UserRegister,
)
from app.services.token import TokenPair


class AuthRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def route(request: Request) -> Response:
            try:
                return await handler(request)
            except RequestValidationError as exc:
                detail = [
                    {"loc": error["loc"], "type": error["type"], "msg": error["msg"]}
                    for error in exc.errors()
                ]
                raise HTTPException(422, detail) from None
            except AccessDeniedError as exc:
                raise HTTPException(401, exc.msg) from None

        return route


router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    route_class=AuthRoute,
    dependencies=[Depends(check_origin)],
)
users_router = APIRouter(
    prefix="/users",
    tags=["users"],
    route_class=AuthRoute,
    dependencies=[Depends(check_origin)],
)


def set_token_cookies(response: Response, pair: TokenPair) -> None:
    refresh_seconds = max(
        0, int((pair.refresh_expires_at - datetime.now(UTC)).total_seconds())
    )
    response.set_cookie(
        settings.AUTH_ACCESS_COOKIE,
        pair.access,
        path="/",
        max_age=settings.AUTH_ACCESS_TTL_SECONDS,
        secure=True,
        httponly=True,
        samesite="lax",
    )
    response.set_cookie(
        settings.AUTH_REFRESH_COOKIE,
        pair.refresh,
        path="/auth",
        max_age=refresh_seconds,
        secure=True,
        httponly=True,
        samesite="lax",
    )
    response.headers["Cache-Control"] = "no-store"


def clear_token_cookies(response: Response) -> None:
    for key, path in (
        (settings.AUTH_ACCESS_COOKIE, "/"),
        (settings.AUTH_REFRESH_COOKIE, "/auth"),
    ):
        response.delete_cookie(
            key, path=path, secure=True, httponly=True, samesite="lax"
        )
    response.headers["Cache-Control"] = "no-store"


def require_valid_code(valid: bool) -> None:
    if not valid:
        raise HTTPException(400, "Invalid or expired code")


@router.post("/register", status_code=201)
async def register(data: UserRegister, users: Users) -> UserRead:
    try:
        return await users.register(data)
    except IntegrityError as exc:
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise HTTPException(409, "Email or username already exists") from None
        raise


@router.post("/registration/resend", status_code=202)
async def resend_registration(data: EmailRequest, users: Users) -> None:
    await users.resend_registration_code(data.email)


@router.post("/registration/confirm", status_code=204)
async def confirm_registration(data: EmailCodeRequest, users: Users) -> None:
    require_valid_code(
        await users.confirm_registration(data.email, data.code.get_secret_value())
    )


@router.post("/login", status_code=204)
async def login(
    data: LoginRequest, auth: Auth, request: Request, response: Response
) -> None:
    pair = await auth.login(
        data.email,
        data.password.get_secret_value(),
        request.headers.get("user-agent", ""),
    )
    if pair is None:
        raise HTTPException(
            401, "Invalid credentials", headers={"Cache-Control": "no-store"}
        )
    set_token_cookies(response, pair)


@router.post(
    "/refresh",
    status_code=204,
    responses={401: {"description": "Invalid refresh token"}},
)
async def refresh(auth: Auth, refresh_token: RefreshCookie = None) -> Response:
    pair = await auth.refresh(refresh_token) if refresh_token else None
    if pair is None:
        response = JSONResponse({"detail": "Invalid refresh token"}, status_code=401)
        clear_token_cookies(response)
        return response
    response = Response(status_code=204)
    set_token_cookies(response, pair)
    return response


@router.post("/logout", status_code=204)
async def logout(
    auth: Auth, response: Response, refresh_token: RefreshCookie = None
) -> None:
    if refresh_token:
        await auth.logout(refresh_token)
    clear_token_cookies(response)


@router.post("/password-reset/request", status_code=202)
async def request_password_reset(data: EmailRequest, users: Users) -> None:
    await users.request_password_reset(data.email)


@router.post("/password-reset/confirm", status_code=204)
async def confirm_password_reset(
    data: PasswordResetRequest, users: Users, response: Response
) -> None:
    require_valid_code(
        await users.confirm_password_reset(
            data.email,
            data.code.get_secret_value(),
            data.new_password.get_secret_value(),
        )
    )
    clear_token_cookies(response)


@users_router.get("/me")
async def get_profile(user_id: CurrentUserId, users: Users) -> UserRead:
    return await users.get(user_id)


@users_router.patch("/me")
async def update_profile(
    data: UserProfileUpdate, user_id: CurrentUserId, users: Users
) -> UserRead:
    return await users.update_profile(user_id, data)


@users_router.post("/me/password", status_code=204)
async def change_password(
    data: ChangePasswordRequest,
    user_id: CurrentUserId,
    users: Users,
    response: Response,
) -> None:
    await users.change_password(
        user_id,
        data.current_password.get_secret_value(),
        data.new_password.get_secret_value(),
    )
    clear_token_cookies(response)


@users_router.post("/me/deletion/request", status_code=202)
async def request_deletion(
    data: CurrentPasswordRequest, user_id: CurrentUserId, users: Users
) -> None:
    await users.request_deletion(user_id, data.current_password.get_secret_value())


@users_router.post("/me/deletion/confirm", status_code=204)
async def confirm_deletion(
    data: ConfirmDeletionRequest,
    user_id: CurrentUserId,
    users: Users,
    response: Response,
) -> None:
    require_valid_code(
        await users.confirm_deletion(
            user_id,
            data.current_password.get_secret_value(),
            data.code.get_secret_value(),
        )
    )
    clear_token_cookies(response)
