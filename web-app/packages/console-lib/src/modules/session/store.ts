// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import { initCsrfToken, useFormStore } from '@mergin/lib'
import axios from 'axios'
import { defineStore } from 'pinia'

import { SessionApi } from './sessionApi'

import type { ConsoleLoginData, ConsoleUser } from './types'

import { useConsoleStore } from '@/modules/console/store'

export interface SessionState {
  /** Signed-in console user, null when signed out */
  user: ConsoleUser | null
}

/** Console session: CSRF token and signed-in user */
export const useSessionStore = defineStore('consoleSession', {
  state: (): SessionState => ({
    user: null
  }),

  getters: {
    isLoggedIn: (state) => !!state.user,
    canWrite: (state) => state.user?.console_permission === 'write',
    userFullName: (state) => state.user?.profile?.name || state.user?.username
  },

  actions: {
    setUser(user: ConsoleUser | null) {
      this.user = user
    },

    /** Loads CSRF token, settings and signed-in user (if any), before app is mounted */
    async init() {
      const [csrf] = await Promise.all([
        SessionApi.getCsrf(),
        useConsoleStore().fetchConfig()
      ])
      initCsrfToken(csrf)
      await this.fetchProfile()
    },

    /** Signed-in user, 401 / 403 (signed out / no console access) means no user */
    async fetchProfile() {
      try {
        const response = await SessionApi.getProfile()
        this.setUser(response.data)
      } catch (error) {
        if (!axios.isAxiosError(error) || error.response?.status >= 500) {
          throw error
        }
        this.setUser(null)
      }
    },

    /** Signs in, errors are shown by form store (field errors / notification) */
    async login(payload: { data: ConsoleLoginData; componentId: string }) {
      const formStore = useFormStore()
      try {
        const response = await SessionApi.login(payload.data)
        this.setUser(response.data)
      } catch (error) {
        await formStore.handleError({
          componentId: payload.componentId,
          error,
          generalMessage: 'Failed to sign in'
        })
      }
    },

    async logout() {
      try {
        await SessionApi.logout()
      } finally {
        this.setUser(null)
      }
    }
  }
})
