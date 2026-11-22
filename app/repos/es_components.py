"""Read component documents from their Elasticsearch indices."""

from typing import Any

import httpx

from app.filters.es_components import ComponentType


class ElasticsearchComponentRepo:
    def __init__(self, client: httpx.AsyncClient) -> None:
        self.client = client

    async def search(
        self, component_type: ComponentType, body: dict[str, Any]
    ) -> list[dict[str, Any]]:
        print(body)
        data = await self._search(component_type, body)
        return [hit["_source"] for hit in data["hits"]["hits"]]

    async def aggregate(
        self, component_type: ComponentType, body: dict[str, Any]
    ) -> dict[str, Any]:
        return (await self._search(component_type, body))["aggregations"]

    async def _search(
        self, component_type: ComponentType, body: dict[str, Any]
    ) -> dict[str, Any]:
        print(f"/{component_type}/_search", body)
        response = await self.client.post(f"/{component_type}/_search", json=body)
        response.raise_for_status()
        return response.json()


__all__ = ["ElasticsearchComponentRepo"]
