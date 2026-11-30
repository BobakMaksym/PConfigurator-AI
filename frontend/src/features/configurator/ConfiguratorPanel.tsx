import caseIcon from '../../../img/case-logo.png'
import coolerIcon from '../../../img/cpu-cooler-logo.png'
import caseFanIcon from '../../../img/case-fan-logo-.png'
import cpuIcon from '../../../img/cpu-logo.png'
import gpuIcon from '../../../img/gpu-logo.png'
import motherboardIcon from '../../../img/motherboard-logo.png'
import ramIcon from '../../../img/ram-logo.png'
import ssdIcon from '../../../img/ssd-logo.png'
import psuIcon from '../../../img/psu-logo.png'
import { TrashIcon } from '../../shared/TrashIcon'
import { useMemo, useState } from 'react'
import { ComponentSearch } from '../components/ComponentSearch'
import { createComponentSearchCache } from '../components/component-search-api'
import { componentLabels, componentSummary, componentTypes, typesWithCompatibility, type ComponentType, type Configuration } from './configuration-api'

const icons: Record<ComponentType, string> = {
  cpu: cpuIcon, motherboard: motherboardIcon, gpu: gpuIcon, ram: ramIcon, ssd: ssdIcon, psu: psuIcon,
  case: caseIcon, cpu_cooler: coolerIcon, case_fan: caseFanIcon,
}

export function ConfiguratorPanel({ configuration, busy, onChange, onRemoveBuild }: {
  configuration: Configuration
  busy: boolean
  onChange: (type: ComponentType, id: number) => Promise<boolean>
  onRemoveBuild: () => void
}) {
  const [category, setCategory] = useState<ComponentType | null>(null)
  const buildKey = componentTypes.map((type) => configuration[type]?.id ?? 0).join(',')
  const catalog = useMemo(() => createComponentSearchCache(), [configuration.id, buildKey])
  const selected = componentTypes.filter((type) => configuration[type])
  const count = selected.length
  const checked = selected.filter((type) => typesWithCompatibility.has(type)).length
  const compatibilityStatus = checked > 1
    ? 'Серед перевірених комплектуючих конфліктів не виявлено'
    : 'Недостатньо комплектуючих для перевірки сумісності'
  const { errors } = configuration

  return (
    <section className="build-panel" aria-label="Комплектуючі збірки">
      <header className="build-status">
        <span className={errors.length ? 'status-error' : checked > 1 ? 'status-success' : 'text-muted'}>
          {errors.length ? 'Є проблеми сумісності' : count ? compatibilityStatus : 'Додайте комплектуючі'}
        </span>
        <button className="text-button status-error" type="button" disabled={busy} onClick={onRemoveBuild}>Видалити збірку</button>
      </header>
      {errors.length > 0 && (
        <section className="compatibility-errors" aria-label="Проблеми сумісності">
          <ul>{errors.map(({ rule_code, message }, index) => <li key={`${rule_code}-${index}`}>{message}</li>)}</ul>
        </section>
      )}
      <ul className="component-list">
        {componentTypes.map((type) => {
          const component = configuration[type]
          const open = category === type
          const pickerId = `component-picker-${type}`
          return (
            <li key={type} className="component-category-block">
              <div className="component-row" data-picker-open={open}>
                <img className="component-icon" src={icons[type]} alt="" width={44} height={44} />
                <div className="component-description">
                  <p className={component ? 'component-category' : 'font-semibold'}>{componentLabels[type]}</p>
                  {component ? (
                    <>
                      <p className="font-semibold">{component.manufacturer} {component.model}</p>
                      <p className="component-category">{componentSummary(configuration, type)}</p>
                    </>
                  ) : <p className="component-category">Не вибрано</p>}
                </div>
                <div className="component-actions">
                  <button className={component ? 'secondary-button' : 'selected-button'} type="button" disabled={busy}
                    aria-label={`${open ? 'Згорнути' : component ? 'Замінити' : 'Додати'} · ${componentLabels[type]}`}
                    aria-expanded={open} aria-controls={pickerId}
                    onClick={() => setCategory(open ? null : type)}>
                    {open ? 'Згорнути' : component ? 'Замінити' : 'Додати'}
                  </button>
                  {component && <button className="saved-build-action delete-build" type="button" disabled={busy}
                    aria-label={`Прибрати · ${componentLabels[type]}`} title="Прибрати комплектуюче"
                    onClick={() => void onChange(type, -1)}><TrashIcon /></button>}
                </div>
              </div>
              <ComponentSearch id={pickerId} category={type} configId={typesWithCompatibility.has(type) ? configuration.id : undefined} currentId={component?.id}
                open={open} disabled={busy} catalog={catalog}
                onSelect={async (id) => {
                  const saved = await onChange(type, id)
                  if (saved) setCategory(null)
                  return saved
                }} />
            </li>
          )
        })}
      </ul>
      <footer className="build-summary">
        <span>Вибрано комплектуючих</span>
        <strong>{count} / {componentTypes.length}</strong>
      </footer>
    </section>
  )
}
