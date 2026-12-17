import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { UserProfile } from '../services/amlApi'

interface SessionState {
  user: UserProfile | null
  setUser: (user: UserProfile | null) => void
  clear: () => void
}

export const useSessionStore = create<SessionState>()(
  persist(
    (set) => ({
      user: null,
      setUser: (user) => set({ user }),
      clear: () => set({ user: null }),
    }),
    { name: 'aml-session' },
  ),
)
