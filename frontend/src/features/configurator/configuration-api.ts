import { request, withSession } from '../../shared/api'
import { pageSize, toPage } from '../../shared/usePagedList'

export const componentLabels = {
  cpu: 'Процесор',
  motherboard: 'Материнська плата',
  gpu: 'Відеокарта',
  ram: 'Оперативна пам’ять',
  ssd: 'Накопичувач',
  psu: 'Блок живлення',
  case: 'Корпус',
  cpu_cooler: 'Кулер процесора',
  case_fan: 'Корпусний вентилятор',
} as const

export type ComponentType = keyof typeof componentLabels
export const typesWithCompatibility: ReadonlySet<ComponentType> = new Set(['cpu', 'motherboard', 'gpu', 'ram', 'ssd', 'psu'])
export const componentTypes = Object.keys(componentLabels) as ComponentType[]

type Component = {
  id: number
  manufacturer: string
  model: string
}

export type ConfigurationSummary = { id: number; name: string }

export type Configuration = ConfigurationSummary & {
  cpu: (Component & { socket: string; cores: number; threads: number }) | null
  motherboard: (Component & { socket: string; form_factor: string; chipset: string }) | null
  gpu: (Component & { memory_size: number; memory_type: string }) | null
  ram: (Component & { type: string; speed: number }) | null
  ssd: (Component & { form_factor: string; nvme: boolean | null }) | null
  psu: (Component & { power: number; certification: string | null }) | null
  case: (Component & { case_type: string | null; motherboard_form_factor: string | null }) | null
  cpu_cooler: (Component & { cooler_type: string | null; max_tdp_w: number | null; radiator_size_mm: number | null }) | null
  case_fan: (Component & { fan_size_mm: number | null; fan_connector: string | null; max_rpm: number | null }) | null
} & {
  errors: { rule_code: string; message: string }[]
}


export function componentSummary(configuration: Configuration, type: ComponentType) {
  const { cpu, motherboard, gpu, ram, ssd, psu, case: pcCase, cpu_cooler, case_fan } = configuration
  const values = {
    cpu: cpu && [cpu.socket, cpu.cores && `${cpu.cores} ядер`, cpu.threads && `${cpu.threads} потоків`],
    motherboard: motherboard && [motherboard.socket, motherboard.chipset, motherboard.form_factor],
    gpu: gpu && [gpu.memory_size && `${gpu.memory_size} ГБ`, gpu.memory_type],
    ram: ram && [ram.type, ram.speed && `${ram.speed} МТ/с`],
    ssd: ssd && [ssd.form_factor, ssd.nvme && 'NVMe'],
    psu: psu && [psu.power && `${psu.power} Вт`, psu.certification],
    case: pcCase && [pcCase.case_type, pcCase.motherboard_form_factor],
    cpu_cooler: cpu_cooler && [cpu_cooler.cooler_type, cpu_cooler.max_tdp_w && `${cpu_cooler.max_tdp_w} Вт`,
      cpu_cooler.radiator_size_mm && `Радіатор ${cpu_cooler.radiator_size_mm} мм`],
    case_fan: case_fan && [case_fan.fan_size_mm && `${case_fan.fan_size_mm} мм`, case_fan.fan_connector,
      case_fan.max_rpm && `${case_fan.max_rpm} об/хв`],
  }
  return values[type]?.filter(Boolean).join(' · ')
}

export type ConfigurationPatch = Partial<Record<`${ComponentType}_id`, number>>

export const configurationApi = {
  list: async (offset: number) => {
    const configurations = await withSession(() =>
      request<ConfigurationSummary[]>(`/configuration/?limit=${pageSize}&offset=${offset}`, 'GET'),
    )
    return toPage(configurations, offset)
  },
  get: (id: number) =>
    withSession(() => request<Configuration>(`/configuration/${id}`, 'GET')),
  update: (id: number, changes: ConfigurationPatch) =>
    withSession(() => request<Configuration>(`/configuration/${id}`, 'PATCH', changes)),
  rename: (id: number, name: string) =>
    withSession(() => request<{ name: string }>(`/configuration/${id}/name`, 'PATCH', { name })),
  create: () =>
    withSession(() => request<number>('/configuration/', 'POST')),
  delete: (id: number) =>
    withSession(() => request<void>(`/configuration/?config_id=${id}`, 'DELETE')),
}
