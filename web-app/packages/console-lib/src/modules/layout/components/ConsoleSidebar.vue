<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<script setup lang="ts">
import UserMenu from './UserMenu.vue'

import type { NavigationMenuItem } from '@nuxt/ui'

import { MerginMapsLogo } from '@/common/components'

/** Console sidebar: logo with badge, navigation menu and user menu */
withDefaults(
  defineProps<{
    /** Navigation menu items */
    items: NavigationMenuItem[]
    /** Badge shown next to the logo */
    badge?: string
  }>(),
  { badge: 'Console' }
)
</script>

<template>
  <UDashboardSidebar
    id="navigation"
    collapsible
    resizable
    :ui="{ footer: 'border-t border-default' }"
  >
    <template #header="{ collapsed }">
      <RouterLink to="/" class="flex items-center gap-2 min-w-0">
        <MerginMapsLogo v-if="collapsed" variant="icon" class="size-6" />
        <template v-else>
          <MerginMapsLogo class="h-6 w-auto shrink-0" />
          <UBadge
            v-if="badge"
            :label="badge"
            color="secondary"
            variant="subtle"
            size="sm"
          />
        </template>
      </RouterLink>
    </template>

    <template #default="{ collapsed }">
      <UNavigationMenu
        color="secondary"
        :collapsed="collapsed"
        :items="items"
        orientation="vertical"
        tooltip
      />
    </template>

    <template #footer="{ collapsed }">
      <slot name="footer" :collapsed="collapsed">
        <UserMenu :collapsed="collapsed" />
      </slot>
    </template>
  </UDashboardSidebar>
</template>
