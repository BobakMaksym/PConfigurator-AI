from typing import Annotated, Any, Awaitable, Callable

from agents import FunctionTool, RunContextWrapper, function_tool
from pydantic import Field

from app.ai_agents.context import AgentContext
from app.filters.es_components import (
    BaseSearchFilters,
    ComponentType,
    CpuSearchFilters,
    GpuSearchFilters,
    MotherboardSearchFilters,
    PsuSearchFilters,
    RamSearchFilters,
    SsdSearchFilters,
)
from app.services.search_indexes.elasticsearch.es_components import (
    ComponentSearchRequest,
)


def make_search_function[FilterT: BaseSearchFilters](
    component_type: ComponentType,
    filter_model: type[FilterT],
):
    async def search(
        ctx: RunContextWrapper[AgentContext],
        compatible: bool,
        filters: FilterT | None = None,
        query: str | None = None,
        limit: Annotated[int, Field(ge=1, le=100)] = 10,
        offset: Annotated[int, Field(ge=0)] = 0,
    ) -> list[dict[str, Any]]:
        context = ctx.context

        request = ComponentSearchRequest[filter_model](
            configuration_id=(context.configuration_id if compatible else None),
            filters=filters if filters is not None else filter_model(),
            query=query,
            limit=limit,
            offset=offset,
        )

        return await context.search_component_service.search(
            component_type, request, context.user_id
        )

    search.__annotations__["filters"] = filter_model | None
    return search


_search_cpu = make_search_function("cpu", CpuSearchFilters)
_search_gpu = make_search_function("gpu", GpuSearchFilters)
_search_ram = make_search_function("ram", RamSearchFilters)
_search_motherboard = make_search_function("motherboard", MotherboardSearchFilters)
_search_psu = make_search_function("psu", PsuSearchFilters)
_search_ssd = make_search_function("ssd", SsdSearchFilters)


def make_search_tool(
    search_func: Callable[..., Awaitable[list[dict[str, Any]]]],
    component_type: ComponentType,
) -> FunctionTool:
    return function_tool(
        search_func,
        name_override=f"search_{component_type}",
        strict_mode=False,
        description_override=(
            f"Search {component_type.upper()} components by name, filters, "
            "or compatibility with the current configuration. "
            "Use compatible=false to search the full catalog."
        ),
    )


search_cpu = make_search_tool(_search_cpu, "cpu")
search_gpu = make_search_tool(_search_gpu, "gpu")
search_ram = make_search_tool(_search_ram, "ram")
search_motherboard = make_search_tool(_search_motherboard, "motherboard")
search_psu = make_search_tool(_search_psu, "psu")
search_ssd = make_search_tool(_search_ssd, "ssd")
