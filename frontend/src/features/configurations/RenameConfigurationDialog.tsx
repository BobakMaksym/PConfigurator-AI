import { useEffect, useRef, useState, type FormEvent } from 'react'
import { configurationApi, type ConfigurationSummary } from '../configurator/configuration-api'

export function RenameConfigurationDialog({ configuration, busy, onClose, onRenamed }: {
  configuration: ConfigurationSummary
  busy: boolean
  onClose: () => void
  onRenamed: (id: number, name: string) => void
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const input = useRef<HTMLInputElement>(null)
  const pending = useRef(false)
  const [name, setName] = useState(configuration.name)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    const modal = dialog.current
    modal?.showModal()
    input.current?.select()
    return () => modal?.close()
  }, [])

  async function confirm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmed = name.trim()
    if (busy || pending.current || !trimmed) return
    pending.current = true
    setSaving(true)
    setError('')
    try {
      const result = await configurationApi.rename(configuration.id, trimmed)
      onRenamed(configuration.id, result.name)
      dialog.current?.close()
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Не вдалося перейменувати збірку.')
    } finally {
      pending.current = false
      setSaving(false)
    }
  }

  return (
    <dialog ref={dialog} className="workspace-dialog" aria-labelledby="rename-title"
      onClose={(event) => { if (!event.currentTarget.open) onClose() }}
      onCancel={(event) => { if (pending.current) event.preventDefault() }}>
      <form onSubmit={(event) => void confirm(event)} className="space-y-4">
        <h2 id="rename-title" className="font-semibold">Перейменувати збірку</h2>
        <label className="block">
          <span className="sr-only">Назва збірки</span>
          <input ref={input} className="w-full rounded-xl border border-line px-3 py-2" value={name}
            onChange={(event) => setName(event.target.value)} required maxLength={120} disabled={saving} />
        </label>
        {error && <p role="alert" className="text-sm text-error">{error}</p>}
        <div className="flex flex-wrap justify-end gap-2">
          <button className="secondary-button" type="button" disabled={saving}
            onClick={() => dialog.current?.close()}>Скасувати</button>
          <button className="primary-button" type="submit" disabled={busy || saving || !name.trim()}>
            Підтвердити
          </button>
        </div>
      </form>
    </dialog>
  )
}
