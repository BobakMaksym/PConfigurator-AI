import { request, withSession } from '../../shared/api'
import { pageSize, toPage } from '../../shared/usePagedList'

import type { ComponentType } from './categories'
export type { ComponentType } from './categories'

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
