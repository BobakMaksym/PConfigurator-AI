export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

function errorMessage(detail: unknown, status: number): string {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    const fields = detail.flatMap((error) =>
      Array.isArray(error?.loc) && typeof error?.msg === 'string'
        ? [error.loc.slice(1).join('.') + ': ' + error.msg]
        : [],
    )
    if (fields.length) return fields.join('\n')
  }
  return `Помилка API (HTTP ${status}).`
}

export async function request<T>(
  path: string,
  method: 'GET' | 'POST' | 'PATCH' | 'DELETE',
  data?: object,
): Promise<T> {
  const response = await fetch(path, {
    method,
    credentials: 'same-origin',
    headers: data ? { 'Content-Type': 'application/json' } : undefined,
    body: data ? JSON.stringify(data) : undefined,
  })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new ApiError(response.status, errorMessage(body?.detail, response.status))
  }
  if (response.status === 204) return undefined as T
  if (!response.headers.get('content-type')?.includes('application/json')) {
    throw new Error('API повернуло неочікувану відповідь.')
  }
  return await response.json() as T
}

let refreshInFlight: Promise<void> | undefined

export function refresh() {
  refreshInFlight ??= request<void>('/auth/refresh', 'POST').finally(() => {
    refreshInFlight = undefined
  })
  return refreshInFlight
}

export async function withSession<T>(operation: () => Promise<T>): Promise<T> {
  try {
    return await operation()
  } catch (error) {
    // The backend also uses 401 for an incorrect current password.
    if (!(error instanceof ApiError && error.status === 401 && error.message === 'Invalid access token')) {
      throw error
    }
    await refresh()
    return operation()
  }
}
