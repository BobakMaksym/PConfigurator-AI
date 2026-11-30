import { useEffect, useRef, useState } from 'react'
import { accountApi, isSessionEnded, type Profile } from './account-api'
import { AccountForm, Field } from './AccountForm'

function value(data: FormData, name: string) {
  return String(data.get(name) ?? '')
}

function nameFields(data: FormData) {
  return {
    first_name: value(data, 'first_name').trim() || null,
    last_name: value(data, 'last_name').trim() || null,
  }
}

export function AccountPage({ onSessionChange }: { onSessionChange: (id: number | null) => void }) {
  const [profile, setProfile] = useState<Profile | null>(null)
  const [email, setEmail] = useState('')
  const [busy, setBusy] = useState(true)
  const [notice, setNotice] = useState<{ text: string; error?: boolean }>()
  const submitting = useRef(false)
  const initialProfile = useRef<Promise<Profile> | null>(null)

  useEffect(() => {
    let active = true

    async function restoreSession() {
      try {
        initialProfile.current ??= accountApi.getProfile()
        const user = await initialProfile.current
        if (active) setProfile(user)
      } catch (error) {
        if (active && !isSessionEnded(error)) showError(error)
      } finally {
        if (active) setBusy(false)
      }
    }

    void restoreSession()
    return () => { active = false }
  }, [])

  const userId = profile?.id ?? null
  useEffect(() => { onSessionChange(userId) }, [userId, onSessionChange])

  function showError(error: unknown) {
    setNotice({
      text: error instanceof Error ? error.message : 'Не вдалося виконати запит.',
      error: true,
    })
  }

  function action<T extends unknown[]>(message: string, operation: (...args: T) => Promise<void>) {
    return async (...args: T) => {
      if (submitting.current || busy) return false
      submitting.current = true
      setBusy(true)
      setNotice(undefined)
      try {
        await operation(...args)
        setNotice({ text: message })
        return true
      } catch (error) {
        if (isSessionEnded(error)) setProfile(null)
        showError(error)
        return false
      } finally {
        submitting.current = false
        setBusy(false)
      }
    }
  }

  const emailField = <Field name="email" label="Email" type="email" autoComplete="email" defaultValue={email} />
  const codeField = <Field name="code" label="Код підтвердження" autoComplete="one-time-code" />
  const currentPassword = <Field name="current_password" label="Поточний пароль" type="password" autoComplete="current-password" />
  const newPassword = <Field name="new_password" label="Новий пароль" type="password" autoComplete="new-password" />
  const requestedCode = 'Запит прийнято. Якщо акаунт відповідає умовам, бекенд надішле код.'

  return (
    <main className="mx-auto max-w-2xl space-y-5 px-4 py-5">
      <h1 className="text-xl font-semibold">Обліковий запис</h1>
      <p>{busy ? 'Виконується запит…' : profile ? 'Ви увійшли в акаунт.' : 'Ви не увійшли в акаунт.'}</p>
      {notice && (
        <p role={notice.error ? 'alert' : 'status'} className={notice.error ? 'whitespace-pre-line text-red-800' : ''}>
          {notice.text}
        </p>
      )}

      {profile ? (
        <>
          <dl className="space-y-1">
            <div><dt className="inline font-semibold">Логін </dt><dd className="inline">{profile.username}</dd></div>
            <div><dt className="inline font-semibold">Email </dt><dd className="inline">{profile.email}</dd></div>
            <div><dt className="inline font-semibold">Ім’я </dt><dd className="inline">{profile.first_name ?? '—'}</dd></div>
            <div><dt className="inline font-semibold">Прізвище </dt><dd className="inline">{profile.last_name ?? '—'}</dd></div>
          </dl>

          <div className="flex flex-wrap gap-2">
            <button type="button" disabled={busy} className="rounded border border-line px-3 py-1"
              onClick={action('Профіль завантажено.', async () => setProfile(await accountApi.getProfile()))}>
              Завантажити профіль
            </button>
            <button type="button" disabled={busy} className="rounded border border-line px-3 py-1"
              onClick={action('Сесію оновлено.', async () => {
                await accountApi.refresh()
                setProfile(await accountApi.getProfile())
              })}>
              Оновити сесію
            </button>
            <button type="button" disabled={busy} className="rounded border border-line px-3 py-1"
              onClick={action('Ви вийшли з акаунта.', async () => {
                await accountApi.logout()
                setProfile(null)
              })}>
              Вийти
            </button>
          </div>

          <AccountForm title="Редагування профілю" submit="Зберегти" busy={busy}
            onSubmit={action('Профіль оновлено.', async (data: FormData) => {
              const names = nameFields(data)
              setProfile(await accountApi.updateProfile(names))
            })}>
            <Field name="first_name" label="Ім’я" autoComplete="given-name" defaultValue={profile.first_name ?? ''} required={false} />
            <Field name="last_name" label="Прізвище" autoComplete="family-name" defaultValue={profile.last_name ?? ''} required={false} />
          </AccountForm>

          <AccountForm title="Зміна пароля" submit="Змінити пароль" busy={busy}
            onSubmit={action('Пароль змінено. Увійдіть знову.', async (data: FormData) => {
              await accountApi.changePassword(value(data, 'current_password'), value(data, 'new_password'))
              setProfile(null)
            })}>
            {currentPassword}
            {newPassword}
          </AccountForm>

          <AccountForm title="Запит на видалення акаунта" submit="Запросити код" busy={busy}
            onSubmit={action('Запит на видалення прийнято.', async (data: FormData) => {
              await accountApi.requestDeletion(value(data, 'current_password'))
            })}>
            {currentPassword}
          </AccountForm>

          <AccountForm title="Підтвердження видалення акаунта" submit="Видалити акаунт" busy={busy}
            onSubmit={action('Акаунт видалено.', async (data: FormData) => {
              await accountApi.confirmDeletion(value(data, 'current_password'), value(data, 'code'))
              setProfile(null)
            })}>
            {currentPassword}
            {codeField}
          </AccountForm>
        </>
      ) : (
        <>
          <AccountForm title="Вхід" submit="Увійти" busy={busy}
            onSubmit={action('Ви увійшли в акаунт.', async (data: FormData) => {
              const loginEmail = value(data, 'email')
              await accountApi.login({ email: loginEmail, password: value(data, 'password') })
              setEmail(loginEmail)
              setProfile(await accountApi.getProfile())
            })}>
            {emailField}
            <Field name="password" label="Пароль" type="password" autoComplete="current-password" />
          </AccountForm>

          <AccountForm title="Реєстрація" submit="Зареєструватися" busy={busy}
            onSubmit={action('Реєстрацію прийнято. Введіть код підтвердження.', async (data: FormData) => {
              const user = await accountApi.register({
                email: value(data, 'email'),
                username: value(data, 'username'),
                password: value(data, 'password'),
                ...nameFields(data),
              })
              setEmail(user.email)
            })}>
            {emailField}
            <Field name="username" label="Логін" autoComplete="username" />
            <Field name="password" label="Пароль" type="password" autoComplete="new-password" />
            <Field name="first_name" label="Ім’я" autoComplete="given-name" required={false} />
            <Field name="last_name" label="Прізвище" autoComplete="family-name" required={false} />
          </AccountForm>

          <AccountForm title="Повторне надсилання коду реєстрації" submit="Запросити новий код" busy={busy}
            onSubmit={action(requestedCode, async (data: FormData) => {
              const target = value(data, 'email')
              await accountApi.resendRegistration(target)
              setEmail(target)
            })}>
            {emailField}
          </AccountForm>

          <AccountForm title="Підтвердження реєстрації" submit="Підтвердити" busy={busy}
            onSubmit={action('Email підтверджено. Тепер можна увійти.', async (data: FormData) => {
              const target = value(data, 'email')
              await accountApi.confirmRegistration({ email: target, code: value(data, 'code') })
              setEmail(target)
            })}>
            {emailField}
            {codeField}
          </AccountForm>

          <AccountForm title="Запит на скидання пароля" submit="Запросити код" busy={busy}
            onSubmit={action(requestedCode, async (data: FormData) => {
              const target = value(data, 'email')
              await accountApi.requestPasswordReset(target)
              setEmail(target)
            })}>
            {emailField}
          </AccountForm>

          <AccountForm title="Підтвердження скидання пароля" submit="Встановити новий пароль" busy={busy}
            onSubmit={action('Пароль скинуто. Увійдіть з новим паролем.', async (data: FormData) => {
              const target = value(data, 'email')
              await accountApi.confirmPasswordReset({
                email: target,
                code: value(data, 'code'),
                new_password: value(data, 'new_password'),
              })
              setEmail(target)
            })}>
            {emailField}
            {codeField}
            {newPassword}
          </AccountForm>
        </>
      )}
    </main>
  )
}
