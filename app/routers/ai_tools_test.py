from typing import Annotated

from agents import RunContextWrapper
from fastapi import APIRouter, Depends, Request
from rich import print

from app.ai_agents.prompt_tools import AgentContext, get_current_configuration
from app.ai_agents.tools.facets import _get_facets
from app.ai_agents.tools.search_components import _search_cpu, CpuSearchFilters
from app.services.configuration import (
    ConfigurationRepo,
    ConfigurationService,
)
from app.services.search_indexes.elasticsearch.es_components import (
    ElasticsearchComponentRepo,
    ElasticsearchComponentService,
)
from app.database import AsyncSession, get_session

router = APIRouter(
    prefix="/test_ai_tools",
    tags=["test_ai_tools"],
)


def get_agent_context(session: AsyncSession, request: Request) -> AgentContext:
    context = AgentContext(
        user_id=5,
        configuration_id=4,
        configuration_service=ConfigurationService(ConfigurationRepo(session)),
        search_component_service=ElasticsearchComponentService(
            ElasticsearchComponentRepo(request.app.state.elasticsearch_client),
            ConfigurationRepo(session),
        ),
    )
    return context


@router.get("/curr-config")
async def get_curr_config(
    session: Annotated[AsyncSession, Depends(get_session())],
    request: Request,
):
    config = await get_current_configuration(
        context=get_agent_context(session, request)
    )

    print(config)


@router.get("/get-facets")
async def get_facets(
    session: Annotated[AsyncSession, Depends(get_session())],
    request: Request,
):
    context = RunContextWrapper(get_agent_context(session, request))

    config = await _get_facets(context, "motherboard", False)

    print(config)


@router.get("/search-cpu")
async def get_cpus(
    session: Annotated[AsyncSession, Depends(get_session())],
    request: Request,
):
    context = RunContextWrapper(get_agent_context(session, request))

    config = await _search_cpu(
        context,
        False,
        CpuSearchFilters(),
    )

    print(config)
