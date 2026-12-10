<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <RouterView />
  <Toaster position="top-right" :theme="colorMode" rich-colors close-button />
  <!-- dialogs opened by dialog store of @mergin/lib -->
  <DialogWindows />
</template>

<script setup lang="ts">
import {
  createToastAdapter,
  DEFAULT_CONSOLE_PAGE_TITLE,
  DialogWindows,
  Toaster,
  useConsoleStore,
  useSessionStore
} from '@mergin/console-lib'
import {
  initRequestInterceptors,
  initResponseInterceptors,
  useAppStore,
  useNotificationStore,
  useRouterTitle
} from '@mergin/lib'
import { useColorMode } from '@vueuse/core'
import { storeToRefs } from 'pinia'
import { computed, onMounted, watch, watchEffect } from 'vue'

const appStore = useAppStore()
const notificationStore = useNotificationStore()
const consoleStore = useConsoleStore()
const sessionStore = useSessionStore()
const { serverError } = storeToRefs(appStore)

// page title from route `meta.title` (as in admin apps), detail pages show loaded account / project
const { title } = useRouterTitle(
  { defaultTitle: DEFAULT_CONSOLE_PAGE_TITLE },
  computed(() => ({
    accountEmail: consoleStore.user?.email,
    projectName: consoleStore.project?.name
  }))
)
watchEffect(() => {
  document.title = title.value
})

// applies `dark` class to <html> (light / dark / system, persisted)
const { state: colorMode } = useColorMode()

// Route notifications from @mergin/lib stores to vue-sonner toaster
notificationStore.init(createToastAdapter() as never)

function showServerError(error: string | null) {
  if (!error) return
  notificationStore.error({ text: error })
  appStore.setServerError(null) // display just once
}
watch(serverError, showServerError)
// error can be set before mount (console init in main.ts), toaster is mounted now
onMounted(() => showServerError(serverError.value))

// read-only mode blocks changes (except sign in), expired CSRF token is refreshed
initRequestInterceptors(() => consoleStore.config?.maintenance, ['/api/login'])
initResponseInterceptors(() => {
  if (sessionStore.isLoggedIn) {
    sessionStore.setUser(null)
  }
}, '/api/csrf')
</script>
