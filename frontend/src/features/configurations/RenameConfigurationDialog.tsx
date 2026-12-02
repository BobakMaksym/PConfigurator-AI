import { useState } from 'react'
import { ConfigurationDialog } from './ConfigurationDialog'
import { configurationApi, type ConfigurationSummary } from '../configurator/configuration-api'

export function RenameConfigurationDialog({ configuration, busy, onClose, onRenamed }: {
  configuration: ConfigurationSummary
  busy: boolean
  onClose: () => void
  onRenamed: (id: number, name: string) => void
}) {
  const [name, setName] = useState(configuration.name)
  return <ConfigurationDialog title="Перейменувати збірку" confirmLabel="Підтвердити" pendingLabel="Збереження…" disabled={busy || !name.trim()} onClose={onClose}
    onConfirm={async () => {
      const result = await configurationApi.rename(configuration.id, name.trim())
      onRenamed(configuration.id, result.name)
    }}>
    {(saving) => <label className="block">
          <span className="sr-only">Назва збірки</span>
          <input className="w-full rounded-xl border border-line px-3 py-2" value={name}
            onChange={(event) => setName(event.target.value)} required maxLength={120} disabled={saving} />
        </label>}
  </ConfigurationDialog>
}
