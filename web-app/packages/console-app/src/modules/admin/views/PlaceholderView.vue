<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<script setup lang="ts">
import { ConsolePanel } from '@mergin/console-lib'
import { useRoute } from 'vue-router'

const route = useRoute()
</script>

<template>
  <ConsolePanel>
    <UEmpty
      :icon="route.meta.icon"
      :title="`${route.meta.title} are coming soon`"
      description="This section is being migrated to the new console."
      class="flex-1"
    />
  </ConsolePanel>
</template>
