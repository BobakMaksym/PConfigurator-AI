import { useLayoutEffect, useRef } from 'react'
import { useChatTurn } from './useChatTurn'
import { AutoGrowingTextarea } from '../../shared/AutoGrowingTextarea'
import { PencilIcon } from '../../shared/PencilIcon'
import { ApiError } from '../../shared/api'
export function ChatPanel(props: Parameters<typeof useChatTurn>[0]) {
  const { configurationBusy } = props
  const { history, visibleHistory, initialHistoryPending, turns, draft, setDraft, busy, error, setError, editing, setEditing, savingEdit, resyncing, saveEdit, submit } = useChatTurn(props)
  const chatScroll = useRef<HTMLDivElement>(null)
  const follow = useRef(true)
  const anchor = useRef<{ position: string; top: number } | null>(null)
  useLayoutEffect(() => {
    const el = chatScroll.current
    if (!el || history.loading) return
    const saved = anchor.current
    if (saved) {
      const row = el.querySelector('[data-position="' + saved.position + '"]')
      if (row) el.scrollTop += row.getBoundingClientRect().top - saved.top
      anchor.current = null
    } else if (follow.current && el.getClientRects().length) el.scrollTop = el.scrollHeight
  }, [turns, history.items, history.loading])
  function userMessage(text: string, position?: number) {
    if (position !== undefined && editing?.position === position) {
      return (
        <form onSubmit={(event) => void saveEdit(event)} className="chat-edit-form">
          <label className="block">
            <span className="sr-only">Редагувати повідомлення</span>
            <AutoGrowingTextarea className="block w-full rounded-xl border border-line bg-panel px-3 py-2.5"
              value={editing.text} disabled={savingEdit} required
              onChange={(event) => setEditing({ position, text: event.target.value })} />
          </label>
          <p className="text-xs text-muted">Після надсилання всі наступні повідомлення буде видалено.</p>
          <div className="flex flex-wrap justify-end gap-2">
            <button type="button" className="secondary-button" disabled={savingEdit} onClick={() => setEditing(null)}>Скасувати</button>
            <button type="submit" className="primary-button" disabled={configurationBusy || savingEdit || !editing.text.trim()}>Надіслати</button>
          </div>
        </form>
      )
    }
    const actionsDisabled = configurationBusy || busy || resyncing || history.loading || editing !== null
    return (
      <div className="chat-user-row">
        <p className="chat-user whitespace-pre-wrap wrap-anywhere"><strong>Ви</strong> {text}</p>
        {position !== undefined && (
          <button type="button" className="chat-edit"
            aria-label="Редагувати повідомлення" title="Редагувати повідомлення"
            disabled={actionsDisabled}
            onClick={() => {
              setError('')
              setEditing({ position, text })
            }}>
            <PencilIcon />
          </button>
        )}
      </div>
    )
  }

  return (
    <section aria-labelledby="chat-title" className="chat-panel">
      <h2 id="chat-title" className="chat-heading">AI-консультант</h2>
      <div ref={chatScroll} onScroll={({ currentTarget: el }) => { follow.current = el.scrollHeight - el.scrollTop - el.clientHeight < 32 }} className="chat-scroll">
        {history.loading && <p role="status">Завантаження історії…</p>}
        {history.error != null && (
          <div>
            <p role="alert">{history.error instanceof ApiError && history.error.status === 401
              ? 'Увійдіть в акаунт, щоб побачити історію.'
              : 'Не вдалося завантажити історію.'}</p>
            <button type="button" disabled={busy || editing !== null} onClick={history.retry}>Спробувати знову</button>
          </div>
        )}
        {history.next !== null && history.error == null && (
          <button type="button" disabled={busy || history.loading || editing !== null} onClick={() => {
            const first = chatScroll.current?.querySelector<HTMLElement>('[data-position]')
            if (first?.dataset.position) anchor.current = { position: first.dataset.position, top: first.getBoundingClientRect().top }
            history.loadMore()
          }}>Показати попередні повідомлення</button>
        )}
        {!initialHistoryPending && history.items.length === 0 && turns.length === 0 && (
          <p>Запитайте про підбір або заміну комплектуючих.</p>
        )}
        <ol aria-label="Повідомлення чату" className="chat-thread">
          {visibleHistory.map(({ position, role, text }) => (
            <li data-position={position} key={`history-${position}`} className="whitespace-pre-wrap wrap-anywhere">
              {role === 'user' ? userMessage(text, position) : <p className="chat-answer"><strong>Консультант</strong>{text}</p>}
            </li>
          ))}
          {turns.map((turn, index) => (
            <li key={index} className="space-y-3">
              {userMessage(turn.question, turn.position)}
              {turn.answer && (
                <p className="chat-answer"><strong>Консультант</strong>{turn.answer}</p>
              )}
              {turn.tools.length > 0 && (
                <ul aria-label="Дії консультанта" className="text-sm text-muted">
                  {turn.tools.map((tool) => (
                    <li key={tool.id}>{tool.name} {tool.finished ? '· завершено' : '· виконується'}</li>
                  ))}
                </ul>
              )}
              {turn.status === 'failed' && <p className="text-sm text-error">Відповідь перервано.</p>}
              {turn.status === 'done' && !turn.answer && <p className="text-sm">Консультант завершив обробку.</p>}
            </li>
          ))}
        </ol>

        {busy && <p role="status">Консультант готує відповідь…</p>}
        {error && <p role="alert" className="text-error">{error}</p>}
      </div>
      <form onSubmit={(event) => { follow.current = true; void submit(event) }} className="chat-compose">
        <label className="block">
          <span className="sr-only">Повідомлення</span>
          <AutoGrowingTextarea
            placeholder="Запитайте про свою збірку…"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            required
          />
        </label>
        <button type="submit" disabled={configurationBusy || busy || editing !== null || resyncing || initialHistoryPending || !draft.trim()} className="chat-send" aria-label="Надіслати" title="Надіслати">
          <span aria-hidden="true">↑</span>
        </button>
      </form>
    </section>
  )
}
