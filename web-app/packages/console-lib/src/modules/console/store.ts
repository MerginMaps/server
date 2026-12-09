// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import {
  errorUtils,
  htmlUtils,
  PaginatedUsersParams,
  SortingOptions,
  useFormStore,
  useNotificationStore,
  UserResponse
} from '@mergin/lib'
import axios from 'axios'
import FileSaver from 'file-saver'
import { defineStore, getActivePinia } from 'pinia'
import Cookies from 'universal-cookie'

import { ConsoleRoutes } from './routes'

import type { ConsolePermission } from '@/modules/session/types'

import { ConsoleApi } from '@/modules/console/consoleApi'
import {
  ConsoleConfig,
  ConsoleProjectListItem,
  CreateUserData,
  LatestServerVersionResponse,
  PaginatedConsoleProjectsParams,
  ServerUsageResponse,
  UpdateUserPayload,
  UsersResponse
} from '@/modules/console/types'

export interface ConsoleState {
  loading: boolean
  /** Console settings (`GET /console/config`) */
  config: ConsoleConfig | null
  users: {
    items: UserResponse[]
    count: number
  }
  projects: {
    items: ConsoleProjectListItem[]
    count: number
    loading: boolean
  }
  user?: UserResponse
  checkForUpdates?: boolean
  isServerConfigHidden: boolean
  latestServerVersion?: LatestServerVersionResponse
  usage: ServerUsageResponse
  /** Project detail */
  project?: ConsoleProjectListItem | null
}

const cookies = new Cookies()
const COOKIES_HIDE_SERVER_CONFIGURED_BANNER = 'hideServerConfiguredBanner'

/** Console data: users, projects, server settings, usage and updates */
export const useConsoleStore = defineStore('consoleModule', {
  state: (): ConsoleState => ({
    loading: false,
    config: null,
    users: {
      items: [],
      count: 0
    },
    projects: {
      items: [],
      count: 0,
      loading: false
    },
    user: null,
    checkForUpdates: undefined,
    isServerConfigHidden: false,
    latestServerVersion: undefined,
    usage: undefined,
    project: undefined
  }),
  getters: {
    /** Running server version, e.g. `2026.12.0` */
    version: (state) =>
      state.config?.major != null
        ? [state.config.major, state.config.minor, state.config.fix]
            .filter((part) => part != null)
            .join('.')
        : undefined,

    displayUpdateAvailable: (state) => {
      if (!state.checkForUpdates) {
        return false
      }

      const config = state.config

      if (!state.latestServerVersion || !config) {
        return false
      }

      const { major, minor, fix } = state.latestServerVersion

      if (
        (config.major || config.major === 0) &&
        (config.minor || config.minor === 0)
      ) {
        if (major > config.major) {
          return true
        } else if (major === config.major) {
          if (minor > config.minor) {
            return true
          } else if (minor === config.minor) {
            if (fix > config.fix) {
              return true
            }
          }
        }
      }

      return false
    }
  },
  actions: {
    setLoading(value) {
      this.loading = value
    },
    setUsers(data: UsersResponse) {
      this.users = data
    },
    setCheckForUpdates(value) {
      this.checkForUpdates = value
    },
    setIsServerConfigHidden(value: boolean) {
      this.isServerConfigHidden = value
    },

    /** Loads console settings, called on console init before app is mounted */
    async fetchConfig() {
      const response = await ConsoleApi.getConfig()
      this.config = response.data
    },

    async fetchUsers(payload: {
      params: PaginatedUsersParams
      signal?: AbortSignal
    }) {
      const notificationStore = useNotificationStore()

      this.setLoading(true)
      try {
        const response = await ConsoleApi.fetchUsers(
          payload.params,
          payload.signal
        )
        this.setUsers(response.data)
      } catch (e) {
        if (!axios.isCancel(e)) {
          notificationStore.error({ text: errorUtils.getErrorMessage(e) })
        }
      } finally {
        this.setLoading(false)
      }
    },
    /**
     * Creates user account, server errors are shown by form store (field errors / notification).
     * Returns true when account was created.
     */
    async createUser(payload: { data: CreateUserData; componentId: string }) {
      const formStore = useFormStore()
      const notificationStore = useNotificationStore()

      try {
        await ConsoleApi.createUser(payload.data)
        notificationStore.show({ text: 'User created' })
        return true
      } catch (error) {
        await formStore.handleError({
          componentId: payload.componentId,
          error,
          generalMessage: errorUtils.getErrorMessage(
            error,
            'Failed to create user'
          )
        })
        return false
      }
    },

    async fetchUserByName(payload) {
      const notificationStore = useNotificationStore()

      htmlUtils.waitCursor(true)
      try {
        const response = await ConsoleApi.fetchUserByName(payload.username)
        this.user = response.data
      } catch {
        await notificationStore.error({ text: 'Failed to fetch user profile' })
      } finally {
        htmlUtils.waitCursor(false)
      }
    },

    async deleteUser(payload) {
      const notificationStore = useNotificationStore()

      htmlUtils.waitCursor(true)
      try {
        await ConsoleApi.deleteUser(payload.username)
        await getActivePinia().router.push({ name: ConsoleRoutes.ACCOUNTS })
      } catch (err) {
        await notificationStore.error({
          text: errorUtils.getErrorMessage(err, 'Unable to close account')
        })
      } finally {
        htmlUtils.waitCursor(false)
      }
    },

    async updateUser(payload: UpdateUserPayload) {
      const notificationStore = useNotificationStore()

      htmlUtils.waitCursor(true)
      try {
        const response = await ConsoleApi.updateUser(
          payload.username,
          payload.data
        )
        if (this.user?.id === response.data?.id) {
          // update stored user detail data
          this.user = response.data
        }
      } catch (err) {
        await notificationStore.error({
          text: errorUtils.getErrorMessage(
            err,
            'Unable to permanently remove account'
          )
        })
      } finally {
        htmlUtils.waitCursor(false)
      }
    },

    /** Grant, change (permission) or revoke (null) console permission of user */
    async updateConsolePermission(payload: {
      username: string
      permission: ConsolePermission | null
    }) {
      const notificationStore = useNotificationStore()

      htmlUtils.waitCursor(true)
      try {
        if (payload.permission) {
          const response = await ConsoleApi.setConsolePermission(
            payload.username,
            payload.permission
          )
          this.user = response.data
        } else {
          await ConsoleApi.removeConsolePermission(payload.username)
          if (this.user?.username === payload.username) {
            this.user = { ...this.user, console_permission: null }
          }
        }
      } catch (err) {
        await notificationStore.error({
          text: errorUtils.getErrorMessage(
            err,
            'Unable to change console access'
          )
        })
      } finally {
        htmlUtils.waitCursor(false)
      }
    },

    async getLatestServerVersion() {
      const notificationStore = useNotificationStore()
      try {
        const response = await ConsoleApi.getLatestServerVersion()
        this.latestServerVersion = response.data
      } catch (e) {
        notificationStore.error({ text: errorUtils.getErrorMessage(e) })
      }
    },

    async checkVersions() {
      try {
        await this.getCheckUpdateFromCookies()
        if (!this.checkForUpdates) return

        await this.getLatestServerVersion()
      } catch (e) {
        console.error(e)
      }
    },

    async getCheckUpdateFromCookies() {
      // doNotParse keeps raw 'true' / 'false' strings (universal-cookie >= 7 parses JSON by default)
      const currentCheckForUpdatesCookie = cookies.get('checkUpdates', {
        doNotParse: true
      })
      await this.setCheckUpdatesToCookies({
        value:
          currentCheckForUpdatesCookie === undefined
            ? true
            : currentCheckForUpdatesCookie === 'true'
      })
    },

    async setCheckUpdatesToCookies(payload) {
      const expires = new Date()
      // cookies expire in one year
      expires.setFullYear(expires.getFullYear() + 1)
      cookies.set('checkUpdates', payload.value, { expires })
      this.setCheckForUpdates(payload.value)
    },

    async getServerConfiguredCookies() {
      const currentHideServerConfiguredBannerCookie = cookies.get(
        COOKIES_HIDE_SERVER_CONFIGURED_BANNER,
        { doNotParse: true }
      )
      if (currentHideServerConfiguredBannerCookie === 'true') {
        this.setIsServerConfigHidden(true)
      }
    },

    async setServerConfiguredCookies() {
      cookies.set(COOKIES_HIDE_SERVER_CONFIGURED_BANNER, true)
      this.setIsServerConfigHidden(true)
    },

    async removeServerConfiguredCookies() {
      cookies.remove(COOKIES_HIDE_SERVER_CONFIGURED_BANNER)
    },

    async getProjects(payload: {
      params: SortingOptions & Pick<PaginatedConsoleProjectsParams, 'like'>
      signal?: AbortSignal
    }) {
      const notificationStore = useNotificationStore()

      try {
        this.projects.loading = true
        const params: PaginatedConsoleProjectsParams = {
          page: payload.params.page,
          per_page: payload.params.itemsPerPage,
          order_params: `${payload.params.sortBy[0]} ${
            payload.params.sortDesc[0] ? 'DESC' : 'ASC'
          }`
        }
        if (payload.params.like) {
          params.like = payload.params.like.trim()
        }

        const response = await ConsoleApi.getProjects(params, payload.signal)
        this.projects.items = response.data.items
        this.projects.count = response.data.count
      } catch (e) {
        if (!axios.isCancel(e)) {
          notificationStore.error({
            text: 'Failed to fetch projects'
          })
        }
      } finally {
        this.projects.loading = false
      }
    },

    async fetchProject(payload: { projectId: string }) {
      const notificationStore = useNotificationStore()

      this.project = null
      try {
        const response = await ConsoleApi.getProject(payload.projectId)
        this.project = response.data
      } catch (e) {
        notificationStore.error({
          text: errorUtils.getErrorMessage(e, 'Failed to fetch project')
        })
      }
    },

    async restoreProject(payload: { projectId: string }) {
      const notificationStore = useNotificationStore()

      try {
        this.projects.loading = true
        await ConsoleApi.restoreProject(payload.projectId)
      } catch {
        notificationStore.error({
          text: 'Failed to restore project'
        })
      } finally {
        this.projects.loading = false
      }
    },

    async deleteProject(payload: { projectId: string }) {
      const notificationStore = useNotificationStore()

      try {
        await ConsoleApi.deleteProject(payload.projectId)
        await getActivePinia().router.push({ name: ConsoleRoutes.PROJECTS })
        notificationStore.show({
          text: 'Project removed successfully'
        })
      } catch {
        notificationStore.error({
          text: 'Unable to remove project'
        })
      }
    },

    async getServerUsage() {
      const notificationStore = useNotificationStore()
      try {
        const response = await ConsoleApi.getServerUsage()
        this.usage = response.data
      } catch (e) {
        notificationStore.error({ text: errorUtils.getErrorMessage(e) })
      }
    },

    async downloadReport(payload: { from: Date; to: Date }) {
      const notificationStore = useNotificationStore()

      try {
        const { from, to } = payload
        const url = ConsoleApi.contructDownloadStatisticsUrl()
        const date = new Date()
        // we need to sanitize hours from custom range in Calendar picker, because it's 00:00:00 by default. If you convert it to UTC -> it could be previous day, which is not what you selected.
        from.setHours(date.getHours(), date.getMinutes(), date.getSeconds())
        to.setHours(date.getHours(), date.getMinutes(), date.getSeconds())
        // toISOString converts date to iso format and UTC zone
        const date_from = payload.from.toISOString().split('T')[0]
        const date_to = payload.to.toISOString().split('T')[0]
        const resp = await ConsoleApi.downloadStatistics(url, {
          date_from,
          date_to
        })
        const fileName =
          resp.headers['content-disposition'].split('filename=')[1]
        const extension = fileName.split('.')[1]
        FileSaver.saveAs(
          resp.data,
          `usage-report-${date.toISOString().split('T')[0]}.${extension}`
        )
      } catch (e) {
        // parse error details from blob
        if (axios.isAxiosError(e)) {
          let resp
          const blob = new Blob([e.response.data], { type: 'text/plain' })
          blob.text().then((text) => {
            resp = JSON.parse(text)
            notificationStore.error({ text: resp.detail })
          })
        }
      }
    }
  }
})
