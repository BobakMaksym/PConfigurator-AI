"""Search compatible components with optional manual filters."""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field
from rich import print

from app.exception import NotFoundError
from app.filters.es_components import (
    CaseSearchFilters,
    CpuCoolerSearchFilters,
    CaseFanSearchFilters,
    BaseSearchFilters,
    ComponentType,
    CpuSearchFilters,
    GpuSearchFilters,
    MotherboardSearchFilters,
    PsuSearchFilters,
    RamSearchFilters,
    SsdSearchFilters,
    compile_manual_filters,
)
from app.repos.configuration import ConfigurationRepo
from app.repos.es_components import ElasticsearchComponentRepo
from app.rules_engine.rule import TARGETS
from app.rules_engine.rule_set import RULES
from app.rules_engine.compilers.elasticsearch import compile_es_conditions
from app.services.search_indexes.facets import FACET_FIELDS


SearchFilters = TypeVar("SearchFilters", bound=BaseSearchFilters)


class ComponentSearchCriteria(BaseModel, Generic[SearchFilters]):
    model_config = ConfigDict(extra="forbid", strict=True)

    configuration_id: int | None = Field(default=None, gt=0)
    query: str | None = None
    filters: SearchFilters


class ComponentSearchRequest(ComponentSearchCriteria[SearchFilters]):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class CpuSearchRequest(ComponentSearchRequest[CpuSearchFilters]):
    filters: CpuSearchFilters = Field(default_factory=CpuSearchFilters)


class CpuFacetsRequest(ComponentSearchCriteria[CpuSearchFilters]):
    filters: CpuSearchFilters = Field(default_factory=CpuSearchFilters)


class GpuFacetsRequest(ComponentSearchCriteria[GpuSearchFilters]):
    filters: GpuSearchFilters = Field(default_factory=GpuSearchFilters)


class RamFacetsRequest(ComponentSearchCriteria[RamSearchFilters]):
    filters: RamSearchFilters = Field(default_factory=RamSearchFilters)


class MotherboardFacetsRequest(ComponentSearchCriteria[MotherboardSearchFilters]):
    filters: MotherboardSearchFilters = Field(default_factory=MotherboardSearchFilters)


class PsuFacetsRequest(ComponentSearchCriteria[PsuSearchFilters]):
    filters: PsuSearchFilters = Field(default_factory=PsuSearchFilters)


class SsdFacetsRequest(ComponentSearchCriteria[SsdSearchFilters]):
    filters: SsdSearchFilters = Field(default_factory=SsdSearchFilters)


class FacetBucket(BaseModel):
    value: str | int | float | bool
    count: int


class GpuSearchRequest(ComponentSearchRequest[GpuSearchFilters]):
    filters: GpuSearchFilters = Field(default_factory=GpuSearchFilters)


class RamSearchRequest(ComponentSearchRequest[RamSearchFilters]):
    filters: RamSearchFilters = Field(default_factory=RamSearchFilters)


class MotherboardSearchRequest(ComponentSearchRequest[MotherboardSearchFilters]):
    filters: MotherboardSearchFilters = Field(default_factory=MotherboardSearchFilters)


class PsuSearchRequest(ComponentSearchRequest[PsuSearchFilters]):
    filters: PsuSearchFilters = Field(default_factory=PsuSearchFilters)


class SsdSearchRequest(ComponentSearchRequest[SsdSearchFilters]):
    filters: SsdSearchFilters = Field(default_factory=SsdSearchFilters)


class CaseSearchRequest(ComponentSearchRequest[CaseSearchFilters]):
    filters: CaseSearchFilters = Field(default_factory=CaseSearchFilters)


class CaseFacetsRequest(ComponentSearchCriteria[CaseSearchFilters]):
    filters: CaseSearchFilters = Field(default_factory=CaseSearchFilters)


class CpuCoolerSearchRequest(ComponentSearchRequest[CpuCoolerSearchFilters]):
    filters: CpuCoolerSearchFilters = Field(default_factory=CpuCoolerSearchFilters)


class CpuCoolerFacetsRequest(ComponentSearchCriteria[CpuCoolerSearchFilters]):
    filters: CpuCoolerSearchFilters = Field(default_factory=CpuCoolerSearchFilters)


class CaseFanSearchRequest(ComponentSearchRequest[CaseFanSearchFilters]):
    filters: CaseFanSearchFilters = Field(default_factory=CaseFanSearchFilters)


class CaseFanFacetsRequest(ComponentSearchCriteria[CaseFanSearchFilters]):
    filters: CaseFanSearchFilters = Field(default_factory=CaseFanSearchFilters)


class ElasticsearchComponentService:
    def __init__(
        self,
        component_repo: ElasticsearchComponentRepo,
        configuration_repo: ConfigurationRepo,
    ) -> None:
        self.component_repo = component_repo
        self.configuration_repo = configuration_repo

    async def search(
        self,
        component_type: ComponentType,
        request: ComponentSearchRequest[SearchFilters],
        user_id: int,
    ) -> list[dict[str, Any]]:
        body = {
            "from": request.offset,
            "size": request.limit,
            "query": await self._build_query(component_type, request, user_id),
        }
        return await self.component_repo.search(component_type, body)

    async def facets(
        self,
        component_type: ComponentType,
        request: ComponentSearchCriteria[SearchFilters],
        user_id: int,
    ) -> dict[str, list[FacetBucket]]:
        fields = FACET_FIELDS[component_type]
        aggregations = await self.component_repo.aggregate(
            component_type,
            {
                "size": 0,
                "query": await self._build_query(component_type, request, user_id),
                "aggs": {
                    name: {"terms": {"field": field.index_field or name, "size": 50}}
                    for name, field in fields.items()
                },
            },
        )
        return {
            name: [
                FacetBucket(
                    value=field.value_type(bucket["key"]),
                    count=bucket["doc_count"],
                )
                for bucket in aggregations[name]["buckets"]
            ]
            for name, field in fields.items()
        }

    async def _build_query(
        self,
        component_type: ComponentType,
        request: ComponentSearchCriteria[SearchFilters],
        user_id: int,
    ) -> dict[str, Any]:
        conditions = compile_manual_filters(request.filters)
        if request.configuration_id is not None:
            build = await self.configuration_repo.get_by_id(
                id=request.configuration_id, user_id=user_id
            )
            if build is None:
                raise NotFoundError(
                    f"Configuration id={request.configuration_id} not found"
                )
            if component_type in TARGETS:
                conditions.extend(
                    compile_es_conditions(RULES, target=component_type, configuration=build)
                )

        bool_query: dict[str, Any] = {"filter": conditions or [{"match_all": {}}]}
        if request.query and request.query.strip():
            bool_query["must"] = [
                {
                    "multi_match": {
                        "query": request.query.strip(),
                        "fields": ["model^2", "manufacturer"],
                        "fuzziness": "AUTO",
                    }
                }
            ]
        return {"bool": bool_query}


__all__ = [
    "ComponentSearchCriteria",
    "ComponentSearchRequest",
    "CpuSearchRequest",
    "CpuFacetsRequest",
    "GpuFacetsRequest",
    "RamFacetsRequest",
    "MotherboardFacetsRequest",
    "PsuFacetsRequest",
    "SsdFacetsRequest",
    "CaseSearchRequest",
    "CaseFacetsRequest",
    "CpuCoolerSearchRequest",
    "CpuCoolerFacetsRequest",
    "CaseFanSearchRequest",
    "CaseFanFacetsRequest",
    "FacetBucket",
    "GpuSearchRequest",
    "RamSearchRequest",
    "MotherboardSearchRequest",
    "PsuSearchRequest",
    "SsdSearchRequest",
    "ElasticsearchComponentService",
]
