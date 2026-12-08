// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import { computed } from 'vue'
import { useRouter } from 'vue-router'

import type { NavigationMenuItem } from '@nuxt/ui'

/**
 * Sidebar menu built from the router: routes with `meta.menu`, sorted by
 * `meta.menuOrder` and filtered by `meta.menuVisible` (reactive).
 */
export function useMenuItems() {
  const router = useRouter()

  return computed<NavigationMenuItem[]>(() =>
    router
      .getRoutes()
      .filter(
        (route) =>
          route.meta.menu && route.name && (route.meta.menuVisible?.() ?? true)
      )
      .sort((a, b) => (a.meta.menuOrder ?? 0) - (b.meta.menuOrder ?? 0))
      .map((route) => ({
        label: route.meta.title,
        icon: route.meta.icon,
        to: { name: route.name }
      }))
  )
}
