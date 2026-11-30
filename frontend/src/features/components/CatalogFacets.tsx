import type { ReactNode } from 'react'
import type { ComponentFacets, FacetValue } from './component-search-api'

const facetLabels: Record<string, string> = {
  manufacturer: 'Виробник',
  socket: 'Сокет',
  supported_ram_types: 'Підтримувана пам’ять',
  cores: 'Кількість ядер',
  threads: 'Кількість потоків',
  tdp_base: 'Базовий TDP (Вт)',
  tdp_max: 'Максимальний TDP (Вт)',
  igp: 'Вбудована графіка',
  model_gpu: 'Графічний процесор',
  memory_size: 'Обсяг відеопам’яті',
  memory_type: 'Тип пам’яті',
  monitors: 'Кількість моніторів',
  power_consumption: 'Споживання (Вт)',
  additional_power: 'Додаткове живлення',
  fans: 'Кількість вентиляторів',
  lighting: 'Підсвічування',
  type: 'Тип пам’яті',
  modules: 'Кількість модулів',
  capacity: 'Обсяг пам’яті',
  speed: 'Швидкість пам’яті',
  cooling: 'Охолодження',
  colour: 'Колір',
  form_factor: 'Формфактор',
  ram_type: 'Тип оперативної пам’яті',
  chipset: 'Чипсет',
  ram_slots: 'Слоти оперативної пам’яті',
  m2_count: 'Роз’єми M.2',
  vrm_heatsink: 'Радіатор VRM',
  wifi: 'Wi-Fi',
  power: 'Потужність (Вт)',
  mb_and_cpu_powersupply: 'Живлення плати та процесора',
  pci_e_8pin_6_2: 'PCIe 6+2 pin',
  pci_e_16pin: 'PCIe 16 pin',
  pci_e_6pin: 'PCIe 6 pin',
  pci_e_8pin: 'PCIe 8 pin',
  plus_12v: 'Лінія +12 В',
  dimensions: 'Розміри',
  efficiency: 'ККД',
  cable_system: 'Тип підключення кабелів',
  certification: 'Сертифікація',
  volume: 'Обсяг накопичувача',
  read_speed: 'Швидкість читання',
  write_speed: 'Швидкість запису',
  controller: 'Контролер',
  interface_m2: 'Інтерфейс M.2',
  nvme: 'NVMe',
  radiator: 'Радіатор',
  case_type: 'Тип корпусу',
  motherboard_form_factor: 'Формфактор материнської плати',
  psu_form_factor: 'Формфактор блока живлення',
  reverse_layout_motherboard_support: 'Зворотне розташування плати',
  fans_total_count: 'Мінімум вентиляторів',
  cooler_type: 'Тип кулера',
  supported_sockets: 'Підтримувані сокети',
  radiator_size_mm: 'Розмір радіатора (мм)',
  fan_connector: 'Роз’єм вентилятора',
  pump_connector: 'Роз’єм помпи',
  fan_size_mm: 'Розмір вентилятора (мм)',
  reversible: 'Реверсивний вентилятор',
}

export type FacetSelection = Record<string, FacetValue>

function formatValue(value: FacetValue) {
  return typeof value === 'boolean' ? (value ? 'Так' : 'Ні') : String(value)
}

export function CatalogFacets({ facets, selected, disabled, onChange, children }: {
  children: ReactNode
  facets?: ComponentFacets
  selected: FacetSelection
  disabled: boolean
  onChange: (selection: FacetSelection) => void
}) {
  const fields = [...new Set([...Object.keys(facets ?? {}), ...Object.keys(selected)])]
    .filter((field) => facetLabels[field] && (facets?.[field]?.length || field in selected))
  const count = Object.keys(selected).length

  return (
    <div className="catalog-facets">
      {children}
      {fields.map((field) => {
        const buckets = facets?.[field] ?? []
        const value = selected[field]
        const current = value === undefined ? '' : JSON.stringify(value)
        return (
          <label key={field}>
            <span>{facetLabels[field]}</span>
            <select value={current} disabled={disabled} onChange={(event) => {
              const next = { ...selected }
              const bucket = buckets.find(({ value }) => JSON.stringify(value) === event.target.value)
              if (bucket) next[field] = bucket.value
              else delete next[field]
              onChange(next)
            }}>
              <option value="">Усі</option>
              {value !== undefined && !buckets.some((bucket) => bucket.value === value) && (
                <option value={current}>{formatValue(value)}</option>
              )}
              {buckets.map(({ value, count }) => (
                <option key={JSON.stringify(value)} value={JSON.stringify(value)}>
                  {formatValue(value)}{field !== 'fans_total_count' && ` (${count})`}
                </option>
              ))}
            </select>
          </label>
        )
      })}
      {count > 0 && <button className="secondary-button" type="button" disabled={disabled} onClick={() => onChange({})}>
        Скинути фільтри
      </button>}
    </div>
  )
}
