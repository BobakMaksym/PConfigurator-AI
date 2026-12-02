import { request, withSession } from '../../shared/api'
import { pageSize, toPage } from '../../shared/usePagedList'
import { configurationApi } from '../configurator/configuration-api'

export type ChatHistoryMessage = {
  position: number
  role: 'user' | 'assistant'
  text: string
}

export async function getChatHistory(configId: number, offset: number) {
  const messages = await withSession(() => request<ChatHistoryMessage[]>(
    `/configuration/${configId}/chat?limit=${pageSize}&offset=${offset}`, 'GET',
  ))
  return toPage(messages, offset)
}

export type ChatInput = string | { type: 'edit_message'; position: number; text: string }

type ProgressEvent =
  | { type: 'message_saved'; position: number }
  | { type: 'text_delta'; delta: string }
  | { type: 'tool_call'; id: string; name: string }
  | { type: 'tool_result'; id: string }

type ChatEvent = ProgressEvent | { type: 'done' } | { type: 'error'; message: string }

function parseEvent(raw: unknown): ChatEvent | undefined {
  if (typeof raw !== 'string') return
  const event = JSON.parse(raw)
  switch (event?.type) {
    case 'message_saved':
      if (Number.isInteger(event.position)) return { type: event.type, position: event.position }
      break
    case 'text_delta':
      if (typeof event.delta === 'string') return { type: event.type, delta: event.delta }
      break
    case 'tool_call':
      if (typeof event.id === 'string' && typeof event.name === 'string') {
        return { type: event.type, id: event.id, name: event.name }
      }
      break
    case 'tool_result':
      if (typeof event.id === 'string') return { type: event.type, id: event.id }
      break
    case 'error':
      if (typeof event.message === 'string') return { type: event.type, message: event.message }
      break
    case 'done':
      return { type: event.type }
  }
}

export async function sendChatMessage(
  configId: number,
  message: ChatInput,
  onProgress: (event: ProgressEvent) => void,
  signal: AbortSignal,
): Promise<void> {
  // A rejected upgrade does not expose the HTTP status to browser JavaScript.
  // Check access through HTTP first so an expired cookie can be refreshed.
  await configurationApi.get(configId)
  signal.throwIfAborted()

  const url = new URL(`/configuration/${configId}/chat`, window.location.href)
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
  return new Promise((resolve, reject) => {
    const socket = new WebSocket(url)
    let settled = false
    const finish = (error?: Error) => {
      if (settled) return
      settled = true
      signal.removeEventListener('abort', abort)
      if (socket.readyState < WebSocket.CLOSING) socket.close()
      if (error) reject(error)
      else resolve()
    }
    const abort = () => finish(new DOMException('Chat turn cancelled', 'AbortError'))
    signal.addEventListener('abort', abort, { once: true })

    socket.onopen = () => {
      try {
        socket.send(typeof message === 'string' ? message : JSON.stringify(message))
      } catch {
        finish(new Error('Не вдалося надіслати повідомлення.'))
      }
    }
    socket.onmessage = ({ data }) => {
      if (settled) return
      try {
        const event = parseEvent(data)
        if (!event) return
        if (event.type === 'done') finish()
        else if (event.type === 'error') finish(new Error(event.message))
        else onProgress(event)
      } catch {
        finish(new Error('Сервер надіслав некоректну подію чату.'))
      }
    }
    socket.onclose = ({ reason }) => finish(new Error(reason || 'З’єднання з чатом закрилося до завершення відповіді.'))
    socket.onerror = () => finish(new Error('Не вдалося підключитися до чату.'))
  })
}
