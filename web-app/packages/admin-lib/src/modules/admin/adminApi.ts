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
    return AdminModule.httpService.post('/console/login', data)
  },

  logout: (): Promise<AxiosResponse<void>> => {
    return AdminModule.httpService.post('/console/logout')
  },

  /** Signed-in console user with console permission (401 / 403 without console access) */
  fetchConsoleUser: (): Promise<AxiosResponse<UserResponse>> => {
    return AdminModule.httpService.get('/console/profile')
  },

  /** CSRF token for console requests changing data, also returned in X-CSRF-Token header */
  fetchCsrf(): Promise<AxiosResponse<{ csrf: string }>> {
    return AdminModule.httpService.get('/console/csrf')
  },

  /** Console settings, available without signing in */
  fetchConsoleConfig(): Promise<AxiosResponse<ConsoleConfigResponse>> {
    return AdminModule.httpService.get('/console/config')
  },

  async setConsolePermission(
    username: string,
    permission: ConsolePermission
  ): Promise<AxiosResponse<UserResponse>> {
    return AdminModule.httpService.put(
      `/console/users/${username}/console-permission`,
      { permission }
    )
  },

  async removeConsolePermission(
    username: string
  ): Promise<AxiosResponse<void>> {
    return AdminModule.httpService.delete(
      `/console/users/${username}/console-permission`
    )
  },

  async fetchUsers(
    params: PaginatedUsersParams,
    signal?: AbortSignal
  ): Promise<AxiosResponse<UsersResponse>> {
    return AdminModule.httpService.get(`/console/users`, { params, signal })
  },

  async fetchUserByName(
    username: string
  ): Promise<AxiosResponse<UserResponse>> {
    return AdminModule.httpService?.get(`/console/users/${username}`)
  },

  async deleteUser(username: number): Promise<AxiosResponse<void>> {
    return AdminModule.httpService.delete(
      `/console/users/${username}` /*, {
      ...(withRetry ? getDefaultRetryOptions() : {})
    } */
    )
  },

  async updateUser(
    username: string,
    data: UpdateUserData
  ): Promise<AxiosResponse<UserResponse>> {
    return AdminModule.httpService.patch(
      `/console/users/${username}`,
      data /*,
      {
        ...(withRetry ? getDefaultRetryOptions() : {})
      } */
    )
  },

  async getLatestServerVersion(): Promise<
    AxiosResponse<LatestServerVersionResponse>
  > {
    return AdminModule.httpService.get('/console/latest-version')
  },

  async createUser(
    data: CreateUserData
  ): Promise<AxiosResponse<UserProfileResponse>> {
    return AdminModule.httpService.post(`/console/users`, data)
  },

  async getProject(id: string): Promise<AxiosResponse<AdminProjectListItem>> {
    return AdminModule.httpService.get(`/console/projects/${id}`)
  },

  async getProjects(
    params: PaginatedAdminProjectsParams,
    signal?: AbortSignal
  ): Promise<AxiosResponse<PaginatedAdminProjectsResponse>> {
    return AdminModule.httpService.get('/console/projects', { params, signal })
  },

  /**
   * Permanently delete project
   * @param id project id
   * @return Result promise
   */
  async deleteProject(id: string): Promise<AxiosResponse<void>> {
    return await AdminModule.httpService.delete(`/console/projects/${id}`)
  },

  /**
   * Restore removed project
   * @param id (String) removed project id
   * @return Result promise
   */
  async restoreProject(id: string): Promise<AxiosResponse<void>> {
    return await AdminModule.httpService.post(
      `/console/projects/${id}/restore`,
      null
    )
  },

  async getServerUsage(): Promise<AxiosResponse<ServerUsageResponse>> {
    return AdminModule.httpService.get('/console/usage')
  },

  /**
   * Create url for csv file with server statistics
   */
  contructDownloadStatisticsUrl(): string {
    return AdminModule.httpService.absUrl('/console/reports')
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
