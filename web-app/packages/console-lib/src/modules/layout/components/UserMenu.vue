<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <SidebarMenu>
    <SidebarMenuItem>
      <DropdownMenu>
        <DropdownMenuTrigger as-child>
          <SidebarMenuButton
            size="lg"
            class="data-[state=open]:bg-sidebar-accent data-[state=open]:text-sidebar-accent-foreground"
          >
            <Avatar class="size-8 rounded-lg">
              <AvatarFallback :class="avatarFallbackClass">
                {{ initials }}
              </AvatarFallback>
            </Avatar>
            <div class="grid flex-1 text-left text-sm leading-tight">
              <span class="truncate font-medium">{{ userFullName }}</span>
              <span class="truncate text-xs">{{ user?.email }}</span>
            </div>
            <IconSelector class="ml-auto size-4" />
          </SidebarMenuButton>
        </DropdownMenuTrigger>

        <DropdownMenuContent
          class="w-(--reka-dropdown-menu-trigger-width) min-w-56 rounded-lg"
          :side="isMobile ? 'bottom' : 'right'"
          align="end"
          :side-offset="4"
        >
          <DropdownMenuLabel class="p-0 font-normal">
            <div class="flex items-center gap-2 px-1 py-1.5 text-left text-sm">
              <Avatar class="size-8 rounded-lg">
                <AvatarFallback :class="avatarFallbackClass">
                  {{ initials }}
                </AvatarFallback>
              </Avatar>
              <div class="grid flex-1 text-left text-sm leading-tight">
                <span class="truncate font-medium">{{ userFullName }}</span>
                <span class="truncate text-xs text-muted-foreground">
                  {{ user?.email }}
                </span>
              </div>
            </div>
          </DropdownMenuLabel>

          <DropdownMenuSeparator />

          <DropdownMenuGroup>
            <DropdownMenuSub>
              <DropdownMenuSubTrigger>
                <IconPalette />
                Appearance
              </DropdownMenuSubTrigger>
              <DropdownMenuSubContent>
                <DropdownMenuRadioGroup v-model="colorMode">
                  <DropdownMenuRadioItem
                    v-for="mode in colorModes"
                    :key="mode.value"
                    :value="mode.value"
                    @select="(e: Event) => e.preventDefault()"
                  >
                    <component :is="mode.icon" />
                    {{ mode.label }}
                  </DropdownMenuRadioItem>
                </DropdownMenuRadioGroup>
              </DropdownMenuSubContent>
            </DropdownMenuSub>

            <DropdownMenuItem v-if="config?.docs_url" as-child>
              <a :href="config.docs_url" target="_blank" rel="noopener">
                <IconBook />
                Documentation
              </a>
            </DropdownMenuItem>
          </DropdownMenuGroup>

          <DropdownMenuSeparator />

          <DropdownMenuItem variant="destructive" @select="logout">
            <IconLogout />
            Sign out
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </SidebarMenuItem>
  </SidebarMenu>
</template>

<script setup lang="ts">
import { merginUtils } from '@mergin/lib'
import {
  IconBook,
  IconDeviceDesktop,
  IconLogout,
  IconMoon,
  IconPalette,
  IconSelector,
  IconSun
} from '@tabler/icons-vue'
import { useColorMode } from '@vueuse/core'
import { storeToRefs } from 'pinia'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuSub,
  DropdownMenuSubContent,
  DropdownMenuSubTrigger,
  DropdownMenuTrigger
} from '@/components/ui/dropdown-menu'
import {
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  useSidebar
} from '@/components/ui/sidebar'
import { useConsoleStore } from '@/modules/console/store'
import { useSessionStore } from '@/modules/session/store'

const router = useRouter()
const sessionStore = useSessionStore()
const { user, userFullName } = storeToRefs(sessionStore)
const { config } = storeToRefs(useConsoleStore())
const { store: colorMode } = useColorMode()
const { isMobile } = useSidebar()

const initials = computed(() =>
  user.value
    ? merginUtils.getAvatar(user.value.email ?? '', userFullName.value ?? '')
    : undefined
)

// initials as in @mergin/lib header (informative background, deep-ocean text)
const avatarFallbackClass =
  'rounded-lg bg-informative font-semibold text-deep-ocean dark:bg-sky/20 dark:text-sky'

const colorModes = [
  { label: 'Light', icon: IconSun, value: 'light' },
  { label: 'Dark', icon: IconMoon, value: 'dark' },
  { label: 'System', icon: IconDeviceDesktop, value: 'auto' }
] as const

async function logout() {
  try {
    await sessionStore.logout()
  } finally {
    // full reload resets all stores and redirects to login
    // (resolved by router, so it respects the app base path)
    window.location.assign(router.resolve('/').href)
  }
}
</script>
