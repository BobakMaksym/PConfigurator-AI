import { ConfigurationDialog } from './ConfigurationDialog'
import { configurationApi, type ConfigurationSummary } from '../configurator/configuration-api'

export function DeleteConfigurationDialog({ configuration, onClose, onDeleted }: {
  configuration: ConfigurationSummary
  onClose: () => void
  onDeleted: (id: number) => void
}) {
  return <ConfigurationDialog title="Видалити збірку?" confirmLabel="Видалити" pendingLabel="Видаляємо…" danger onClose={onClose}
    onConfirm={async () => {
      await configurationApi.delete(configuration.id)
      onDeleted(configuration.id)
    }}>
    {() => <p className="text-sm text-muted wrap-anywhere">Збірку «{configuration.name}» та її чат буде видалено.</p>}
  </ConfigurationDialog>
}
