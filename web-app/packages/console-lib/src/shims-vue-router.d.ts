// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import 'vue-router'

declare module 'vue-router' {
  interface RouteMeta {
    /** Route is accessible without authentication */
    public?: boolean
    /** Page title (also used in navigation) */
    title?: string
    /** Navigation icon, e.g. `i-tabler-settings` */
    icon?: string
    /** Show the route in the console sidebar menu (needs `name`, `title` and `icon`) */
    menu?: boolean
    /** Position in the sidebar menu, lower first */
    menuOrder?: number
    /** Hides the menu item when it returns false, evaluated reactively (e.g. store flags) */
    menuVisible?: () => boolean
  }
}
