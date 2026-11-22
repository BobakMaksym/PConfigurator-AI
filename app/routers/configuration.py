from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.exception import NotFoundError
from app.repos.configuration import ConfigurationRepo
from app.schemas.build import BuildRead, ConfigurationUpdate
from app.services.configuration import ConfigurationService
from app.routers.dependencies.auth_dependencies import get_current_user_id as get_user

router = APIRouter(
    prefix="/configuration",
    tags=["configuration"],
)

Session = Annotated[AsyncSession, Depends(get_session())]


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


@router.post("/", response_model=int)
async def create_configuration(
    user_id: Annotated[int, Depends(get_user)],
    session: Session,
):
    conf_repo = ConfigurationRepo(session)
    conf_service = ConfigurationService(conf_repo)

    try:
        config_id = await conf_service.create(user_id=user_id)
        return config_id
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.msg)


@router.delete("/")
async def delete_configuration(
    config_id: int,
    user_id: Annotated[int, Depends(get_user)],
    session: Session,
):
    conf_repo = ConfigurationRepo(session)
    conf_service = ConfigurationService(conf_repo)

    try:
        await conf_service.delete(id=config_id, user_id=user_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.msg)
