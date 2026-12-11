// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import {
  AccountsView,
  AccountDetailView,
  ConsoleRoutes,
  ConsoleLayout,
  getConsoleTitle,
  ProjectDetailView,
  ProjectsView,
  SettingsView,
  useSessionStore
} from '@mergin/console-lib'
import {
  IconArticle,
  IconLayoutDashboard,
  IconSettings,
  IconUserCircle
} from '@tabler/icons-vue'
import { Pinia } from 'pinia'
import { markRaw } from 'vue'
import {
  createRouter as createRouterInstance,
  createWebHistory
} from 'vue-router'

import { LoginView, NotFoundView } from './modules/user'

/**
 * Console sections, shown in the sidebar menu (`meta.menu`) by `meta.menuOrder`.
 * Icons are raw, route meta is made reactive by `useRoute()`.
 */
const navigationRoutes = [
  {
    path: 'overview',
    name: ConsoleRoutes.OVERVIEW,
    component: () => import('./modules/console/views/OverviewView.vue'),
    meta: {
      menuTitle: 'Overview',
      icon: markRaw(IconLayoutDashboard),
      menu: true,
      menuOrder: 10
    }
  },
  {
    path: 'accounts',
    name: ConsoleRoutes.ACCOUNTS,
    component: AccountsView,
    meta: {
      menuTitle: 'Accounts',
      icon: markRaw(IconUserCircle),
      menu: true,
      menuOrder: 20
    }
  },
  {
    path: 'projects',
    name: ConsoleRoutes.PROJECTS,
    component: ProjectsView,
    meta: {
      menuTitle: 'Projects',
      icon: markRaw(IconArticle),
      menu: true,
      menuOrder: 30
    }
  },
  {
    path: 'settings',
    name: ConsoleRoutes.SETTINGS,
    component: SettingsView,
    meta: {
      menuTitle: 'Settings',
      icon: markRaw(IconSettings),
      menu: true,
      menuOrder: 40
    }
  }
]

export const createRouter = (pinia: Pinia) => {
  const router = createRouterInstance({
    history: createWebHistory(import.meta.env.BASE_URL),
    routes: [
      {
        path: '/login',
        name: ConsoleRoutes.LOGIN,
        component: LoginView,
        meta: { public: true }
      },
      {
        path: '/',
        // sidebar menu is built from routes with `meta.menu`
        component: ConsoleLayout,
        children: [
          {
            path: '',
            name: 'console',
            redirect: { name: ConsoleRoutes.OVERVIEW }
          },
          ...navigationRoutes,
          {
            path: 'accounts/:username',
            name: ConsoleRoutes.ACCOUNT,
            component: AccountDetailView
          },
          {
            path: 'projects/:id',
            name: ConsoleRoutes.PROJECT,
            component: ProjectDetailView
          }
        ]
      },
      {
        path: '/:pathMatch(.*)*',
        name: 'not-found',
        component: NotFoundView,
        meta: { public: true, title: 'Page not found' }
      }
    ]
  })

  /** Redirects to /login when user is not signed in to console (and back after sign in) */
  router.beforeEach((to) => {
    const sessionStore = useSessionStore(pinia)
    if (to.name === ConsoleRoutes.LOGIN && sessionStore.isLoggedIn) {
      return '/'
    }
    if (to.meta.public || sessionStore.isLoggedIn) {
      return true
    }
    return { path: '/login', query: { redirect: to.fullPath } }
  })

  // page title (as in admin apps): console routes use `getConsoleTitle`, others keep own `meta.title`
  router.beforeEach((to) => {
    if (!to.meta.title) to.meta.title = getConsoleTitle
  })

  return router
}
