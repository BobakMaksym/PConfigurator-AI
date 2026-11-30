import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import { ApiError } from '../../shared/api'
import type { ComponentType } from '../configurator/configuration-api'
import { CatalogFacets, type FacetSelection } from './CatalogFacets'
import type { ComponentFacets, ComponentSearchResult, createComponentSearchCache } from './component-search-api'

const pageSize = 20
type Catalog = ReturnType<typeof createComponentSearchCache>
type Page = { offset: number; items: ComponentSearchResult[] }

export function ComponentSearch({ category, configId, currentId, open, disabled, id, catalog, onSelect }: {
  category: ComponentType
  configId?: number
  currentId?: number
  open: boolean
  disabled: boolean
  id: string
  catalog: Catalog
  onSelect: (id: number) => Promise<boolean>
}) {
  const picker = useRef<HTMLDivElement>(null)
  const [selectionError, setSelectionError] = useState(false)
  const [query, setQuery] = useState('')
  const [criteria, setCriteria] = useState({ query: '', offset: 0, compatible: true })
  const [filters, setFilters] = useState<FacetSelection>({})
  const [facets, setFacets] = useState<ComponentFacets>()
  const [facetsError, setFacetsError] = useState(false)
  const [facetsLoading, setFacetsLoading] = useState(false)
  const [facetsRetry, setFacetsRetry] = useState(0)
  const [page, setPage] = useState<Page>()
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const busy = disabled || loading

  const { query: searchQuery, compatible, offset } = criteria
  const requestCriteria = useMemo(() => ({
    query: searchQuery || undefined,
    configuration_id: compatible ? configId : undefined,
    filters: Object.fromEntries(Object.entries(filters).map(([field, value]) =>
      field === 'supported_ram_types' || field === 'supported_sockets' ? [`${field}__in`, [String(value)]]
        : field === 'fans_total_count' ? ['fans_total_count__gte', value] : [field, value],
    )),
  }), [searchQuery, compatible, configId, filters])

  useEffect(() => {
    if (!open) return
    let active = true
    setFacetsLoading(true)
    setFacetsError(false)
    void catalog.facets(category, requestCriteria).then((result) => {
      if (active) setFacets(result)
    }).catch(() => {
      if (active) {
        setFacets(undefined)
        setFacetsError(true)
      }
    }).finally(() => {
      if (active) setFacetsLoading(false)
    })
    return () => { active = false }
  }, [catalog, category, facetsRetry, open, requestCriteria])

  useEffect(() => {
    if (!open) return
    let active = true
    setLoading(true)
    setError('')
    void catalog.page(category, {
      ...requestCriteria,
      limit: pageSize + 1,
      offset,
    }).then((items) => {
      if (active) setPage({ offset, items })
    }).catch((cause: unknown) => {
      if (!active) return
      setPage(undefined)
      setError(cause instanceof ApiError && cause.status === 401
        ? 'Увійдіть в акаунт, щоб шукати комплектуючі.'
        : cause instanceof Error ? cause.message : 'Не вдалося виконати пошук.')
    }).finally(() => {
      if (active) setLoading(false)
    })
    return () => { active = false }
  }, [catalog, category, criteria, offset, open, requestCriteria])

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSelectionError(false)
    setCriteria((current) => ({ ...current, query: query.trim(), offset: 0 }))
  }

  const currentPage = (page?.offset ?? 0) / pageSize + 1
  const hasNext = (page?.items.length ?? 0) > pageSize
  const pageNumbers = [...new Set([
    1,
    Math.max(1, currentPage - 1),
    currentPage,
    ...(hasNext ? [currentPage + 1] : []),
  ])]

  function changePage(number: number) {
    setSelectionError(false)
    setCriteria((current) => ({ ...current, offset: (number - 1) * pageSize }))
    picker.current?.scrollIntoView({ block: 'start' })
  }

  return (
    <div ref={picker} className="component-picker" id={id} data-open={open} inert={!open}>
      <div className="component-picker-content">
        <section className="component-catalog" aria-label="Підбір комплектуючого" aria-busy={loading}>
          <form onSubmit={submit} className="catalog-search">
            <label>
              <span className="sr-only">Модель або виробник</span>
              <input type="search" placeholder="Модель або виробник" value={query}
                onChange={(event) => setQuery(event.target.value)} />
            </label>
            <button type="submit" className="selected-button" disabled={disabled}>Знайти</button>
          </form>
          <CatalogFacets facets={facets} selected={filters} disabled={disabled || facetsLoading}
            onChange={(selection) => {
              setFilters(selection)
              setSelectionError(false)
              setCriteria((current) => ({ ...current, offset: 0 }))
            }}>
            {configId !== undefined && (
              <label className="catalog-compatible">
                <input type="checkbox" checked={criteria.compatible} disabled={disabled} onChange={(event) => {
                  const compatible = event.target.checked
                  setSelectionError(false)
                  setCriteria({ query: query.trim(), offset: 0, compatible })
                }} />
                Сумісні
              </label>
            )}
          </CatalogFacets>

          {facetsLoading && !facets && <p className="catalog-notice" role="status">Завантаження фільтрів…</p>}
          {facetsError && (
            <div className="catalog-notice">
              <p role="alert" className="status-error">Не вдалося завантажити фільтри.</p>
              <button type="button" className="secondary-button" onClick={() => setFacetsRetry((attempt) => attempt + 1)}>
                Повторити
              </button>
            </div>
          )}
          {loading && <p className="catalog-notice" role="status">Завантаження комплектуючих…</p>}
          {error && (
            <div className="catalog-notice">
              <p role="alert" className="status-error">{error}</p>
              <button type="button" className="secondary-button"
                onClick={() => setCriteria((current) => ({ ...current }))}>Спробувати знову</button>
            </div>
          )}
          {selectionError && <p role="alert" className="catalog-notice status-error">Не вдалося оновити збірку. Спробуйте ще раз.</p>}
          {page && !loading && (
            <>
              <div className="catalog-heading">Комплектуючі</div>
              {page.items.length === 0 ? <p className="catalog-notice">Комплектуючих не знайдено.</p> : (
                <ul className="divide-y divide-line">
                  {page.items.slice(0, pageSize).map((item) => (
                    <li key={item.id} className="catalog-row" data-current={item.id === currentId}>
                      <span className="wrap-anywhere">{item.manufacturer} {item.model}</span>
                      {item.id === currentId ? <span className="catalog-current">Поточний</span> : (
                        <button type="button" disabled={busy} className="secondary-button"
                          onClick={async () => {
                            setSelectionError(false)
                            setSelectionError(!await onSelect(item.id))
                          }}>
                          Вибрати
                        </button>
                      )}
                    </li>
                  ))}
                </ul>
              )}
              {(currentPage > 1 || hasNext) && (
                <nav aria-label="Сторінки комплектуючих" className="catalog-pagination">
                  <button type="button" aria-label="Попередня сторінка" className="catalog-page"
                    disabled={busy || currentPage === 1} onClick={() => changePage(currentPage - 1)}>
                    <span aria-hidden="true">‹</span>
                  </button>
                  {pageNumbers.map((number, index) => (
                    <span key={number} className="catalog-page-group">
                      {index > 0 && number - pageNumbers[index - 1] > 1 && <span aria-hidden="true">…</span>}
                      <button type="button" className="catalog-page" aria-label={`Сторінка ${number}`}
                        aria-current={number === currentPage ? 'page' : undefined}
                        disabled={disabled} onClick={() => { if (number !== currentPage) changePage(number) }}>
                        {number}
                      </button>
                    </span>
                  ))}
                  <button type="button" aria-label="Наступна сторінка" className="catalog-page"
                    disabled={busy || !hasNext} onClick={() => changePage(currentPage + 1)}>
                    <span aria-hidden="true">›</span>
                  </button>
                </nav>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  )
}
