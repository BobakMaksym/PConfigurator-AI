import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'

export function ConfigurationDialog({ title, confirmLabel, pendingLabel, disabled, danger, onConfirm, onClose, children }: {
  title: string
  confirmLabel: string
  pendingLabel: string
  disabled?: boolean
  danger?: boolean
  onConfirm: () => Promise<void>
  onClose: () => void
  children: (saving: boolean) => ReactNode
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const pending = useRef(false)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    const modal = dialog.current
    modal?.showModal()
    modal?.querySelector('input')?.select()
    return () => modal?.close()
  }, [])

  async function confirm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (disabled || pending.current) return
    pending.current = true
    setSaving(true)
    setError('')
    try {
      await onConfirm()
      dialog.current?.close()
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Не вдалося виконати запит.')
    } finally {
      pending.current = false
      setSaving(false)
    }
  }

  return (
    <dialog ref={dialog} className="workspace-dialog" aria-labelledby="configuration-action-title"
      onClose={(event) => { if (!event.currentTarget.open) onClose() }}
      onCancel={(event) => { if (pending.current) event.preventDefault() }}>
      <form onSubmit={(event) => void confirm(event)} className="space-y-4">
        <h2 id="configuration-action-title" className="font-semibold">{title}</h2>
        {children(saving)}
        {error && <p role="alert" className="text-sm text-error">{error}</p>}
        <div className="flex flex-wrap justify-end gap-2">
          <button className="secondary-button" type="button" disabled={saving}
            onClick={() => dialog.current?.close()}>Скасувати</button>
          <button className={danger ? "primary-button danger-button" : "primary-button"} type="submit" disabled={disabled || saving}>
            {saving ? pendingLabel : confirmLabel}
          </button>
        </div>
      </form>
    </dialog>
  )
}
