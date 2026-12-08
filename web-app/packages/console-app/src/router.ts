// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import { AdminRoutes, ConsoleLayout } from '@mergin/console-lib'
import { routeUtils, useUserStore } from '@mergin/lib'
import { Pinia } from 'pinia'
import {
  createRouter as createRouterInstance,
  createWebHistory
} from 'vue-router'

import { LoginView, NotFoundView } from './modules/user'

const APP_TITLE = 'Mergin Maps Console'

/** Console sections, shown in the sidebar menu (`meta.menu`) by `meta.menuOrder` */
const navigationRoutes = [
  {
    path: 'overview',
    name: AdminRoutes.OVERVIEW,
    component: () => import('./modules/admin/views/OverviewView.vue'),
    meta: {
      title: 'Overview',
      icon: 'i-tabler-layout-dashboard',
      menu: true,
      menuOrder: 10
    }
  },
  {
    path: 'accounts',
    name: AdminRoutes.ACCOUNTS,
    component: () => import('./modules/admin/views/PlaceholderView.vue'),
    meta: {
      title: 'Accounts',
      icon: 'i-tabler-user-circle',
      menu: true,
      menuOrder: 20
    }
  },
  {
    path: 'projects',
    name: AdminRoutes.PROJECTS,
    component: () => import('./modules/admin/views/PlaceholderView.vue'),
    meta: {
      title: 'Projects',
      icon: 'i-tabler-article',
      menu: true,
      menuOrder: 30
    }
  },
  {
    path: 'settings',
    name: AdminRoutes.SETTINGS,
    component: () => import('./modules/admin/views/PlaceholderView.vue'),
    meta: {
      title: 'Settings',
      icon: 'i-tabler-settings',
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
        name: 'login',
        component: LoginView,
        meta: { public: true, title: 'Sign in' }
      },
      {
        path: '/',
        // sidebar menu is built from routes with `meta.menu`
        component: ConsoleLayout,
        children: [
          { path: '', name: 'admin', redirect: { name: AdminRoutes.OVERVIEW } },
          ...navigationRoutes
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

  /** Handles redirect to /login when user is not authenticated superuser. */
  router.beforeEach((to, from, next) => {
    const userStore = useUserStore(pinia)
    // @mergin/lib is typed against older vue-router, runtime is deduped
    routeUtils.isSuperUser(to as never, from as never, next, userStore, {
      // absolute, a relative path resolves against the current (nested) route
      notAuthenticatedRedirectPath: '/login'
    })
  })

  router.afterEach((to) => {
    document.title = to.meta.title
      ? `${to.meta.title} | ${APP_TITLE}`
      : APP_TITLE
  })

  return router
}
