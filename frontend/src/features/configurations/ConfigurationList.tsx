import { TrashIcon } from '../../shared/TrashIcon'
import { ApiError } from '../../shared/api'
import { usePagedList } from '../../shared/usePagedList'
import { PencilIcon } from '../../shared/PencilIcon'
import { configurationApi, type ConfigurationSummary } from '../configurator/configuration-api'

export function ConfigurationList({ list, selectedId, disabled, onSelect, query, onQueryChange, onRename, onRemove }: {
  list: ReturnType<typeof usePagedList<ConfigurationSummary>>
  selectedId?: number
  disabled: boolean
  query: string
  onQueryChange: (query: string) => void
  onRemove: (configuration: ConfigurationSummary) => void
  onRename: (configuration: ConfigurationSummary) => void
  onSelect: (id: number) => void
}) {
  const { items, next, loading, error, loadMore } = list

  const search = query.trim().toLocaleLowerCase('uk')
  const visible = [...new Map(items.map((item) => [item.id, item])).values()]
    .filter(({ id, name }) => name.toLocaleLowerCase('uk').includes(search) || String(id).includes(search.replace(/^#/, '')))

  return (
    <nav aria-label="Список конфігурацій" className="build-navigation">
      <label>
        <span className="sr-only">Пошук збірок</span>
        <input type="search" placeholder="Пошук збірок" value={query} onChange={(event) => onQueryChange(event.target.value)} />
      </label>
      <h2>Мої збірки</h2>
      {items.length > 0 && visible.length === 0 && <p>Серед завантажених збірок збігів немає.</p>}
      {!loading && !error && items.length === 0 && <p>Збережених конфігурацій ще немає.</p>}
      {items.length > 0 && (
        <ul className="space-y-1">
          {visible.map((configuration) => (
            <li key={configuration.id} className="saved-build" data-selected={configuration.id === selectedId}>
              <button type="button" aria-disabled={disabled} aria-current={configuration.id === selectedId ? 'true' : undefined}
                className="min-w-0 flex-1 truncate px-2.5 py-2 text-left aria-current:font-semibold"
                title={configuration.name} onClick={(event) => {
                  if (!disabled && event.detail <= 1 && configuration.id !== selectedId) onSelect(configuration.id)
                }}
                onDoubleClick={() => onRename(configuration)}>
                {configuration.name}
              </button>
              <button type="button" className="saved-build-action" aria-label={`Перейменувати «${configuration.name}»`}
                title="Перейменувати" onClick={() => onRename(configuration)}>
                <PencilIcon />
              </button>
              <button type="button" className="saved-build-action delete-build"
                aria-label={`Видалити «${configuration.name}»`} title="Видалити" disabled={disabled}
                onClick={() => onRemove(configuration)}>
                <TrashIcon />
              </button>
            </li>
          ))}
        </ul>
      )}
      {loading && <p role="status">Завантаження конфігурацій…</p>}
      {error != null && (
        <>
          <p role="alert">{error instanceof ApiError && error.status === 401
            ? 'Увійдіть в акаунт, щоб побачити свої конфігурації.'
            : 'Не вдалося завантажити конфігурації.'}</p>
          <button type="button" onClick={list.retry}>Спробувати знову</button>
        </>
      )}
      {next !== null && error == null && <button type="button" disabled={loading} onClick={loadMore}>Показати ще</button>}
    </nav>
  )
}

const guestPage = async () => ({ items: [], nextOffset: null })

export function useSavedConfigurations(authenticated: boolean) {
  return usePagedList(authenticated ? configurationApi.list : guestPage)
}
