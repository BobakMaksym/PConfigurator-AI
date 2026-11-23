import yaml
from agents import RunContextWrapper, function_tool

from app.ai_agents.context import AgentContext
from app.filters.es_components import (
    BaseSearchFilters,
    ComponentType,
)
from app.services.search_indexes.elasticsearch.es_components import (
    ComponentSearchCriteria,
)


async def _get_facets(
    ctx: RunContextWrapper[AgentContext],
    component: ComponentType,
    compatible: bool,
) -> str:
    """Get available filter values and matching counts for a component category.

    Use compatible=true for parts compatible with the current configuration,
    or compatible=false for the full catalog.
    """
    context = ctx.context
    criteria = ComponentSearchCriteria[BaseSearchFilters](
        configuration_id=context.configuration_id if compatible else None,
        filters=BaseSearchFilters(),
    )
    facets = await context.search_component_service.facets(
        component, criteria, context.user_id
    )
    if not facets:
        return "{}"

    return "\n\n".join(
        yaml.safe_dump(
            {field: [{bucket.value: bucket.count} for bucket in buckets]},
            sort_keys=False,
            allow_unicode=True,
            default_flow_style=False,
        ).rstrip("\n")
        for field, buckets in facets.items()
    )


get_facets = function_tool(_get_facets, name_override="get_facets")
