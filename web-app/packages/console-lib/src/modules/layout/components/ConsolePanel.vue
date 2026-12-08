<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<script setup lang="ts">
import { useInstanceStore } from '@mergin/lib'
import { storeToRefs } from 'pinia'
import { useRoute } from 'vue-router'

defineProps<{ title?: string }>()

const route = useRoute()
const { pingData } = storeToRefs(useInstanceStore())
</script>

<template>
  <UDashboardPanel :id="String(route.name)">
    <template #header>
      <UDashboardNavbar :title="title ?? route.meta.title">
        <template #leading>
          <UDashboardSidebarCollapse />
        </template>
        <template #right>
          <slot name="actions" />
        </template>
      </UDashboardNavbar>
    </template>

    <template #body>
      <UAlert
        v-if="pingData?.maintenance"
        color="warning"
        icon="i-tabler-alert-triangle"
        title="Maintenance in progress"
        description="The server is in read-only mode. Changes are not possible at the moment."
      />
      <slot />
    </template>
  </UDashboardPanel>
</template>
