// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

/* eslint-disable camelcase */
export type ConsolePermission = 'read' | 'write'

export interface InitResponse {
  authenticated: boolean
  /** signed-in user can read all workspaces and projects (has access to admin console) */
  app_read?: boolean
}

export interface PingResponse {
  maintenance: boolean
  /** not set in admin apps (they take maintenance flag from console config) */
  status?: string
}

export interface BaseConfigResponse {
  blacklist_dirs: string[]
  blacklist_files: string[]
  docs_url: string
  serverType: string
  version: string
  major?: number
  minor?: number
  fix?: number
  global_read?: boolean
  global_write?: boolean
  global_admin?: boolean
}

export type ConfigResponse = BaseConfigResponse &
  Record<string, string | number | boolean | undefined | null>
/* eslint-enable camelcase */
