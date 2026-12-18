<script lang="ts" setup>
import type { ToasterProps } from "vue-sonner"
import { IconCircleCheck, IconInfoCircle, IconLoader2, IconOctagonOff, IconAlertTriangle, IconX } from '@tabler/icons-vue'
import { cn } from "@/lib/utils"
import { Toaster as Sonner } from "vue-sonner"

const props = defineProps<ToasterProps>()
</script>

<template>
  <Sonner
    :class="cn('toaster group', props.class)"
    :style="{
      '--normal-bg': 'var(--popover)',
      '--normal-text': 'var(--popover-foreground)',
      '--normal-border': 'var(--border)',
      '--border-radius': 'var(--radius)',
      // rich colors (rich-colors prop), tokens are defined in main.css
      '--success-bg': 'var(--toast-success-bg)',
      '--success-text': 'var(--toast-success-text)',
      '--success-border': 'color-mix(in oklab, var(--toast-success-text) 20%, var(--toast-success-bg))',
      '--info-bg': 'var(--toast-info-bg)',
      '--info-text': 'var(--toast-info-text)',
      '--info-border': 'color-mix(in oklab, var(--toast-info-text) 20%, var(--toast-info-bg))',
      '--warning-bg': 'var(--toast-warning-bg)',
      '--warning-text': 'var(--toast-warning-text)',
      '--warning-border': 'color-mix(in oklab, var(--toast-warning-text) 20%, var(--toast-warning-bg))',
      '--error-bg': 'var(--toast-error-bg)',
      '--error-text': 'var(--toast-error-text)',
      '--error-border': 'color-mix(in oklab, var(--toast-error-text) 20%, var(--toast-error-bg))',
    }"
    v-bind="props"
  >
    <template #success-icon>
      <IconCircleCheck class="size-4" />
    </template>
    <template #info-icon>
      <IconInfoCircle class="size-4" />
    </template>
    <template #warning-icon>
      <IconAlertTriangle class="size-4" />
    </template>
    <template #error-icon>
      <IconOctagonOff class="size-4" />
    </template>
    <template #loading-icon>
      <div>
        <IconLoader2 class="size-4 animate-spin" />
      </div>
    </template>
    <template #close-icon>
      <IconX class="size-4" />
    </template>
  </Sonner>
</template>
