// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import {
  ConfigResponse,
  ConsolePermission,
  errorUtils,
  htmlUtils,
  LoginPayload,
  PaginatedUsersParams,
  SortingOptions,
  initCsrfToken,
  useFormStore,
  useInstanceStore,
  useNotificationStore,
  UserResponse,
  useUserStore
} from '@mergin/lib'
import axios from 'axios'
import FileSaver from 'file-saver'
import { defineStore, getActivePinia } from 'pinia'
import Cookies from 'universal-cookie'

import { AdminRoutes } from './routes'

import { AdminApi } from '@/modules/admin/adminApi'
import {
  AdminProjectListItem,
  ConsoleConfigResponse,
  LatestServerVersionResponse,
  PaginatedAdminProjectsParams,
  PaginatedAdminProjectsResponse,
  ServerUsageResponse,
  UpdateUserPayload,
  UsersResponse
} from '@/modules/admin/types'

export interface AdminState {
  loading: boolean
  users: {
    items: UserResponse[]
    count: number
  }
  projects: {
    items: PaginatedAdminProjectsResponse[]
    count: number
    loading: boolean
  }
  user?: UserResponse
  checkForUpdates?: boolean
  isServerConfigHidden: boolean
  latestServerVersion?: LatestServerVersionResponse
  usage: ServerUsageResponse
  consoleConfig?: ConsoleConfigResponse
  /** signed-in console user, source of console permission */
  consoleUser?: UserResponse | null
  /** project detail */
  project?: AdminProjectListItem | null
}

const cookies = new Cookies()
const COOKIES_HIDE_SERVER_CONFIGURED_BANNER = 'hideServerConfiguredBanner'

export const useAdminStore = defineStore('adminModule', {
  state: (): AdminState => ({
    loading: false,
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
    consoleConfig: undefined,
    consoleUser: undefined,
    project: undefined
  }),
  getters: {
    /** Signed-in user can make changes in console */
    canWriteConsole: (state): boolean =>
      state.consoleUser?.console_permission === 'write',
    displayUpdateAvailable: (state) => {
      if (!state.checkForUpdates) {
        return false
      }

      const instanceStore = useInstanceStore()
      const config = instanceStore.configData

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

    async fetchUsers(payload: {
      params: PaginatedUsersParams
      signal?: AbortSignal
    }) {
      const notificationStore = useNotificationStore()

      this.setLoading(true)
      try {
        const response = await AdminApi.fetchUsers(payload.params, payload.signal)
        this.setUsers(response.data)
      } catch (e) {
        if (!axios.isCancel(e)) {
          notificationStore.error({ text: errorUtils.getErrorMessage(e) })
        }
      } finally {
        this.setLoading(false)
      }
    },
    async fetchUserByName(payload) {
      const notificationStore = useNotificationStore()

      htmlUtils.waitCursor(true)
      try {
        const response = await AdminApi.fetchUserByName(payload.username)
        this.user = response.data
      } catch (e) {
        await notificationStore.error({ text: 'Failed to fetch user profile' })
      } finally {
        htmlUtils.waitCursor(false)
      }
    },

    async deleteUser(payload) {
      const notificationStore = useNotificationStore()

      htmlUtils.waitCursor(true)
      try {
        await AdminApi.deleteUser(payload.username)
        await getActivePinia().router.push({ name: AdminRoutes.ACCOUNTS })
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
        const response = await AdminApi.updateUser(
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

    /**
     * Initialize admin app with console API only: CSRF token, settings (incl. maintenance state) and signed-in user.
     * Shared instance and user stores are filled from console data, so shared components work as in main app.
     */
    async initConsole() {
      const instanceStore = useInstanceStore()
      const notificationStore = useNotificationStore()
      try {
        const [csrf, config] = await Promise.all([
          AdminApi.fetchCsrf(),
          AdminApi.fetchConsoleConfig()
        ])
        initCsrfToken(csrf)
        instanceStore.setPingData({ maintenance: config.data.maintenance })
        // console config has the instance settings shared components use (version, docs url, ...)
        instanceStore.setConfigData(config.data as unknown as ConfigResponse)
        this.consoleConfig = config.data
      } catch {
        notificationStore.error({ text: 'Failed to init application.' })
      }
      await this.fetchConsoleUser()
    },

    /** Set signed-in console user, or null, also as signed-in user of shared stores */
    setConsoleUser(user: UserResponse | null) {
      const instanceStore = useInstanceStore()
      const userStore = useUserStore()
      this.consoleUser = user
      instanceStore.setInitData({ authenticated: !!user, app_read: !!user })
      userStore.updateLoggedUser({
        loggedUser: user
          ? {
              id: user.id,
              username: user.username,
              email: user.email,
              verified_email: user.verified_email,
              first_name: user.profile?.first_name,
              last_name: user.profile?.last_name,
              name: user.profile?.name,
              receive_notifications: user.profile?.receive_notifications,
              registration_date: user.registration_date
            }
          : null
      })
    },

    /** Load signed-in console user, it is set to null if user cannot access console */
    async fetchConsoleUser() {
      try {
        const response = await AdminApi.fetchConsoleUser()
        this.setConsoleUser(response.data)
      } catch {
        this.setConsoleUser(null)
      }
      return this.consoleUser
    },

    /** Sign out from console (and main app, as they share session) */
    async logout() {
      await AdminApi.logout()
      this.setConsoleUser(null)
    },

    async fetchConsoleConfig() {
      const notificationStore = useNotificationStore()
      try {
        const response = await AdminApi.fetchConsoleConfig()
        this.consoleConfig = response.data
      } catch (e) {
        notificationStore.error({ text: errorUtils.getErrorMessage(e) })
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
          const response = await AdminApi.setConsolePermission(
            payload.username,
            payload.permission
          )
          this.user = response.data
        } else {
          await AdminApi.removeConsolePermission(payload.username)
          if (this.user?.username === payload.username) {
            this.user = { ...this.user, console_permission: null }
          }
        }
      } catch (err) {
        await notificationStore.error({
          text: errorUtils.getErrorMessage(
            err,
            'Unable to change admin panel access'
          )
        })
      } finally {
        htmlUtils.waitCursor(false)
      }
    },

    async adminLogin(payload: LoginPayload) {
      const formStore = useFormStore()

      try {
        const response = await AdminApi.login(payload.data)
        this.setConsoleUser(response.data)
      } catch (error) {
        await formStore.handleError({
          componentId: payload.componentId,
          error,
          generalMessage: 'Failed to login'
        })
      }
    },

    async getLatestServerVersion() {
      const notificationStore = useNotificationStore()
      try {
        const response = await AdminApi.getLatestServerVersion()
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
      params: SortingOptions & Pick<PaginatedAdminProjectsParams, 'like'>
      signal?: AbortSignal
    }) {
      const notificationStore = useNotificationStore()

      try {
        this.projects.loading = true
        const params: PaginatedAdminProjectsParams = {
          page: payload.params.page,
          per_page: payload.params.itemsPerPage,
          order_params: `${payload.params.sortBy[0]} ${
            payload.params.sortDesc[0] ? 'DESC' : 'ASC'
          }`
        }
        if (payload.params.like) {
          params.like = payload.params.like.trim()
        }

        const response = await AdminApi.getProjects(params, payload.signal)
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
        const response = await AdminApi.getProject(payload.projectId)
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
        await AdminApi.restoreProject(payload.projectId)
      } catch (e) {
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
        await AdminApi.deleteProject(payload.projectId)
        await getActivePinia().router.push({ name: AdminRoutes.PROJECTS })
        notificationStore.show({
          text: 'Project removed successfully'
        })
      } catch (e) {
        notificationStore.error({
          text: 'Unable to remove project'
        })
      }
    },

    async getServerUsage() {
      const notificationStore = useNotificationStore()
      try {
        const response = await AdminApi.getServerUsage()
        this.usage = response.data
      } catch (e) {
        notificationStore.error({ text: errorUtils.getErrorMessage(e) })
      }
    },

    async downloadReport(payload: { from: Date; to: Date }) {
      const notificationStore = useNotificationStore()

      try {
        const { from, to } = payload
        const url = AdminApi.contructDownloadStatisticsUrl()
        const date = new Date()
        // we need to sanitize hours from custom range in Calendar picker, because it's 00:00:00 by default. If you convert it to UTC -> it could be previous day, which is not what you selected.
        from.setHours(date.getHours(), date.getMinutes(), date.getSeconds())
        to.setHours(date.getHours(), date.getMinutes(), date.getSeconds())
        // toISOString converts date to iso format and UTC zone
        const date_from = payload.from.toISOString().split('T')[0]
        const date_to = payload.to.toISOString().split('T')[0]
        const resp = await AdminApi.downloadStatistics(url, {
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
