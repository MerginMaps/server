<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <div class="flex items-center justify-between gap-4 px-6 py-4">
    <div class="flex flex-col gap-1.5">
      <Label :for="id">{{ title }}</Label>
      <p v-if="description" class="text-sm text-muted-foreground">
        {{ description }}
      </p>
    </div>
    <div class="shrink-0">
      <slot :id="id" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { useId } from 'vue'

import { Label } from '@/components/ui/label'

/**
 * Row of a settings card: title and description, and a control (default slot).
 * Bind slot prop `id` to the control, so the title is its label.
 */
defineProps<{ title: string; description?: string }>()

const id = useId()
</script>
