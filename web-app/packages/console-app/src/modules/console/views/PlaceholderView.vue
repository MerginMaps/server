<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <Empty class="flex-1">
    <EmptyHeader>
      <EmptyMedia v-if="route.meta.icon" variant="icon">
        <component :is="route.meta.icon" />
      </EmptyMedia>
      <EmptyTitle>{{ route.meta.menuTitle }} are coming soon</EmptyTitle>
      <EmptyDescription>
        This section is being migrated to the new console.
      </EmptyDescription>
    </EmptyHeader>
  </Empty>
</template>

<script setup lang="ts">
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle
} from '@mergin/console-lib'
import { useRoute } from 'vue-router'

const route = useRoute()
</script>
