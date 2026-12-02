import type { FacetValue } from './component-search-api'

export const facetLabels: Record<string, string> = {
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

export function facetOperator(field: string) {
  if (field === 'fans_total_count') return 'gte'
  if (field === 'supported_ram_types' || field === 'supported_sockets') return 'in'
  return 'eq'
}

export function encodeFilters(filters: FacetSelection) {
  return Object.fromEntries(Object.entries(filters).map(([field, value]) => {
    switch (facetOperator(field)) {
      case 'gte': return [field + '__gte', value]
      case 'in': return [field + '__in', [String(value)]]
      default: return [field, value]
    }
  }))
}
