"""Search compatible components with optional manual filters."""

from typing import Any

from pydantic import BaseModel, Field

from app.exception import NotFoundError
from app.filters.es_components import (
    ComponentType,
    FilterCondition,
    compile_manual_filters,
)
from app.repos.configuration import ConfigurationRepo
from app.repos.es_components import ElasticsearchComponentRepo
from app.rules_engine.model_adapter import configuration_from_models
from app.rules_engine.rule_set import RULES
from app.rules_engine.es_compiler import compile_es_conditions


class ComponentSearchRequest(BaseModel):
    configuration_id: int | None = Field(default=None, gt=0)
    query: str | None = None
    filters: list[FilterCondition] = Field(default_factory=list)
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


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
        request: ComponentSearchRequest,
        user_id: int,
    ) -> list[dict[str, Any]]:
        conditions = compile_manual_filters(component_type, request.filters)
        if request.configuration_id is not None:
            build = await self.configuration_repo.get_by_id(
                id=request.configuration_id, user_id=user_id
            )
            if build is None:
                raise NotFoundError(
                    f"Configuration id={request.configuration_id} not found"
                )
            configuration = configuration_from_models(
                cpu=build.cpu,
                gpu=build.gpu,
                ram=build.ram,
                motherboard=build.motherboard,
                psu=build.psu,
                ssd=build.ssd,
                configuration_id=build.id,
            )
            conditions.extend(
                compile_es_conditions(
                    RULES, target=component_type, configuration=configuration
                )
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


__all__ = ["ComponentSearchRequest", "ElasticsearchComponentService"]
