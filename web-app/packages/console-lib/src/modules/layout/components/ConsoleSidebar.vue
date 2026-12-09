<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <Sidebar collapsible="icon">
    <SidebarHeader>
      <RouterLink to="/" class="flex h-8 min-w-0 items-center gap-2 px-1">
        <MerginMapsLogo v-if="collapsed" variant="icon" class="size-6" />
        <template v-else>
          <MerginMapsLogo class="h-6 w-auto shrink-0" />
          <Badge v-if="badge" variant="secondary">{{ badge }}</Badge>
        </template>
      </RouterLink>
    </SidebarHeader>

    <SidebarContent>
      <SidebarGroup>
        <SidebarGroupContent>
          <SidebarMenu>
            <SidebarMenuItem v-for="item in items" :key="item.label">
              <RouterLink
                v-slot="{ href, navigate, isActive }"
                :to="item.to"
                custom
              >
                <SidebarMenuButton
                  as="a"
                  :href="href"
                  :is-active="isActive"
                  :tooltip="item.label"
                  @click="navigate"
                >
                  <component :is="item.icon" v-if="item.icon" />
                  <span>{{ item.label }}</span>
                </SidebarMenuButton>
              </RouterLink>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarGroupContent>
      </SidebarGroup>
    </SidebarContent>

    <SidebarFooter>
      <slot name="footer" :collapsed="collapsed">
        <UserMenu />
      </slot>
    </SidebarFooter>

    <SidebarRail />
  </Sidebar>
</template>

<script setup lang="ts">
import { computed } from 'vue'

import UserMenu from './UserMenu.vue'

import type { ConsoleMenuItem } from '../types'

import { MerginMapsLogo } from '@/common/components'
import { Badge } from '@/components/ui/badge'
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
  useSidebar
} from '@/components/ui/sidebar'

/** Console sidebar: logo with badge, navigation menu and user menu */
withDefaults(
  defineProps<{
    /** Navigation menu items */
    items: ConsoleMenuItem[]
    /** Badge shown next to the logo */
    badge?: string
  }>(),
  { badge: 'Console' }
)

const { state, isMobile } = useSidebar()
const collapsed = computed(() => state.value === 'collapsed' && !isMobile.value)
</script>
