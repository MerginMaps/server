// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import {
  PaginatedUsersParams,
  UserProfileResponse,
  UserResponse /*, getDefaultRetryOptions */
} from '@mergin/lib'
import { AxiosResponse } from 'axios'

import type { ConsolePermission } from '@/modules/session/types'

import { ConsoleModule } from '@/modules/console/module'
import {
  ConsoleConfig,
  ConsoleProjectListItem,
  CreateUserData,
  DownloadReportParams,
  LatestServerVersionResponse,
  PaginatedConsoleProjectsParams,
  PaginatedConsoleProjectsResponse,
  ServerUsageResponse,
  UpdateUserData,
  UsersResponse
} from '@/modules/console/types'

/** Console endpoints, served by the standalone console backend (session endpoints are in SessionApi) */
export const ConsoleApi = {
  /** Console settings, available without signing in */
  async getConfig(): Promise<AxiosResponse<ConsoleConfig>> {
    return ConsoleModule.httpService.get('/api/config')
  },

  async setConsolePermission(
    username: string,
    permission: ConsolePermission
  ): Promise<AxiosResponse<UserResponse>> {
    return ConsoleModule.httpService.put(
      `/api/users/${username}/console-permission`,
      { permission }
    )
  },

  async removeConsolePermission(
    username: string
  ): Promise<AxiosResponse<void>> {
    return ConsoleModule.httpService.delete(
      `/api/users/${username}/console-permission`
    )
  },

  async fetchUsers(
    params: PaginatedUsersParams,
    signal?: AbortSignal
  ): Promise<AxiosResponse<UsersResponse>> {
    return ConsoleModule.httpService.get(`/api/users`, { params, signal })
  },

  async fetchUserByName(
    username: string
  ): Promise<AxiosResponse<UserResponse>> {
    return ConsoleModule.httpService.get(`/api/users/${username}`)
  },

  async deleteUser(username: string): Promise<AxiosResponse<void>> {
    return ConsoleModule.httpService.delete(`/api/users/${username}`)
  },

  async updateUser(
    username: string,
    data: UpdateUserData
  ): Promise<AxiosResponse<UserResponse>> {
    return ConsoleModule.httpService.patch(`/api/users/${username}`, data)
  },

  async getLatestServerVersion(): Promise<
    AxiosResponse<LatestServerVersionResponse>
  > {
    return ConsoleModule.httpService.get('/api/latest-version')
  },

  async createUser(
    data: CreateUserData
  ): Promise<AxiosResponse<UserProfileResponse>> {
    return ConsoleModule.httpService.post(`/api/users`, data)
  },

  async getProject(id: string): Promise<AxiosResponse<ConsoleProjectListItem>> {
    return ConsoleModule.httpService.get(`/api/projects/${id}`)
  },

  async getProjects(
    params: PaginatedConsoleProjectsParams,
    signal?: AbortSignal
  ): Promise<AxiosResponse<PaginatedConsoleProjectsResponse>> {
    return ConsoleModule.httpService.get('/api/projects', {
      params,
      signal
    })
  },

  /** Permanently delete project */
  async deleteProject(id: string): Promise<AxiosResponse<void>> {
    return ConsoleModule.httpService.delete(`/api/projects/${id}`)
  },

  /** Restore removed project */
  async restoreProject(id: string): Promise<AxiosResponse<void>> {
    return ConsoleModule.httpService.post(`/api/projects/${id}/restore`, null)
  },

  async getServerUsage(): Promise<AxiosResponse<ServerUsageResponse>> {
    return ConsoleModule.httpService.get('/api/usage')
  },

  /** Url of file with server statistics */
  contructDownloadStatisticsUrl(): string {
    return '/api/reports'
  },

  async downloadStatistics(
    url: string,
    params: DownloadReportParams
  ): Promise<AxiosResponse<Blob>> {
    return ConsoleModule.httpService.get(url, {
      responseType: 'blob',
      params
    })
  }
}
