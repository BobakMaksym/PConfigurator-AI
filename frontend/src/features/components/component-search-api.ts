import { request, withSession } from '../../shared/api'
import type { ComponentType } from '../configurator/configuration-api'

export type ComponentSearchResult = {
  id: number
  manufacturer: string
  model: string
}

export type FacetValue = string | number | boolean
export type ComponentFacets = Record<string, { value: FacetValue; count: number }[]>

type ComponentCriteria = {
  query?: string
  configuration_id?: number
  filters?: Record<string, FacetValue | string[]>
}

type ComponentSearchCriteria = ComponentCriteria & { limit: number; offset: number }

function cacheRequests<Criteria extends ComponentCriteria, Result>(
  load: (type: ComponentType, criteria: Criteria) => Promise<Result>,
) {
  const entries = new Map<string, { request: Promise<Result>; expires: number }>()

  return (type: ComponentType, criteria: Criteria) => {
    const now = Date.now()
    for (const [key, entry] of entries) {
      if (entry.expires <= now) entries.delete(key)
    }

    const filters = Object.entries(criteria.filters ?? {}).sort(([a], [b]) => a.localeCompare(b))
    const key = JSON.stringify([type, { ...criteria, filters }])
    const cached = entries.get(key)
    if (cached) return cached.request

    const entry = {
      expires: Infinity,
      request: load(type, criteria).then((result) => {
        entry.expires = Date.now() + 60_000
        return result
      }).catch((error: unknown) => {
        entries.delete(key)
        throw error
      }),
    }
    entries.set(key, entry)
    return entry.request
  }
}

export function createComponentSearchCache() {
  return {
    page: cacheRequests((type, criteria: ComponentSearchCriteria) =>
      withSession(() => request<ComponentSearchResult[]>(`/components/${type}/search`, 'POST', criteria))),
    facets: cacheRequests((type, criteria: ComponentCriteria) =>
      withSession(() => request<ComponentFacets>(`/components/${type}/facets`, 'POST', criteria))),
  }
}
