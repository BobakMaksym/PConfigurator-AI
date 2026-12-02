import { ApiError, refresh, request, withSession } from '../../shared/api'

export type Profile = {
  id: number
  username: string
  email: string
  first_name: string | null
  last_name: string | null
  active: boolean
  is_admin: boolean
}

type ProfilePatch = Partial<Pick<Profile, 'first_name' | 'last_name'>>
type Credentials = { email: string; password: string }
type Registration = Credentials & ProfilePatch & { username: string }
type EmailCode = { email: string; code: string }
type PasswordReset = EmailCode & { new_password: string }

export function isSessionEnded(error: unknown) {
  return error instanceof ApiError && error.status === 401
    && ['Invalid refresh token', 'Invalid access token', 'Account unavailable'].includes(error.message)
}

export const accountApi = {
  register: (data: Registration) => request<Profile>('/auth/register', 'POST', data),
  resendRegistration: (email: string) => request<void>('/auth/registration/resend', 'POST', { email }),
  confirmRegistration: (data: EmailCode) => request<void>('/auth/registration/confirm', 'POST', data),
  login: (data: Credentials) => request<void>('/auth/login', 'POST', data),
  refresh,
  logout: () => request<void>('/auth/logout', 'POST'),
  requestPasswordReset: (email: string) => request<void>('/auth/password-reset/request', 'POST', { email }),
  confirmPasswordReset: (data: PasswordReset) => request<void>('/auth/password-reset/confirm', 'POST', data),
  getProfile: () => withSession(() => request<Profile>('/users/me', 'GET')),
  updateProfile: (data: ProfilePatch) => withSession(() => request<Profile>('/users/me', 'PATCH', data)),
  changePassword: (current_password: string, new_password: string) =>
    withSession(() => request<void>('/users/me/password', 'POST', { current_password, new_password })),
  requestDeletion: (current_password: string) =>
    withSession(() => request<void>('/users/me/deletion/request', 'POST', { current_password })),
  confirmDeletion: (current_password: string, code: string) =>
    withSession(() => request<void>('/users/me/deletion/confirm', 'POST', { current_password, code })),
}
