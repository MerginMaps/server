<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<script setup lang="ts">
import { computed } from 'vue'

import ConsoleSidebar from './ConsoleSidebar.vue'
import { useMenuItems } from '../composables'

import type { NavigationMenuItem } from '@nuxt/ui'

/**
 * Console shell: sidebar and the page (`<RouterView />`) of the child route.
 * Menu items come from routes with `meta.menu`, unless `items` are given.
 */
const props = withDefaults(
  defineProps<{
    /** Overrides menu items built from routes */
    items?: NavigationMenuItem[]
    /** Badge shown next to the logo */
    badge?: string
    /** Key used to persist sidebar state (width, collapsed) in local storage */
    storageKey?: string
  }>(),
  { items: undefined, badge: 'Console', storageKey: 'mm-console' }
)

const menuItems = useMenuItems()
const items = computed(() => props.items ?? menuItems.value)
</script>

<template>
  <UDashboardGroup unit="rem" storage="local" :storage-key="storageKey">
    <slot name="sidebar" :items="items">
      <ConsoleSidebar :items="items" :badge="badge">
        <template v-if="$slots.footer" #footer="{ collapsed }">
          <slot name="footer" :collapsed="collapsed" />
        </template>
      </ConsoleSidebar>
    </slot>

    <RouterView />
  </UDashboardGroup>
</template>
