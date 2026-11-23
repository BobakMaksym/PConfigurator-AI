from dataclasses import dataclass

from app.services.configuration import ConfigurationService
from app.services.search_indexes.elasticsearch.es_components import (
    ElasticsearchComponentService,
)


@dataclass
class AgentContext:
    user_id: int
    configuration_id: int
    configuration_service: ConfigurationService
    search_component_service: ElasticsearchComponentService
