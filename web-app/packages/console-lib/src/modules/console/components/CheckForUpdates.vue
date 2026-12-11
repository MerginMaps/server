<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <Alert v-if="consoleStore.displayUpdateAvailable">
    <IconConfetti />
    <AlertTitle>Update available</AlertTitle>
    <AlertDescription>
      <p>
        A new version of Mergin Maps is available. Let's explore its new
        features.
      </p>
      <Button
        class="mt-2"
        size="sm"
        variant="outline"
        data-cy="check-for-updates-btn"
        @click="openUpdateUrl"
      >
        Update
      </Button>
    </AlertDescription>
  </Alert>
</template>

<script setup lang="ts">
import { IconConfetti } from '@tabler/icons-vue'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { useConsoleStore } from '@/modules/console/store'

/** Banner shown when a newer server version is available (check for updates is on) */
const consoleStore = useConsoleStore()

function openUpdateUrl() {
  window.open(consoleStore.latestServerVersion?.info_url, '_blank', 'noopener')
}
</script>
