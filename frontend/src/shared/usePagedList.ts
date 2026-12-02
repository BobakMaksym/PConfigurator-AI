import { useEffect, useRef, useState } from 'react'

export const pageSize = 30

export function toPage<T>(items: T[], offset: number): Page<T> {
  return { items, nextOffset: items.length === pageSize ? offset + pageSize : null }
}

export type Page<T> = { items: T[]; nextOffset: number | null }

export function usePagedList<T>(readPage: (offset: number) => Promise<Page<T>>) {
  const [items, setItems] = useState<T[]>([])
  const [next, setNext] = useState<number | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<unknown>(null)
  const [request, setRequest] = useState<{ offset: number; onLoaded?: () => void }>({ offset: 0 })
  const pending = useRef(false)

  useEffect(() => {
    let active = true
    const offset = request.offset
    pending.current = true
    setLoading(true)
    setError(null)
    void Promise.resolve().then(() => active ? readPage(offset) : undefined).then((page) => {
      if (!active || !page) return
      setItems((previous) => offset === 0 ? page.items : [...previous, ...page.items])
      setNext(page.nextOffset)
      request.onLoaded?.()
    }).catch((cause: unknown) => {
      if (active) setError(cause)
    }).finally(() => {
      if (!active) return
      pending.current = false
      setLoading(false)
    })
    return () => { active = false }
  }, [readPage, request])

  function loadMore() {
    if (next !== null && !pending.current) {
      pending.current = true
      setRequest({ offset: next })
    }
  }

  function reload(onLoaded?: () => void) {
    pending.current = true
    setNext(null)
    setLoading(true)
    setRequest({ offset: 0, onLoaded })
  }

  function retry() {
    if (!pending.current) {
      pending.current = true
      setRequest({ ...request })
    }
  }

  return { items, setItems, next, loading, error, loadMore, reload, retry }
}
