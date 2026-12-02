import { useEffect, useState } from 'react'
import { accountApi, isSessionEnded, type Profile } from './account-api'

export function useSession() {
  const [profile, setProfile] = useState<Profile | null>(null)
  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading')
  useEffect(() => {
    if (status !== 'loading') return
    let active = true
    void Promise.resolve().then(async () => {
      if (!active) return
      try {
        const user = await accountApi.getProfile()
        if (active) setProfile(user)
      } catch (error) {
        if (!isSessionEnded(error)) {
          if (active) setStatus('error')
          return
        }
      }
      if (active) setStatus('ready')
    })
    return () => { active = false }
  }, [status])
  return { profile, setProfile, status, retry: () => setStatus('loading') }
}
