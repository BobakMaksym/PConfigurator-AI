import caseIcon from '../../assets/slots/case-logo.webp'
import coolerIcon from '../../assets/slots/cpu-cooler-logo.webp'
import caseFanIcon from '../../assets/slots/case-fan-logo-.webp'
import cpuIcon from '../../assets/slots/cpu-logo.webp'
import gpuIcon from '../../assets/slots/gpu-logo.webp'
import motherboardIcon from '../../assets/slots/motherboard-logo.webp'
import ramIcon from '../../assets/slots/ram-logo.webp'
import ssdIcon from '../../assets/slots/ssd-logo.webp'
import psuIcon from '../../assets/slots/psu-logo.webp'
import type { Configuration } from './configuration-api'

type SlotDefinition = {
  label: string
  icon: string
  compatible: boolean
  summary: (configuration: Configuration) => (string | number | boolean | null)[] | null
}

export const categories = {
  cpu: {
    label: 'Процесор', icon: cpuIcon, compatible: true,
    summary: ({ cpu }) => cpu && [cpu.socket, cpu.cores && `${cpu.cores} ядер`, cpu.threads && `${cpu.threads} потоків`],
  },
  motherboard: {
    label: 'Материнська плата', icon: motherboardIcon, compatible: true,
    summary: ({ motherboard }) => motherboard && [motherboard.socket, motherboard.chipset, motherboard.form_factor],
  },
  gpu: {
    label: 'Відеокарта', icon: gpuIcon, compatible: true,
    summary: ({ gpu }) => gpu && [gpu.memory_size && `${gpu.memory_size} ГБ`, gpu.memory_type],
  },
  ram: {
    label: 'Оперативна пам’ять', icon: ramIcon, compatible: true,
    summary: ({ ram }) => ram && [ram.type, ram.speed && `${ram.speed} МТ/с`],
  },
  ssd: {
    label: 'Накопичувач', icon: ssdIcon, compatible: true,
    summary: ({ ssd }) => ssd && [ssd.form_factor, ssd.nvme && 'NVMe'],
  },
  psu: {
    label: 'Блок живлення', icon: psuIcon, compatible: true,
    summary: ({ psu }) => psu && [psu.power && `${psu.power} Вт`, psu.certification],
  },
  case: {
    label: 'Корпус', icon: caseIcon, compatible: false,
    summary: ({ case: pcCase }) => pcCase && [pcCase.case_type, pcCase.motherboard_form_factor],
  },
  cpu_cooler: {
    label: 'Кулер процесора', icon: coolerIcon, compatible: false,
    summary: ({ cpu_cooler }) => cpu_cooler && [cpu_cooler.cooler_type, cpu_cooler.max_tdp_w && `${cpu_cooler.max_tdp_w} Вт`,
      cpu_cooler.radiator_size_mm && `Радіатор ${cpu_cooler.radiator_size_mm} мм`],
  },
  case_fan: {
    label: 'Корпусний вентилятор', icon: caseFanIcon, compatible: false,
    summary: ({ case_fan }) => case_fan && [case_fan.fan_size_mm && `${case_fan.fan_size_mm} мм`, case_fan.fan_connector,
      case_fan.max_rpm && `${case_fan.max_rpm} об/хв`],
  },
} satisfies Record<string, SlotDefinition>

export type ComponentType = keyof typeof categories
export const componentTypes = Object.keys(categories) as ComponentType[]
