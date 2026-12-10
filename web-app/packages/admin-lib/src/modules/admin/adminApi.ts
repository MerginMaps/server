// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import {
  ConsolePermission,
  LoginData,
  PaginatedUsersParams,
  UserProfileResponse,
  UserResponse /*, getDefaultRetryOptions */
} from '@mergin/lib'
import { AxiosResponse } from 'axios'

import { AdminModule } from '@/modules/admin/module'
import {
  UpdateUserData,
  UsersResponse,
  LatestServerVersionResponse,
  CreateUserData,
  PaginatedAdminProjectsResponse,
  PaginatedAdminProjectsParams,
  ServerUsageResponse,
  DownloadReportParams,
  ConsoleConfigResponse,
  AdminProjectListItem
} from '@/modules/admin/types'

export const AdminApi = {
  login: (data: LoginData): Promise<AxiosResponse<UserResponse>> => {
    return AdminModule.httpService.post('/api/login', data)
  },

  logout: (): Promise<AxiosResponse<void>> => {
    return AdminModule.httpService.post('/api/logout')
  },

  /** Signed-in console user with console permission (401 / 403 without console access) */
  fetchConsoleUser: (): Promise<AxiosResponse<UserResponse>> => {
    return AdminModule.httpService.get('/api/profile')
  },

  /** CSRF token for console requests changing data, also returned in X-CSRF-Token header */
  fetchCsrf(): Promise<AxiosResponse<{ csrf: string }>> {
    return AdminModule.httpService.get('/api/csrf')
  },

  /** Console settings, available without signing in */
  fetchConsoleConfig(): Promise<AxiosResponse<ConsoleConfigResponse>> {
    return AdminModule.httpService.get('/api/config')
  },

  async setConsolePermission(
    username: string,
    permission: ConsolePermission
  ): Promise<AxiosResponse<UserResponse>> {
    return AdminModule.httpService.put(
      `/api/users/${username}/console-permission`,
      { permission }
    )
  },

  async removeConsolePermission(
    username: string
  ): Promise<AxiosResponse<void>> {
    return AdminModule.httpService.delete(
      `/api/users/${username}/console-permission`
    )
  },

  async fetchUsers(
    params: PaginatedUsersParams,
    signal?: AbortSignal
  ): Promise<AxiosResponse<UsersResponse>> {
    return AdminModule.httpService.get(`/api/users`, { params, signal })
  },

  async fetchUserByName(
    username: string
  ): Promise<AxiosResponse<UserResponse>> {
    return AdminModule.httpService?.get(`/api/users/${username}`)
  },

  async deleteUser(username: number): Promise<AxiosResponse<void>> {
    return AdminModule.httpService.delete(
      `/api/users/${username}` /*, {
      ...(withRetry ? getDefaultRetryOptions() : {})
    } */
    )
  },

  async updateUser(
    username: string,
    data: UpdateUserData
  ): Promise<AxiosResponse<UserResponse>> {
    return AdminModule.httpService.patch(
      `/api/users/${username}`,
      data /*,
      {
        ...(withRetry ? getDefaultRetryOptions() : {})
      } */
    )
  },

  async getLatestServerVersion(): Promise<
    AxiosResponse<LatestServerVersionResponse>
  > {
    return AdminModule.httpService.get('/api/latest-version')
  },

  async createUser(
    data: CreateUserData
  ): Promise<AxiosResponse<UserProfileResponse>> {
    return AdminModule.httpService.post(`/api/users`, data)
  },

  async getProject(id: string): Promise<AxiosResponse<AdminProjectListItem>> {
    return AdminModule.httpService.get(`/api/projects/${id}`)
  },

  async getProjects(
    params: PaginatedAdminProjectsParams,
    signal?: AbortSignal
  ): Promise<AxiosResponse<PaginatedAdminProjectsResponse>> {
    return AdminModule.httpService.get('/api/projects', {
      params,
      signal
    })
  },

  /**
   * Permanently delete project
   * @param id project id
   * @return Result promise
   */
  async deleteProject(id: string): Promise<AxiosResponse<void>> {
    return await AdminModule.httpService.delete(`/api/projects/${id}`)
  },

  /**
   * Restore removed project
   * @param id (String) removed project id
   * @return Result promise
   */
  async restoreProject(id: string): Promise<AxiosResponse<void>> {
    return await AdminModule.httpService.post(
      `/api/projects/${id}/restore`,
      null
    )
  },

  async getServerUsage(): Promise<AxiosResponse<ServerUsageResponse>> {
    return AdminModule.httpService.get('/api/usage')
  },

  /**
   * Create url for csv file with server statistics
   */
  contructDownloadStatisticsUrl(): string {
    return AdminModule.httpService.absUrl('/api/reports')
  },

  async downloadStatistics(
    url: string,
    params: DownloadReportParams
  ): Promise<AxiosResponse<Blob>> {
    return AdminModule.httpService.get(url, {
      responseType: 'blob',
      params
    })
  }
}
