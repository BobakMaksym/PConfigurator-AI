"""Search compatible components with optional manual filters."""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

from app.exception import NotFoundError
from app.filters.es_components import (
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
from app.rules_engine.rule_set import RULES
from app.rules_engine.compilers.elasticsearch import compile_es_conditions


SearchFilters = TypeVar("SearchFilters", bound=BaseSearchFilters)


class ComponentSearchRequest(BaseModel, Generic[SearchFilters]):
    model_config = ConfigDict(extra="forbid", strict=True)

    configuration_id: int | None = Field(default=None, gt=0)
    query: str | None = None
    filters: SearchFilters
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class CpuSearchRequest(ComponentSearchRequest[CpuSearchFilters]):
    filters: CpuSearchFilters = Field(default_factory=CpuSearchFilters)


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
        conditions = compile_manual_filters(request.filters)
        if request.configuration_id is not None:
            build = await self.configuration_repo.get_by_id(
                id=request.configuration_id, user_id=user_id
            )
            if build is None:
                raise NotFoundError(
                    f"Configuration id={request.configuration_id} not found"
                )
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
        body = {
            "from": request.offset,
            "size": request.limit,
            "query": {"bool": bool_query},
        }
        return await self.component_repo.search(component_type, body)


__all__ = [
    "ComponentSearchRequest",
    "CpuSearchRequest",
    "GpuSearchRequest",
    "RamSearchRequest",
    "MotherboardSearchRequest",
    "PsuSearchRequest",
    "SsdSearchRequest",
    "ElasticsearchComponentService",
]
