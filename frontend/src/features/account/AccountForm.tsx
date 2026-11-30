import type { FormEvent, ReactNode } from 'react'

export function AccountForm({
  title,
  submit,
  busy,
  children,
  onSubmit,
}: {
  title: string
  submit: string
  busy: boolean
  children: ReactNode
  onSubmit: (data: FormData) => Promise<boolean>
}) {
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    if (await onSubmit(new FormData(form))) form.reset()
  }

  return (
    <form onSubmit={handleSubmit}>
      <fieldset disabled={busy} className="space-y-2 rounded border border-line p-3">
        <legend className="px-1 font-semibold">{title}</legend>
        {children}
        <button type="submit" className="rounded border border-line bg-panel px-3 py-1">
          {submit}
        </button>
      </fieldset>
    </form>
  )
}

export function Field({
  name,
  label,
  type = 'text',
  autoComplete,
  defaultValue,
  required = true,
}: {
  name: string
  label: string
  type?: 'email' | 'password' | 'text'
  autoComplete?: string
  defaultValue?: string
  required?: boolean
}) {
  return (
    <label className="block">
      <span className="block text-sm">{label}</span>
      <input
        name={name}
        type={type}
        autoComplete={autoComplete}
        defaultValue={defaultValue}
        required={required}
        className="w-full rounded border border-line bg-white px-2 py-1"
      />
    </label>
  )
}
