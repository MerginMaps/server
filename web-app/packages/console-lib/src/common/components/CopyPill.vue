<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <Tooltip :disabled="isEmpty">
    <TooltipTrigger as-child>
      <Button
        :aria-label="ariaLabel"
        :disabled="isEmpty"
        variant="ghost"
        size="sm"
        class="-mx-2 -my-1 font-semibold"
        @click="copyValue"
      >
        <template v-if="!isEmpty">{{ value }}</template>
        <IconCopy />
      </Button>
    </TooltipTrigger>
    <TooltipContent>Copy to clipboard</TooltipContent>
  </Tooltip>
</template>

<script setup lang="ts">
import { useNotificationStore } from '@mergin/lib'
import { IconCopy } from '@tabler/icons-vue'
import { computed } from 'vue'

import { Button } from '@/components/ui/button'
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger
} from '@/components/ui/tooltip'

const props = withDefaults(
  defineProps<{
    /** Value shown in the pill and copied to the clipboard */
    value: string | number | null | undefined
    /** Human readable name of the value, used in notification and aria label */
    label?: string
  }>(),
  { label: 'Value' }
)

const notificationStore = useNotificationStore()

const isEmpty = computed(
  () => props.value === null || props.value === undefined || props.value === ''
)
const ariaLabel = computed(() => `Copy ${props.label} ${props.value ?? ''}`)

async function copyValue() {
  if (isEmpty.value) {
    return
  }
  try {
    await navigator.clipboard.writeText(String(props.value))
    notificationStore.show({ text: `${props.label} copied to clipboard` })
  } catch {
    notificationStore.error({
      text: `Failed to copy ${props.label.toLowerCase()} to clipboard`
    })
  }
}
</script>
