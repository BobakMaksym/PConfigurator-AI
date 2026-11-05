from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.exception import NotFoundError
from app.repos.user import UserRepo
from app.repos.configuration import ConfigurationRepo
from app.schemas.build import BuildRead
from app.services.configuration import ConfigurationService

router = APIRouter(
    prefix="/configuration",
    tags=["configuration"],
)

Session = Annotated[AsyncSession, Depends(get_session())]


def get_user() -> int:
    return 1


@router.get("/", response_model=BuildRead)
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
        raise HTTPException(status_code=404, detail=e.msg)


@router.post("/", response_model=int)
async def create_configuration(
    user_id: Annotated[int, Depends(get_user)],
    session: Session,
):
    conf_repo = ConfigurationRepo(session)
    conf_service = ConfigurationService(conf_repo)

    try:
        config = await conf_service.create(user_id=user_id)
        return config
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.msg)
