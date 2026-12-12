// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

/* eslint-disable camelcase */
import {
  PaginatedRequestParams,
  PaginatedResponse,
  PaginatedResponseDefaults,
  Project,
  ProjectListItem,
  UserResponse
} from '@mergin/lib'

export interface UsersParams extends PaginatedRequestParams {
  username?: string
}

export type UsersResponse = PaginatedResponse<UserResponse>

export interface UpdateUserData {
  active?: boolean
}

/** Settings from console API, only those used by admin apps (editions add their own keys) */
export interface ConsoleConfigResponse {
  /** console users can change console permissions of other users */
  enable_superadmin_assignment: boolean
  /** URL of main app (dashboard) */
  mergin_base_url?: string
  docs_url: string
  collect_statistics: boolean
  server_configured: boolean
  /** running server version, compared with latest version for update notice */
  major: number | null
  minor: number | null
  fix: number | null
  /** server is in read-only maintenance mode */
  maintenance: boolean
  [key: string]: string | number | boolean | undefined | null
}

export interface CreateUserData {
  email: string
  password: string
  confirm: string
}

export interface UpdateUserPayload {
  username: string
  data: UpdateUserData
}

export type ServerVersion = 'ce' | 'ee' | 'saas'

export interface LatestServerVersionResponse {
  major: number
  minor: number
  fix?: number

  version: string
  info_url: string
}

export interface PaginatedProjectsResponse extends PaginatedResponseDefaults {
  projects: ProjectListItem[]
}

export interface AdminProjectListItem extends Project {
  disk_usage: number
  id: string
  name: string
  workspace: string
  workspace_id: number
  updated: string
  version: string
  removed_at: string
  removed_by: string
  public: boolean
}

export type PaginatedAdminProjectsResponse =
  PaginatedResponse<AdminProjectListItem>

export interface PaginatedAdminProjectsParams extends PaginatedRequestParams {
  like?: string
}

export type ServerUsageResponse = ServerUsage

export interface ServerUsage {
  active_monthly_contributors: number
  projects: number
  storage: string
  users: number
  workspaces: number
  editors: number
}

export interface DownloadReportParams {
  date_from: string
  date_to: string
}

/* eslint-enable camelcase */
