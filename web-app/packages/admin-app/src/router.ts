// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import {
  AccountsView,
  AccountDetailView,
  SettingsView,
  ProjectsView,
  ProjectView,
  AdminRoutes,
  OverviewView,
  getAdminTitle,
  consoleRouteGuard
} from '@mergin/admin-lib'
import { NotFoundView } from '@mergin/lib'
import { Pinia } from 'pinia'
import {
  createRouter as createRouterInstance,
  createWebHistory
} from 'vue-router'

import AppHeader from './modules/layout/components/AppHeader.vue'
import Sidebar from './modules/layout/components/Sidebar.vue'
import { LoginView } from './modules/user'

export const createRouter = (pinia: Pinia) => {
  const router = createRouterInstance({
    history: createWebHistory(import.meta.env.BASE_URL),
    routes: [
      {
        path: '/:pathMatch(.*)*',
        component: NotFoundView
      },
      {
        path: '/login',
        name: 'login',
        component: LoginView,
        props: true,
        meta: { public: true }
      },
      {
        path: '/',
        name: 'admin',
        redirect: '/overview'
      },
      {
        path: '/accounts',
        name: AdminRoutes.ACCOUNTS,
        components: {
          default: AccountsView,
          sidebar: Sidebar,
          header: AppHeader
        },
        props: true
      },
      {
        path: '/user/:username',
        name: AdminRoutes.ACCOUNT,
        components: {
          default: AccountDetailView,
          sidebar: Sidebar,
          header: AppHeader
        },
        props: true
      },
      {
        path: '/projects',
        name: AdminRoutes.PROJECTS,
        components: {
          default: ProjectsView,
          sidebar: Sidebar,
          header: AppHeader
        },
        props: true
      },
      {
        path: '/projects/:id',
        name: AdminRoutes.PROJECT,
        components: {
          default: ProjectView,
          sidebar: Sidebar,
          header: AppHeader
        },
        props: true
      },
      {
        path: '/settings',
        name: AdminRoutes.SETTINGS,
        components: {
          default: SettingsView,
          sidebar: Sidebar,
          header: AppHeader
        },
        props: true
      },
      {
        path: '/overview',
        name: AdminRoutes.OVERVIEW,
        components: {
          default: OverviewView,
          sidebar: Sidebar,
          header: AppHeader
        },
        props: true
      }
    ]
  })

  /** Handles redirect to /login when user has no console access. */
  router.beforeEach(consoleRouteGuard(pinia))

  router.beforeEach((to, from, next) => {
    // Set the page title based on the route's meta title
    to.meta.title = getAdminTitle
    next()
  })
  return router
}
