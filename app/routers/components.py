from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from fastapi_filter import FilterDepends
from fastapi_filter.contrib.sqlalchemy import Filter
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.exception import NotFoundError
from app.filters.es_components import ComponentType
from app.pagination import LimitOffsetPaginator
from app.filters.components import (
    BaseComponentFilter,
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
from app.services.configuration import ConfigurationService
from app.services.es_components import (
    ComponentSearchRequest,
    CpuSearchRequest,
    ElasticsearchComponentService,
    GpuSearchRequest,
    MotherboardSearchRequest,
    PsuSearchRequest,
    RamSearchRequest,
    SsdSearchRequest,
)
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
        return await repo_class(session, paginator=paginator).get_paginated_results(
            filters
        )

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


def make_find_compatible_endpoint(
    component_type: ComponentType,
    filter_model: type[BaseComponentFilter],
    response_model: type[BaseModel],
) -> None:
    component_name = "mb" if component_type == "motherboard" else component_type

    async def endpoint(
        config_id: Annotated[int, Path(gt=0)],
        session: Session,
        user_id: Annotated[int, Depends(get_user)],
        filters: BaseComponentFilter = FilterDepends(filter_model),
        paginator: LimitOffsetPaginator = Depends(),
    ):
        service = ConfigurationService(ConfigurationRepo(session))
        try:
            return await service.search_compatible_components(
                config_id=config_id,
                user_id=user_id,
                component_type=component_type,
                filters=filters,
                paginator=paginator,
            )
        except NotFoundError as error:
            raise HTTPException(status_code=404, detail=error.msg) from error

    endpoint.__name__ = f"get_compatible_{component_name}_components"
    router.get(
        f"/{component_name}/compatible/{{config_id}}",
        response_model=list[response_model],
        summary=f"Get compatible {component_name.upper()} components",
    )(endpoint)


make_find_compatible_endpoint("cpu", CpuFilter, CpuRead)
make_find_compatible_endpoint("gpu", GpuFilter, GpuRead)
make_find_compatible_endpoint("ram", RamFilter, RamRead)
make_find_compatible_endpoint("motherboard", MotherboardFilter, MotherboardRead)
make_find_compatible_endpoint("psu", PsuFilter, PsuRead)
make_find_compatible_endpoint("ssd", SsdFilter, SsdRead)


def make_es_search_endpoint(
    component_type: ComponentType,
    request_model: type[ComponentSearchRequest],
) -> None:
    async def endpoint(
        search_request: request_model,
        session: Session,
        user_id: Annotated[int, Depends(get_user)],
        request: Request,
    ):
        service = ElasticsearchComponentService(
            ElasticsearchComponentRepo(request.app.state.elasticsearch_client),
            ConfigurationRepo(session),
        )
        try:
            return await service.search(component_type, search_request, user_id)
        except NotFoundError as error:
            raise HTTPException(status_code=404, detail=error.msg) from error
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    endpoint.__name__ = f"search_{component_type}_components"
    router.post(
        f"/{component_type}/search",
        response_model=list[dict],
        summary=f"Search {component_type.upper()} components in Elasticsearch",
    )(endpoint)


make_es_search_endpoint("cpu", CpuSearchRequest)
make_es_search_endpoint("gpu", GpuSearchRequest)
make_es_search_endpoint("ram", RamSearchRequest)
make_es_search_endpoint("motherboard", MotherboardSearchRequest)
make_es_search_endpoint("psu", PsuSearchRequest)
make_es_search_endpoint("ssd", SsdSearchRequest)
