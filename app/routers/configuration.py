from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.exception import NotFoundError
from app.pagination import LimitOffsetPaginator
from app.repos.configuration import ConfigurationRepo
from app.routers.dependencies.auth_dependencies import check_origin
from app.routers.dependencies.auth_dependencies import get_current_user_id as get_user
from app.schemas.build import (
    BuildRead,
    ConfigurationNameRead,
    ConfigurationRename,
    ConfigurationUpdate,
)
from app.services.configuration import ConfigurationService
from app.usecases.configuration import create_configuration_with_chat

router = APIRouter(
    prefix="/configuration",
    tags=["configuration"],
)

Session = Annotated[AsyncSession, Depends(get_session())]


@router.get(
    "/",
    response_model=list[BuildRead],
    description="List the current user's saved configurations, newest first.",
)
async def list_configurations(
    user_id: Annotated[int, Depends(get_user)],
    session: Session,
    paginator: Annotated[LimitOffsetPaginator, Depends()],
):
    service = ConfigurationService(ConfigurationRepo(session, paginator=paginator))
    return await service.list_owned(user_id)


@router.get("/{config_id}", response_model=BuildRead)
async def get_configuration(
    config_id: int,
    user_id: Annotated[int, Depends(get_user)],
    session: Session,
):
    conf_repo = ConfigurationRepo(session)
    conf_service = ConfigurationService(conf_repo)

    try:
        config = await conf_service.get(id=config_id, user_id=user_id)
        return config
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.msg)


@router.patch(
    "/{config_id}",
    response_model=BuildRead,
    summary="Update configuration components",
    description="Send only fields to change. Use an ID >= 1 to set a component, or -1 to remove it.",
)
async def update_configuration(
    config_id: int,
    update: ConfigurationUpdate,
    user_id: Annotated[int, Depends(get_user)],
    session: Session,
):
    conf_service = ConfigurationService(ConfigurationRepo(session))
    # PATCH changes only fields present in the JSON body.
    changes = update.model_dump(exclude_unset=True)

    try:
        return await conf_service.update(
            id=config_id, user_id=user_id, conf_upd_dict=changes
        )
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.msg)
    except IntegrityError as error:
        if getattr(error.orig, "sqlstate", None) != "23503":
            raise
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Selected component does not exist",
        ) from error


@router.patch(
    "/{config_id}/name",
    response_model=ConfigurationNameRead,
    dependencies=[Depends(check_origin)],
    summary="Rename a configuration",
)
async def rename_configuration(
    config_id: int,
    rename: ConfigurationRename,
    user_id: Annotated[int, Depends(get_user)],
    session: Annotated[AsyncSession, Depends(get_session(), scope="function")],
) -> ConfigurationNameRead:
    service = ConfigurationService(ConfigurationRepo(session))
    try:
        name = await service.rename(id=config_id, user_id=user_id, name=rename.name)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.msg) from exc
    return ConfigurationNameRead(name=name)


@router.post("/", response_model=int)
async def create_configuration(
    user_id: Annotated[int, Depends(get_user)],
    session: Session,
):
    try:
        return await create_configuration_with_chat(session, user_id=user_id)
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.msg)


@router.delete("/")
async def delete_configuration(
    config_id: int,
    user_id: Annotated[int, Depends(get_user)],
    session: Session,
):
    conf_service = ConfigurationService(ConfigurationRepo(session))
    try:
        await conf_service.delete(id=config_id, user_id=user_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.msg)
