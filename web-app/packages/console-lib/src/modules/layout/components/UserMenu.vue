<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<script setup lang="ts">
import { merginUtils, useInstanceStore, useUserStore } from '@mergin/lib'
import { useColorMode } from '@vueuse/core'
import { storeToRefs } from 'pinia'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import type { AvatarProps, DropdownMenuItem } from '@nuxt/ui'

defineProps<{ collapsed?: boolean }>()

const router = useRouter()
const userStore = useUserStore()
const instanceStore = useInstanceStore()
const { loggedUser, getUserFullName } = storeToRefs(userStore)
const { configData } = storeToRefs(instanceStore)
const { store: colorMode } = useColorMode()

// initials as in @mergin/lib header (informative background, deep-ocean text)
const avatar = computed<AvatarProps>(() => ({
  text: loggedUser.value
    ? merginUtils.getAvatar(
        loggedUser.value.email ?? '',
        loggedUser.value.name ?? ''
      )
    : undefined,
  alt: getUserFullName.value,
  ui: {
    root: 'bg-informative dark:bg-info/20',
    fallback: 'font-semibold text-deep-ocean dark:text-info'
  }
}))

const colorModeItem = (
  label: string,
  icon: string,
  value: 'light' | 'dark' | 'auto'
): DropdownMenuItem => ({
  label,
  icon,
  type: 'checkbox',
  checked: colorMode.value === value,
  onSelect(e: Event) {
    e.preventDefault()
    colorMode.value = value
  }
})

const items = computed<DropdownMenuItem[][]>(() => [
  [
    {
      type: 'label',
      label: getUserFullName.value,
      description: loggedUser.value?.email,
      avatar: avatar.value
    }
  ],
  [
    {
      label: 'Appearance',
      icon: 'i-tabler-palette',
      children: [
        colorModeItem('Light', 'i-tabler-sun', 'light'),
        colorModeItem('Dark', 'i-tabler-moon', 'dark'),
        colorModeItem('System', 'i-tabler-device-desktop', 'auto')
      ]
    },
    ...(configData.value?.docs_url
      ? [
          {
            label: 'Documentation',
            icon: 'i-tabler-book',
            to: configData.value.docs_url,
            target: '_blank'
          }
        ]
      : [])
  ],
  [
    {
      label: 'Sign out',
      icon: 'i-tabler-logout',
      color: 'error' as const,
      onSelect: logout
    }
  ]
])

async function logout() {
  try {
    await userStore.logout()
  } finally {
    // full reload resets all stores and redirects to login
    // (resolved by router, so it respects the app base path)
    window.location.assign(router.resolve('/').href)
  }
}
</script>

<template>
  <UDropdownMenu
    :items="items"
    :content="{ align: 'center', collisionPadding: 12 }"
    :ui="{
      content: collapsed ? 'w-48' : 'w-(--reka-dropdown-menu-trigger-width)'
    }"
  >
    <UButton
      :label="collapsed ? undefined : getUserFullName"
      :avatar="avatar"
      :trailing-icon="collapsed ? undefined : 'i-tabler-selector'"
      color="neutral"
      variant="ghost"
      block
      :square="collapsed"
      class="data-[state=open]:bg-elevated"
      :ui="{ trailingIcon: 'text-dimmed' }"
    />
  </UDropdownMenu>
</template>
