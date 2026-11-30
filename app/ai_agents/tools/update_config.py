from agents import RunContextWrapper, function_tool

from app.ai_agents.context import AgentContext
from app.services.configuration import ConfigUpdDict


async def _update_configuration(
    ctx: RunContextWrapper[AgentContext],
    components: ConfigUpdDict,
) -> str:
    """Update components in a user's PC configuration.

    Only include components that need to change.
    Use a positive component ID to assign a component.
    Use -1 to remove a component.
    """

    result = await ctx.context.configuration_service.update(
        id=ctx.context.configuration_id,
        user_id=ctx.context.user_id,
        conf_upd_dict=components,
    )

    return result.model_dump_json(exclude={"id", "name"})


update_configuration = function_tool(
    _update_configuration,
    name_override="update_configuration",
    strict_mode=False,
)
