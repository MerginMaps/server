<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <SidebarProvider v-model:open="open">
    <slot name="sidebar" :items="items">
      <ConsoleSidebar :items="items" :badge="badge">
        <template v-if="$slots.footer" #footer="{ collapsed }">
          <slot name="footer" :collapsed="collapsed" />
        </template>
      </ConsoleSidebar>
    </slot>

    <SidebarInset>
      <header class="flex h-16 shrink-0 items-center gap-2 border-b px-4">
        <SidebarTrigger class="-ml-1" />
        <Separator
          orientation="vertical"
          class="mr-2 data-[orientation=vertical]:h-4"
        />
        <h1 class="truncate font-semibold">{{ heading }}</h1>
      </header>

      <div class="flex flex-1 flex-col gap-4 p-4 sm:p-6">
        <Alert v-if="consoleStore.config?.maintenance">
          <IconAlertTriangle />
          <AlertTitle>Maintenance in progress</AlertTitle>
          <AlertDescription>
            The server is in read-only mode. Changes are not possible at the
            moment.
          </AlertDescription>
        </Alert>
        <CheckForUpdates />
        <RouterView />
      </div>
    </SidebarInset>
  </SidebarProvider>
</template>

<script setup lang="ts">
import { useRouterTitle } from '@mergin/lib'
import { IconAlertTriangle } from '@tabler/icons-vue'
import { useStorage } from '@vueuse/core'
import { computed, watch } from 'vue'
import { useRoute } from 'vue-router'

import ConsoleSidebar from './ConsoleSidebar.vue'
import { useMenuItems } from '../composables'

import type { ConsoleMenuItem } from '../types'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Separator } from '@/components/ui/separator'
import {
  SidebarInset,
  SidebarProvider,
  SidebarTrigger
} from '@/components/ui/sidebar'
import CheckForUpdates from '@/modules/console/components/CheckForUpdates.vue'
import { useConsoleStore } from '@/modules/console/store'
import { useSessionStore } from '@/modules/session/store'

/**
 * Console shell: sidebar, page header with title, maintenance / update alerts
 * and the page (`<RouterView />`) of the child route. Views render only their content (incl. actions).
 * Menu items come from routes with `meta.menu`, unless `items` are given.
 */
const props = withDefaults(
  defineProps<{
    /** Overrides menu items built from routes */
    items?: ConsoleMenuItem[]
    /** Badge shown next to the logo */
    badge?: string
    /** Key used to persist sidebar state (collapsed) in local storage */
    storageKey?: string
    /** Checks for a newer server version (update banner), off where server is not self-hosted */
    checkForUpdates?: boolean
  }>(),
  {
    items: undefined,
    badge: 'Console',
    storageKey: 'mm-console',
    checkForUpdates: true
  }
)

const route = useRoute()
const consoleStore = useConsoleStore()
const sessionStore = useSessionStore()

const menuItems = useMenuItems()
const items = computed(() => props.items ?? menuItems.value)

const open = useStorage(`${props.storageKey}-sidebar-open`, true)

// page heading: menu label, or page title (e.g. loaded account / project on detail pages)
const { metaTitle } = useRouterTitle(
  {},
  computed(() => ({
    accountEmail: consoleStore.user?.email,
    projectName: consoleStore.project?.name
  }))
)
const heading = computed(() => {
  if (route.meta.menuTitle) return route.meta.menuTitle
  const title = metaTitle.value
  return Array.isArray(title) ? title[0] : title
})

// latest server version for update banner, when check for updates is on and user is signed in
// (endpoint needs console access, so it is never called anonymously)
watch(
  () => props.checkForUpdates && sessionStore.isLoggedIn,
  (enabled) => {
    if (enabled) consoleStore.checkVersions()
  },
  { immediate: true }
)
</script>
