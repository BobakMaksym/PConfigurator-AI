import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { AutoGrowingTextarea } from '../../shared/AutoGrowingTextarea'
import { PencilIcon } from '../../shared/PencilIcon'
import { ApiError } from '../../shared/api'
import { usePagedList } from '../../shared/usePagedList'
import { getChatHistory, sendChatMessage, type ChatInput } from './chat-api'

type Turn = {
  position?: number
  question: string
  answer: string
  status: 'sending' | 'saved' | 'done' | 'failed'
  tools: { id: string; name: string; finished: boolean }[]
}

export function ChatPanel({
  configId,
  onTurnDone,
  configurationBusy,
  onBusyChange,
}: {
  configurationBusy: boolean
  onBusyChange: (busy: boolean) => void
  configId: number
  onTurnDone: (id: number) => Promise<void>
}) {
  const readHistory = useCallback((offset: number) => getChatHistory(configId, offset), [configId])
  const history = usePagedList(readHistory)
  const visibleHistory = [...new Map(history.items
    .filter((message) => message.position <= (history.items[0]?.position ?? 0))
    .map((message) => [message.position, message])).values()].reverse()
  const initialHistoryPending = history.items.length === 0 && (history.loading || history.error != null)
  const [turns, setTurns] = useState<Turn[]>([])
  const [draft, setDraft] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [editing, setEditing] = useState<{ position: number; text: string } | null>(null)
  const savingEdit = busy && editing !== null
  const [resyncing, setResyncing] = useState(false)
  const active = useRef<AbortController | null>(null)
  const chatScroll = useRef<HTMLDivElement>(null)

  useEffect(() => () => active.current?.abort(), [])
  useEffect(() => {
    const thread = chatScroll.current
    if (thread?.getClientRects().length) thread.scrollTop = thread.scrollHeight
  }, [turns])

  function saveEdit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const text = editing?.text.trim()
    if (configurationBusy || !editing || !text || active.current || history.loading || resyncing) return
    void runTurn({ type: 'edit_message', position: editing.position, text })
  }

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

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const question = draft.trim()
    if (configurationBusy || !question || active.current || editing || resyncing || initialHistoryPending) return

    setDraft('')
    await runTurn(question)
  }

  async function runTurn(input: ChatInput) {
    const edit = typeof input === 'string' ? null : input
    const question = typeof input === 'string' ? input : input.text
    const controller = new AbortController()
    active.current = controller
    setError('')
    setBusy(true)
    onBusyChange(true)
    let editSaved = false
    if (!edit) {
      setTurns((current) => [...current, { question, answer: '', status: 'sending', tools: [] }])
    }

    function updateTurn(update: (turn: Turn) => Turn) {
      setTurns((current) => [...current.slice(0, -1), update(current[current.length - 1])])
    }

    try {
      await sendChatMessage(configId, input, (progress) => {
        switch (progress.type) {
          case 'message_saved':
            if (edit && !editSaved) {
              editSaved = true
              setEditing(null)
              history.setItems((items) => items.filter((item) => item.position < edit.position))
              setTurns((turns) => [
                ...turns.filter((turn) => turn.position !== undefined && turn.position < edit.position),
                { question, position: progress.position, answer: '', status: 'saved', tools: [] },
              ])
            } else {
              updateTurn((turn) => ({ ...turn, status: 'saved', position: progress.position }))
            }
            break
          case 'text_delta':
            if (edit && !editSaved) break
            updateTurn((turn) => ({ ...turn, answer: turn.answer + progress.delta }))
            break
          case 'tool_call':
            if (edit && !editSaved) break
            updateTurn((turn) => ({
              ...turn,
              tools: [...turn.tools, { id: progress.id, name: progress.name, finished: false }],
            }))
            break
          case 'tool_result':
            if (edit && !editSaved) break
            updateTurn((turn) => ({
              ...turn,
              tools: turn.tools.map((tool) => tool.id === progress.id ? { ...tool, finished: true } : tool),
            }))
            break
        }
      }, controller.signal)
      if (controller.signal.aborted) return
      if (edit && !editSaved) throw new Error('Сервер не підтвердив збереження змін.')
      updateTurn((turn) => ({ ...turn, status: 'done' }))
      try {
        await onTurnDone(configId)
      } catch {
        if (!controller.signal.aborted) {
          setError('Відповідь отримано. Щоб побачити актуальні комплектуючі, завантажте конфігурацію знову.')
        }
      }
    } catch (cause) {
      if (controller.signal.aborted) return
      if (!edit || editSaved) updateTurn((turn) => ({ ...turn, status: 'failed' }))
      setError(cause instanceof ApiError && cause.status === 401
        ? 'Увійдіть в акаунт, щоб продовжити чат.'
        : cause instanceof Error ? cause.message : 'Не вдалося отримати відповідь.')
    } finally {
      if (!controller.signal.aborted) {
        if (editSaved) {
          setResyncing(true)
          history.reload(() => {
            setTurns([])
            setResyncing(false)
          })
        }
        active.current = null
        setBusy(false)
        onBusyChange(false)
      }
    }
  }

  return (
    <section aria-labelledby="chat-title" className="chat-panel">
      <h2 id="chat-title" className="chat-heading">AI-консультант</h2>
      <div ref={chatScroll} className="chat-scroll">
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
          <button type="button" disabled={busy || history.loading || editing !== null} onClick={history.loadMore}>Показати попередні повідомлення</button>
        )}
        {!initialHistoryPending && history.items.length === 0 && turns.length === 0 && (
          <p>Запитайте про підбір або заміну комплектуючих.</p>
        )}
        <ol aria-label="Повідомлення чату" className="chat-thread">
          {visibleHistory.map(({ position, role, text }) => (
            <li key={`history-${position}`} className="whitespace-pre-wrap wrap-anywhere">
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
              {turn.status === 'failed' && <p className="text-sm text-red-800">Відповідь перервано.</p>}
              {turn.status === 'done' && !turn.answer && <p className="text-sm">Консультант завершив обробку.</p>}
            </li>
          ))}
        </ol>

        {busy && <p role="status">Консультант готує відповідь…</p>}
        {error && <p role="alert" className="text-red-800">{error}</p>}
      </div>
      <form onSubmit={(event) => void submit(event)} className="chat-compose">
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
