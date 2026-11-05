from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
import httpx
from fastapi_filter import FilterDepends
from fastapi_filter.contrib.sqlalchemy import Filter
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.config.settings import settings
from app.exception import NotFoundError
from app.filters.es_components import ComponentType
from app.pagination import LimitOffsetPaginator
from app.filters.components import (
    CpuFilter,
    GpuFilter,
    RamFilter,
    MotherboardFilter,
    PsuFilter,
    SsdFilter,
)
from app.repos.components import (
    BaseComponentRepo,
    CpuRepo,
    GpuRepo,
    RamRepo,
    MbRepo,
    PsuRepo,
    SsdRepo,
)
from app.repos.configuration import ConfigurationRepo
from app.repos.es_components import ElasticsearchComponentRepo
from app.schemas.build import (
    CpuRead,
    GpuRead,
    RamRead,
    MotherboardRead,
    PsuRead,
    SsdRead,
)
from app.services.es_components import ComponentSearchRequest, ElasticsearchComponentService
from app.routers.configuration import get_user

router = APIRouter(prefix="/components", tags=["components"])

Session = Annotated[AsyncSession, Depends(get_session())]


def make_find_endpoint(
    component_name: str,
    filter_model: type[Filter],
    repo_class: type[BaseComponentRepo],
    response_model: type[BaseModel],
) -> None:
    async def endpoint(
        session: Session,
        filters: Filter = FilterDepends(filter_model),
        paginator: LimitOffsetPaginator = Depends(),
    ):
        return await repo_class(session, paginator=paginator).get_paginated_results(filters)

    endpoint.__name__ = f"get_{component_name}_components"
    router.get(
        f"/{component_name}",
        response_model=list[response_model],
        summary=f"Get {component_name.upper()} components",
    )(endpoint)


make_find_endpoint("cpu", CpuFilter, CpuRepo, CpuRead)
make_find_endpoint("gpu", GpuFilter, GpuRepo, GpuRead)
make_find_endpoint("ram", RamFilter, RamRepo, RamRead)
make_find_endpoint("mb", MotherboardFilter, MbRepo, MotherboardRead)
make_find_endpoint("psu", PsuFilter, PsuRepo, PsuRead)
make_find_endpoint("ssd", SsdFilter, SsdRepo, SsdRead)


@router.post("/{component_type}/search", response_model=list[dict])
async def search_compatible_components(
    component_type: ComponentType,
    request: ComponentSearchRequest,
    session: Session,
    user_id: Annotated[int, Depends(get_user)],
):
    async with httpx.AsyncClient(base_url=settings.ELASTICSEARCH_URL, timeout=10.0) as client:
        service = ElasticsearchComponentService(
            ElasticsearchComponentRepo(client), ConfigurationRepo(session)
        )
        try:
            return await service.search(component_type, request, user_id)
        except NotFoundError as error:
            raise HTTPException(status_code=404, detail=error.msg) from error
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
