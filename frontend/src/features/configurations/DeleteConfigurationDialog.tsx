import { useEffect, useRef, useState, type FormEvent } from 'react'
import { configurationApi, type ConfigurationSummary } from '../configurator/configuration-api'

export function DeleteConfigurationDialog({ configuration, onClose, onDeleted }: {
  configuration: ConfigurationSummary
  onClose: () => void
  onDeleted: (id: number) => void
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const pending = useRef(false)
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    const modal = dialog.current
    modal?.showModal()
    return () => modal?.close()
  }, [])

  async function confirm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (pending.current) return
    pending.current = true
    setDeleting(true)
    setError('')
    try {
      await configurationApi.delete(configuration.id)
      onDeleted(configuration.id)
      dialog.current?.close()
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Не вдалося видалити збірку.')
    } finally {
      pending.current = false
      setDeleting(false)
    }
  }

  return (
    <dialog ref={dialog} className="workspace-dialog" aria-labelledby="delete-title" aria-describedby="delete-description"
      onClose={(event) => { if (!event.currentTarget.open) onClose() }}
      onCancel={(event) => { if (pending.current) event.preventDefault() }}>
      <form onSubmit={(event) => void confirm(event)} className="space-y-4">
        <h2 id="delete-title" className="font-semibold">Видалити збірку?</h2>
        <p id="delete-description" className="text-sm text-muted wrap-anywhere">
          Збірку «{configuration.name}» та її чат буде видалено.
        </p>
        {error && <p role="alert" className="text-sm text-error">{error}</p>}
        <div className="flex flex-wrap justify-end gap-2">
          <button className="secondary-button" type="button" disabled={deleting}
            onClick={() => dialog.current?.close()}>Скасувати</button>
          <button className="primary-button danger-button" type="submit" disabled={deleting}>
            {deleting ? 'Видаляємо…' : 'Видалити'}
          </button>
        </div>
      </form>
    </dialog>
  )
}
