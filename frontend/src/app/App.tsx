import { DeleteConfigurationDialog } from '../features/configurations/DeleteConfigurationDialog'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { ApiError } from '../shared/api'
import { AccountPage } from '../features/account/AccountPage'
import { ChatPanel } from '../features/chat/ChatPanel'
import { RenameConfigurationDialog } from '../features/configurations/RenameConfigurationDialog'
import { ConfigurationList, useSavedConfigurations } from '../features/configurations/ConfigurationList'
import { configurationApi, type Configuration, type ConfigurationSummary } from '../features/configurator/configuration-api'
import { ConfiguratorPanel } from '../features/configurator/ConfiguratorPanel'
import { useWorkspacePanels } from './useWorkspacePanels'

import { useSession } from '../features/account/useSession'

export function App() {
  const [page, setPage] = useState<'account' | 'workspace'>('workspace')

  const session = useSession()
  const userId = session.profile?.id
  const [homeVisit, setHomeVisit] = useState(0)

  function goHome() {
    setPage('workspace')
    setHomeVisit((visit) => visit + 1)
  }

  if (session.status === 'loading') return <p role="status">Завантаження…</p>
  if (session.status === 'error') return <div role="alert">Не вдалося завантажити профіль. <button onClick={session.retry}>Спробувати знову</button></div>
  return (
    <div className="app-shell">
      <div className="account-view" hidden={page !== 'account'}>
        <header className="account-header">
          <Brand onClick={goHome} />
          <button className="account-back" type="button" onClick={() => setPage('workspace')}>
            ← До конфігуратора
          </button>
        </header>
        <AccountPage profile={session.profile} setProfile={session.setProfile} />
      </div>
      <Workspace authenticated={userId !== undefined} key={`${userId}:${homeVisit}`} visible={page === 'workspace'}
        onOpenAccount={() => setPage('account')} onGoHome={goHome} />
    </div>
  )
}

function Brand({ onClick }: { onClick: () => void }) {
  return (
    <button type="button" className="brand" onClick={onClick} aria-label="PConfig AI — головна сторінка">
      <img src={`${import.meta.env.BASE_URL}favicon.png`} alt="" width={32} height={32} />
      <span>PConfig <span className="brand-ai">AI</span></span>
    </button>
  )
}

function Workspace({ authenticated, visible, onOpenAccount, onGoHome }: {
  authenticated: boolean
  visible: boolean
  onOpenAccount: () => void
  onGoHome: () => void
}) {
  const [mode, setMode] = useState<'configurator' | 'chat'>('configurator')
  const drawer = useRef<HTMLDialogElement>(null)
  const workspace = useRef<HTMLElement>(null)
  const { panels, widths, separator, toggle } = useWorkspacePanels(workspace)
  const [configuration, setConfiguration] = useState<Configuration | null>(null)
  const [deleting, setDeleting] = useState<ConfigurationSummary | null>(null)
  const [renaming, setRenaming] = useState<ConfigurationSummary | null>(null)
  const saved = useSavedConfigurations(authenticated)
  const [query, setQuery] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const pending = useRef(false)
  const [chatBusy, setChatBusy] = useState(false)

  useEffect(() => {
    const desktop = window.matchMedia('(min-width: 1024px)')
    function closeDrawer() { if (desktop.matches) drawer.current?.close() }
    desktop.addEventListener('change', closeDrawer)
    return () => desktop.removeEventListener('change', closeDrawer)
  }, [])

  async function run(operation: () => Promise<void>) {
    if (pending.current) return false
    pending.current = true
    setBusy(true)
    setNotice('')
    try {
      await operation()
      return true
    } catch (error) {
      setNotice(error instanceof ApiError && error.status === 401
        ? 'Увійдіть в акаунт, щоб працювати зі збірками.'
        : error instanceof Error ? error.message : 'Не вдалося виконати запит.')
      return false
    } finally {
      pending.current = false
      setBusy(false)
    }
  }

  async function select(id: number) {
    if (await run(async () => setConfiguration(await configurationApi.get(id)))) drawer.current?.close()
  }

  async function create() {
    if (await run(async () => {
      const id = await configurationApi.create()
      setQuery('')
      saved.reload()
      setConfiguration(await configurationApi.get(id))
      setMode('configurator')
    })) drawer.current?.close()
  }

  function finishDeletion(id: number) {
    setConfiguration((current) => current?.id === id ? null : current)
    saved.setItems((items) => items.filter((item) => item.id !== id))
    saved.reload()
  }

  async function refreshConfiguration(id: number) {
    const updated = await configurationApi.get(id)
    setConfiguration((current) => current?.id === id ? updated : current)
  }

  const disabled = busy || chatBusy
  const list = <ConfigurationList list={saved} selectedId={configuration?.id} disabled={disabled}
    onSelect={select} query={query} onQueryChange={setQuery} onRename={setRenaming} onRemove={setDeleting} />

  const newBuildButton = (
    <div className="sidebar-toolbar">
      <button className="primary-button new-build-button" type="button" disabled={disabled} onClick={create}>
        Нова збірка
      </button>
    </div>
  )

  const accountButton = (
    <footer className="sidebar-footer">
      <button type="button" onClick={() => {
        drawer.current?.close()
        onOpenAccount()
      }}>Акаунт</button>
    </footer>
  )

  return (
    <main ref={workspace} hidden={!visible} className="workspace" style={{
      '--left-width': `${widths.left}px`,
      '--right-width': `${widths.right}px`,
      '--left-gap': panels.left.open ? '6px' : '0px',
      '--right-gap': panels.right.open ? '6px' : '0px',
    } as CSSProperties}>
      <aside id="workspace-list" className="workspace-list" data-open={panels.left.open}>
        <div className="sidebar-brand"><Brand onClick={onGoHome} /></div>
        {newBuildButton}
        <div className="sidebar-content">{list}</div>
        {accountButton}
      </aside>
      {panels.left.open && <div className="panel-divider divider-left" {...separator('left')} />}
      <header className="workspace-heading">
        <button className="mobile-menu" type="button" aria-label="Відкрити список збірок"
          aria-haspopup="dialog" onClick={() => drawer.current?.showModal()}>☰</button>
        <button type="button" className="workspace-brand-mark" onClick={onGoHome} aria-label="PConfig AI — головна сторінка">
          <img src={`${import.meta.env.BASE_URL}favicon.png`} alt="" width={28} height={28} />
        </button>
        <h1>{configuration ? (
          <button type="button" className="build-title" title="Двічі клацніть, щоб перейменувати"
            onClick={(event) => { if (event.detail === 0) setRenaming(configuration) }}
            onDoubleClick={() => setRenaming(configuration)}>
            {configuration.name}
          </button>
        ) : 'Конфігуратор ПК'}</h1>
      </header>
      <PanelToggle side="left" open={panels.left.open} onClick={() => toggle('left')} />
      <PanelToggle side="right" open={panels.right.open} onClick={() => toggle('right')} />
      <div className="workspace-modes" role="group" aria-label="Режим роботи">
        <button type="button" aria-pressed={mode === 'chat'} onClick={() => setMode('chat')}>Чат</button>
        <button type="button" aria-pressed={mode === 'configurator'} onClick={() => setMode('configurator')}>Збірка</button>
      </div>
      <div className="workspace-notice" hidden={!notice && !busy}>
        {notice && <p role="alert">{notice}</p>}
        {busy && <p role="status">Завантаження…</p>}
      </div>
      <div className="workspace-build" data-mobile-active={mode === 'configurator'}>
        {configuration ? (
          <ConfiguratorPanel key={configuration.id} configuration={configuration} busy={disabled}
            onRemoveBuild={() => setDeleting(configuration)}
            onChange={(type, id) => run(async () => {
              setConfiguration(await configurationApi.update(configuration.id, { [`${type}_id`]: id }))
            })} />
        ) : (
          <div className="empty-build">
            <p>Створіть нову збірку або виберіть збережену.</p>
            <button className="primary-button" type="button" disabled={disabled} onClick={create}>Нова збірка</button>
          </div>
        )}
      </div>
      {panels.right.open && <div className="panel-divider divider-right" {...separator('right')} />}
      <aside id="workspace-chat" className="workspace-chat" data-open={panels.right.open} data-mobile-active={mode === 'chat'}>
        {configuration ? (
          <ChatPanel key={configuration.id} configId={configuration.id} onTurnDone={refreshConfiguration}
            configurationBusy={busy} onBusyChange={setChatBusy} />
        ) : (
          <section className="chat-empty" aria-label="AI-консультант">
            <h2>AI-консультант</h2>
            <p>Виберіть або створіть збірку, щоб почати чат.</p>
          </section>
        )}
      </aside>
      {deleting && (
        <DeleteConfigurationDialog configuration={deleting} onClose={() => setDeleting(null)} onDeleted={finishDeletion} />
      )}
      {renaming && (
        <RenameConfigurationDialog key={renaming.id} configuration={renaming} busy={disabled || saved.loading}
          onClose={() => setRenaming(null)} onRenamed={(id, name) => {
            setConfiguration((current) => current?.id === id ? { ...current, name } : current)
            saved.setItems((items) => items.map((item) => item.id === id ? { ...item, name } : item))
          }} />
      )}
      <dialog ref={drawer} aria-label="Збірки" className="navigation-drawer"
        onClick={(event) => { if (event.target === event.currentTarget) drawer.current?.close() }}>
        <div>
          <form method="dialog" className="drawer-close"><button type="submit">Закрити</button></form>
          {newBuildButton}
          <div className="sidebar-content">{list}</div>
          {accountButton}
        </div>
      </dialog>
    </main>
  )
}

function PanelToggle({ side, open, onClick }: {
  side: 'left' | 'right'
  open: boolean
  onClick: () => void
}) {
  const panel = side === 'left' ? 'список збірок' : 'AI-чат'
  const label = `${open ? 'Згорнути' : 'Відкрити'} ${panel}`

  return (
    <button className="panel-toggle" type="button" data-side={side} data-open={open}
      aria-controls={side === 'left' ? 'workspace-list' : 'workspace-chat'}
      aria-expanded={open} aria-label={label} title={label} onClick={onClick}>
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor"
        strokeWidth="1.4" aria-hidden="true">
        <rect x="2.5" y="3.5" width="15" height="13" rx="2.4" />
        <path d={side === 'left' ? 'M8 4v12' : 'M12 4v12'} />
      </svg>
    </button>
  )
}
