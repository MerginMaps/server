<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <AlertDialog
    :open="open"
    @update:open="(value) => !running && (open = value)"
  >
    <AlertDialogContent>
      <AlertDialogHeader>
        <AlertDialogTitle>{{ title }}</AlertDialogTitle>
        <AlertDialogDescription v-if="description || $slots.default">
          <slot>{{ description }}</slot>
        </AlertDialogDescription>
      </AlertDialogHeader>
      <AlertDialogFooter>
        <AlertDialogCancel :disabled="running">{{
          cancelText
        }}</AlertDialogCancel>
        <!-- not AlertDialogAction: dialog stays open while action runs -->
        <Button
          :variant="variant"
          :disabled="running"
          data-cy="confirm-dialog-confirm"
          @click="onConfirm"
        >
          <Spinner v-if="running" />
          {{ confirmText }}
        </Button>
      </AlertDialogFooter>
    </AlertDialogContent>
  </AlertDialog>
</template>

<script setup lang="ts">
import { ref } from 'vue'

import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'

/**
 * Confirmation of an action (`v-model:open`). Runs `action` on confirm and
 * closes when it is done, description can be given as default slot.
 */
const props = withDefaults(
  defineProps<{
    title: string
    description?: string
    confirmText?: string
    cancelText?: string
    variant?: 'default' | 'destructive'
    action: () => unknown | Promise<unknown>
  }>(),
  {
    description: undefined,
    confirmText: 'Confirm',
    cancelText: 'Cancel',
    variant: 'default'
  }
)

const open = defineModel<boolean>('open', { default: false })
const running = ref(false)

async function onConfirm() {
  running.value = true
  try {
    await props.action()
    open.value = false
  } finally {
    running.value = false
  }
}
</script>
