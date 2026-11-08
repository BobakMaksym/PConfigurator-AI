"""Read component documents from their Elasticsearch indices."""

from typing import Any

import httpx
from rich import print

from app.filters.es_components import ComponentType


class ElasticsearchComponentRepo:
    def __init__(self, client: httpx.AsyncClient) -> None:
        self.client = client

    async def search(
        self, component_type: ComponentType, body: dict[str, Any]
    ) -> list[dict[str, Any]]:
        print(body)
        response = await self.client.post(f"/{component_type}/_search", json=body)
        response.raise_for_status()
        return [hit["_source"] for hit in response.json()["hits"]["hits"]]


__all__ = ["ElasticsearchComponentRepo"]
