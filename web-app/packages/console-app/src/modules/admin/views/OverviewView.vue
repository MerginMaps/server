<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<script setup lang="ts">
import { AdminRoutes, ConsolePanel, useMenuItems } from '@mergin/console-lib'
import { useInstanceStore, useUserStore } from '@mergin/lib'
import { storeToRefs } from 'pinia'
import { computed } from 'vue'

const { configData, pingData } = storeToRefs(useInstanceStore())
const { getUserFullName } = storeToRefs(useUserStore())

const stats = computed(() => [
  {
    label: 'Server version',
    value: configData.value?.version ?? '–',
    icon: 'i-tabler-server'
  },
  {
    label: 'Status',
    value: pingData.value?.maintenance ? 'Maintenance' : 'Operational',
    icon: pingData.value?.maintenance
      ? 'i-tabler-alert-triangle'
      : 'i-tabler-circle-check'
  }
])

// sidebar menu sections except this page
const menuItems = useMenuItems()
const sections = computed(() =>
  menuItems.value.filter(
    (item) => (item.to as { name: string }).name !== AdminRoutes.OVERVIEW
  )
)
</script>

<template>
  <ConsolePanel>
    <div class="flex flex-col gap-6">
      <div>
        <h2 class="text-xl font-semibold text-highlighted">
          Welcome back, {{ getUserFullName }}
        </h2>
        <p class="text-muted">Manage your Mergin Maps server.</p>
      </div>

      <div class="grid gap-4 sm:grid-cols-3">
        <UCard v-for="stat in stats" :key="stat.label">
          <div class="flex items-center gap-3">
            <UIcon :name="stat.icon" class="size-6 text-secondary" />
            <div>
              <p class="text-sm text-muted">{{ stat.label }}</p>
              <p class="font-semibold text-highlighted">
                {{ stat.value }}
              </p>
            </div>
          </div>
        </UCard>
      </div>

      <div class="grid gap-4 sm:grid-cols-3">
        <UPageCard
          v-for="section in sections"
          :key="section.label"
          :title="section.label"
          :icon="section.icon"
          :to="section.to"
          variant="subtle"
          :ui="{ leadingIcon: 'text-secondary' }"
        />
      </div>
    </div>
  </ConsolePanel>
</template>
