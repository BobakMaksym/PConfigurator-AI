import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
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

export function useChatTurn({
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
  useEffect(() => () => active.current?.abort(), [])
  function saveEdit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const text = editing?.text.trim()
    if (configurationBusy || !editing || !text || active.current || history.loading || resyncing) return
    void runTurn({ type: 'edit_message', position: editing.position, text })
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
  return { history, visibleHistory, initialHistoryPending, turns, draft, setDraft, busy, error, setError, editing, setEditing, savingEdit, resyncing, saveEdit, submit }
}
