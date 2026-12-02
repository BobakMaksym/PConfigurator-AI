import type { ReactNode } from 'react'
import type { ComponentFacets, FacetValue } from './component-search-api'

import { facetLabels, facetOperator, type FacetSelection } from './facet-fields'

function formatValue(value: FacetValue) {
  return typeof value === 'boolean' ? (value ? 'Так' : 'Ні') : String(value)
}

export function CatalogFacets({ facets, selected, disabled, onChange, children }: {
  children: ReactNode
  facets?: ComponentFacets
  selected: FacetSelection
  disabled: boolean
  onChange: (selection: FacetSelection) => void
}) {
  const fields = [...new Set([...Object.keys(facets ?? {}), ...Object.keys(selected)])]
    .filter((field) => facetLabels[field] && (facets?.[field]?.length || field in selected))
  const count = Object.keys(selected).length

  return (
    <div className="catalog-facets">
      {children}
      {fields.map((field) => {
        const buckets = facets?.[field] ?? []
        const value = selected[field]
        const current = value === undefined ? '' : JSON.stringify(value)
        return (
          <label key={field}>
            <span>{facetLabels[field]}</span>
            <select value={current} disabled={disabled} onChange={(event) => {
              const next = { ...selected }
              const bucket = buckets.find(({ value }) => JSON.stringify(value) === event.target.value)
              if (bucket) next[field] = bucket.value
              else delete next[field]
              onChange(next)
            }}>
              <option value="">Усі</option>
              {value !== undefined && !buckets.some((bucket) => bucket.value === value) && (
                <option value={current}>{formatValue(value)}</option>
              )}
              {buckets.map(({ value, count }) => (
                <option key={JSON.stringify(value)} value={JSON.stringify(value)}>
                  {formatValue(value)}{facetOperator(field) !== 'gte' && ` (${count})`}
                </option>
              ))}
            </select>
          </label>
        )
      })}
      {count > 0 && <button className="secondary-button" type="button" disabled={disabled} onClick={() => onChange({})}>
        Скинути фільтри
      </button>}
    </div>
  )
}
