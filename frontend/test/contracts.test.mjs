import assert from 'node:assert/strict'
import test from 'node:test'
import { registerHooks } from 'node:module'

// The app uses Vite's extensionless TypeScript imports.
registerHooks({ resolve(specifier, context, next) {
  if (specifier.startsWith('.') && !/\.\w+$/.test(specifier)) return next(specifier + '.ts', context)
  return next(specifier, context)
} })
const { withSession, ApiError } = await import('../src/shared/api.ts')
const { createComponentSearchCache } = await import('../src/features/components/component-search-api.ts')
const { sendChatMessage } = await import('../src/features/chat/chat-api.ts')

test('parallel expired requests share a refresh and retry once', async (t) => {
  const refresh = t.mock.method(globalThis, 'fetch', async () => new Response(null, { status: 204 }))
  const operation = () => {
    let calls = 0
    return withSession(async () => {
      if (!calls++) throw new ApiError(401, 'Invalid access token')
      return calls
    })
  }
  assert.deepEqual(await Promise.all([operation(), operation()]), [2, 2])
  assert.equal(refresh.mock.callCount(), 1)
})

test('catalog shares pending requests and expires 60 seconds after success', async (t) => {
  let now = 0
  t.mock.method(Date, 'now', () => now)
  const fetch = t.mock.method(globalThis, 'fetch', async () => Response.json([]))
  const cache = createComponentSearchCache()
  const read = () => cache.page('cpu', { limit: 21, offset: 0 })
  const first = read()
  assert.equal(read(), first)
  await first
  now = 59999
  assert.equal(read(), first)
  now++
  await read()
  assert.equal(fetch.mock.callCount(), 2)
})

for (const saved of [false, true]) {
  test('interrupted edit exposes acknowledgement only after persistence: ' + saved, async (t) => {
    t.mock.method(globalThis, 'fetch', async () => Response.json({ id: 1 }))
    let socket
    const previous = globalThis.window
    globalThis.window = { location: { href: 'http://localhost/' } }
    t.after(() => { if (previous) globalThis.window = previous; else delete globalThis.window })
    const originalSocket = globalThis.WebSocket
    t.after(() => { globalThis.WebSocket = originalSocket })
    globalThis.WebSocket = class {
      constructor() { socket = this }
      send(raw) { assert.deepEqual(JSON.parse(raw), input) }
      close() {}
    }
    const input = { type: 'edit_message', position: 4, text: 'edit' }
    const events = []
    const result = sendChatMessage(1, input, event => events.push(event), new AbortController().signal)
    await new Promise(resolve => setImmediate(resolve))
    socket.onopen()
    const ack = { type: 'message_saved', position: 4 }
    if (saved) socket.onmessage({ data: JSON.stringify(ack) })
    socket.onclose({ reason: 'offline' })
    await assert.rejects(result, /offline/)
    assert.deepEqual(events, saved ? [ack] : [])
  })
}
