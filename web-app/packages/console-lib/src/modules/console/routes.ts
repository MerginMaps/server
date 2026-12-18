// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import type { RouteLocationNormalizedLoaded } from 'vue-router'

/** Page title of console apps (as `DEFAULT_PAGE_TITLE` of main app) */
export const DEFAULT_CONSOLE_PAGE_TITLE = 'Mergin Maps Console'

/** Route names of console sections, shared by console apps */
export enum ConsoleRoutes {
  ACCOUNTS = 'accounts',
  ACCOUNT = 'account',
  OVERVIEW = 'overview',
  PROJECTS = 'projects',
  PROJECT = 'project',
  SETTINGS = 'settings',
  LOGIN = 'login'
}

/**
 * Page title of console routes, used as `meta.title` (set by router of the app)
 * and resolved by `useRouterTitle` from `@mergin/lib`, as in admin apps.
 */
export const getConsoleTitle = (
  route: RouteLocationNormalizedLoaded,
  config?: { accountEmail?: string; projectName?: string }
) => {
  const titles: Record<ConsoleRoutes, string | string[]> = {
    [ConsoleRoutes.LOGIN]: ['Sign in', DEFAULT_CONSOLE_PAGE_TITLE],
    [ConsoleRoutes.ACCOUNTS]: 'Accounts',
    [ConsoleRoutes.ACCOUNT]: [config?.accountEmail || 'Account details'],
    [ConsoleRoutes.OVERVIEW]: 'Console overview',
    [ConsoleRoutes.PROJECTS]: 'Projects',
    [ConsoleRoutes.PROJECT]: [config?.projectName || 'Project details'],
    [ConsoleRoutes.SETTINGS]: 'Settings'
  }
  return titles[route.name as ConsoleRoutes]
}
