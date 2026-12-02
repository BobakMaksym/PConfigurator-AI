from typing import Annotated

import httpx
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
    CaseFilter,
    CpuCoolerFilter,
    CaseFanFilter,
    BaseComponentFilter,
    CpuFilter,
    GpuFilter,
    RamFilter,
    MotherboardFilter,
    PsuFilter,
    SsdFilter,
)
from app.repos.components import BaseComponentRepo, CaseFanRepo, CaseRepo, CpuCoolerRepo
from app.repos.configuration import ConfigurationRepo
from app.repos.es_components import ElasticsearchComponentRepo
from app.schemas.build import (
    CaseFanRead,
    CaseRead,
    CpuCoolerRead,
    CpuRead,
    GpuRead,
    RamRead,
    MotherboardRead,
    PsuRead,
    SsdRead,
)
from app.services.configuration import ConfigurationService
from app.services.search_indexes.elasticsearch.es_components import (
    CaseFacetsRequest,
    CpuCoolerFacetsRequest,
    CaseFanFacetsRequest,
    CaseSearchRequest,
    CpuCoolerSearchRequest,
    CaseFanSearchRequest,
    ComponentSearchCriteria,
    ComponentSearchRequest,
    CpuFacetsRequest,
    CpuSearchRequest,
    ElasticsearchComponentService,
    FacetBucket,
    GpuFacetsRequest,
    GpuSearchRequest,
    MotherboardFacetsRequest,
    MotherboardSearchRequest,
    PsuFacetsRequest,
    PsuSearchRequest,
    RamFacetsRequest,
    RamSearchRequest,
    SsdFacetsRequest,
    SsdSearchRequest,
)
from app.routers.dependencies.auth_dependencies import get_current_user_id as get_user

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


# make_find_endpoint("case", CaseFilter, CaseRepo, CaseRead)
# make_find_endpoint("cpu_cooler", CpuCoolerFilter, CpuCoolerRepo, CpuCoolerRead)
# make_find_endpoint("case_fan", CaseFanFilter, CaseFanRepo, CaseFanRead)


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
make_es_search_endpoint("case", CaseSearchRequest)
make_es_search_endpoint("cpu_cooler", CpuCoolerSearchRequest)
make_es_search_endpoint("case_fan", CaseFanSearchRequest)


def make_es_facets_endpoint(
    component_type: ComponentType,
    request_model: type[ComponentSearchCriteria],
) -> None:
    async def endpoint(
        criteria: request_model,
        session: Session,
        user_id: Annotated[int, Depends(get_user)],
        request: Request,
    ) -> dict[str, list[FacetBucket]]:
        service = ElasticsearchComponentService(
            ElasticsearchComponentRepo(request.app.state.elasticsearch_client),
            ConfigurationRepo(session),
        )
        try:
            return await service.facets(component_type, criteria, user_id)
        except NotFoundError as error:
            raise HTTPException(status_code=404, detail=error.msg) from error
        except httpx.TimeoutException as error:
            raise HTTPException(
                status_code=504, detail="Elasticsearch timed out"
            ) from error
        except httpx.RequestError as error:
            raise HTTPException(
                status_code=503, detail="Elasticsearch is unavailable"
            ) from error
        except httpx.HTTPStatusError as error:
            raise HTTPException(
                status_code=502,
                detail=f"Elasticsearch returned HTTP {error.response.status_code} for {component_type} facets",
            ) from error
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    endpoint.__name__ = f"get_{component_type}_facets"
    router.post(
        f"/{component_type}/facets",
        summary=f"Get {component_type.upper()} facets in Elasticsearch",
    )(endpoint)


make_es_facets_endpoint("cpu", CpuFacetsRequest)
make_es_facets_endpoint("gpu", GpuFacetsRequest)
make_es_facets_endpoint("ram", RamFacetsRequest)
make_es_facets_endpoint("motherboard", MotherboardFacetsRequest)
make_es_facets_endpoint("psu", PsuFacetsRequest)
make_es_facets_endpoint("ssd", SsdFacetsRequest)
make_es_facets_endpoint("case", CaseFacetsRequest)
make_es_facets_endpoint("cpu_cooler", CpuCoolerFacetsRequest)
make_es_facets_endpoint("case_fan", CaseFanFacetsRequest)
