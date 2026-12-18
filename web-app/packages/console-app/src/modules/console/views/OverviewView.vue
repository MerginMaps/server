<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <div class="flex flex-col gap-6">
    <div>
      <h2 class="text-xl font-semibold">Welcome back, {{ userFullName }}</h2>
      <p class="text-muted-foreground">Manage your Mergin Maps server.</p>
    </div>

    <div class="grid gap-4 sm:grid-cols-3">
      <Card v-for="stat in stats" :key="stat.label">
        <CardContent class="flex items-center gap-3">
          <component :is="stat.icon" class="size-6" />
          <div>
            <p class="text-sm text-muted-foreground">{{ stat.label }}</p>
            <p class="font-semibold">{{ stat.value }}</p>
          </div>
        </CardContent>
      </Card>
    </div>

    <div class="grid gap-4 sm:grid-cols-3">
      <RouterLink
        v-for="section in sections"
        :key="section.label"
        :to="section.to"
        class="rounded-xl"
      >
        <Card class="h-full transition-colors hover:bg-accent">
          <CardHeader class="flex items-center gap-3">
            <component :is="section.icon" class="size-5" />
            <CardTitle>{{ section.label }}</CardTitle>
          </CardHeader>
        </Card>
      </RouterLink>
    </div>
  </div>
</template>

<script setup lang="ts">
import {
  ConsoleRoutes,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  useConsoleStore,
  useMenuItems,
  useSessionStore
} from '@mergin/console-lib'
import {
  IconAlertTriangle,
  IconCircleCheck,
  IconServer
} from '@tabler/icons-vue'
import { storeToRefs } from 'pinia'
import { computed } from 'vue'

const { config, version } = storeToRefs(useConsoleStore())
const { userFullName } = storeToRefs(useSessionStore())

const stats = computed(() => [
  {
    label: 'Server version',
    value: version.value ?? '–',
    icon: IconServer
  },
  {
    label: 'Status',
    value: config.value?.maintenance ? 'Maintenance' : 'Operational',
    icon: config.value?.maintenance ? IconAlertTriangle : IconCircleCheck
  }
])

// sidebar menu sections except this page
const menuItems = useMenuItems()
const sections = computed(() =>
  menuItems.value.filter(
    (item) => (item.to as { name: string }).name !== ConsoleRoutes.OVERVIEW
  )
)
</script>
