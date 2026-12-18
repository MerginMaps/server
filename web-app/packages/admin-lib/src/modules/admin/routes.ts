// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import { RouteLocationNormalizedLoaded, RouteRecord } from 'vue-router'

export enum AdminRoutes {
  ACCOUNTS = 'accounts',
  ACCOUNT = 'account',
  OVERVIEW = 'overview',
  PROJECTS = 'projects',
  PROJECT = 'project',
  SETTINGS = 'settings',
  Login = 'login'
}

export const getAdminTitle = (
  route: RouteLocationNormalizedLoaded,
  config?: { accountEmail?: string; projectName?: string }
) => {
  const titles: Record<AdminRoutes, string | string[]> = {
    [AdminRoutes.Login]: ['Sign in', 'Mergin Maps Admin Panel'],
    [AdminRoutes.ACCOUNTS]: 'Accounts',
    [AdminRoutes.ACCOUNT]: [config?.accountEmail || 'Account details'],
    [AdminRoutes.OVERVIEW]: 'Admin overview',
    [AdminRoutes.PROJECTS]: 'Projects',
    [AdminRoutes.PROJECT]: [config?.projectName || 'Project details'],
    [AdminRoutes.SETTINGS]: 'Settings'
  }
  return titles[route.name as AdminRoutes]
}

export const getRoutes = (): RouteRecord[] => []
