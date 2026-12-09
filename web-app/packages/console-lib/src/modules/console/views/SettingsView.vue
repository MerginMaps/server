<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <section class="flex flex-col gap-3">
    <h2 class="text-lg font-semibold">Advanced</h2>
    <Card class="gap-0 divide-y py-0">
      <slot name="items-start" />
      <SettingsItem
        v-slot="{ id }"
        title="Check for updates"
        description="Let Mergin Maps automatically check for new updates"
      >
        <Switch
          :id="id"
          :model-value="checkForUpdates ?? false"
          data-cy="check-for-updates-switch"
          @update:model-value="onCheckForUpdatesChange"
        />
      </SettingsItem>
      <slot />
    </Card>
  </section>
  <slot name="sections" />
</template>

<script setup lang="ts">
import { storeToRefs } from 'pinia'

import { Card } from '@/components/ui/card'
import { Switch } from '@/components/ui/switch'
import SettingsItem from '@/modules/console/components/SettingsItem.vue'
import { useConsoleStore } from '@/modules/console/store'

/**
 * Console settings, shared by console apps.
 * Slots: `items-start` / default add `SettingsItem` rows to the Advanced card,
 * `sections` adds sections below it.
 */
const consoleStore = useConsoleStore()
const { checkForUpdates } = storeToRefs(consoleStore)

async function onCheckForUpdatesChange(value: boolean) {
  await consoleStore.setCheckUpdatesToCookies({ value })
  if (value && !consoleStore.latestServerVersion) {
    await consoleStore.getLatestServerVersion()
  }
}
</script>
