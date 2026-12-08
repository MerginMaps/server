<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<script setup lang="ts">
import { createToastAdapter } from '@mergin/console-lib'
import {
  initRequestInterceptors,
  initResponseInterceptors,
  useAppStore,
  useInstanceStore,
  useNotificationStore,
  useUserStore
} from '@mergin/lib'
import { useToast } from '@nuxt/ui/composables'
import { storeToRefs } from 'pinia'
import { onMounted, watch } from 'vue'

const appStore = useAppStore()
const instanceStore = useInstanceStore()
const notificationStore = useNotificationStore()
const userStore = useUserStore()
const { serverError } = storeToRefs(appStore)

// Route notifications from @mergin/lib stores to Nuxt UI toaster
notificationStore.init(createToastAdapter(useToast()) as never)

watch(serverError, (error) => {
  if (!error) return
  notificationStore.error({ text: error })
  appStore.setServerError(null) // display just once
})

onMounted(async () => {
  await instanceStore.fetchConfig()
  const ping = await instanceStore.fetchPing()

  initRequestInterceptors(() => ping?.data?.maintenance, ['/app/admin/login'])
  initResponseInterceptors(() => {
    if (userStore.loggedUser) {
      userStore.updateLoggedUser({ loggedUser: null })
    }
  })
})
</script>

<template>
  <UApp :toaster="{ position: 'top-right' }">
    <RouterView />
  </UApp>
</template>
