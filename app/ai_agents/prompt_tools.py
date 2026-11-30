import yaml

from app.ai_agents.context import AgentContext


async def get_current_configuration(context: AgentContext) -> str:
    """Return the current user's PC configuration as YAML for a prompt."""
    configuration = await context.configuration_service.get(
        id=context.configuration_id,
        user_id=context.user_id,
    )
    return yaml.safe_dump(
        configuration.model_dump(mode="json", exclude={"id", "name"}),
        sort_keys=False,
        allow_unicode=True,
    )
