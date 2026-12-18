<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <Dialog :open="isDialogOpen" @update:open="onOpenChange">
    <DialogContent
      :style="{
        maxWidth: `min(${dialogProps?.maxWidth ?? 500}px, calc(100% - 2rem))`
      }"
      @escape-key-down="preventIfPersistent"
      @interact-outside="preventIfPersistent"
    >
      <DialogHeader>
        <DialogTitle>{{ dialogProps?.header ?? 'Action' }}</DialogTitle>
      </DialogHeader>
      <component
        :is="renderedComponent"
        v-if="renderedComponent"
        v-bind="params?.props"
        v-on="listeners"
      />
    </DialogContent>
  </Dialog>
</template>

<script setup lang="ts">
import { type DialogParams, useDialogStore } from '@mergin/lib'
import { storeToRefs } from 'pinia'
import { computed, shallowRef, watch } from 'vue'

import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle
} from '@/components/ui/dialog'

/**
 * shadcn host of the dialog store from @mergin/lib (replaces PrimeVue `DialogWindows`
 * of @mergin/lib), mount it once in the app. Dialogs are opened by
 * `useDialogStore().show({ component, params })`, the header from `params.dialog`
 * is the dialog title, so the component renders just the body (and its footer).
 */
const dialogStore = useDialogStore()
const { isDialogOpen, component } = storeToRefs(dialogStore)
// built store types narrow params to its initial state, read them as DialogParams
const params = computed(() => dialogStore.params as DialogParams | null)
const dialogProps = computed(
  () => dialogStore.dialogProps as DialogParams['dialog'] | undefined
)

// close() clears `component` at once, keep the last one rendered,
// so the content does not disappear during the closing animation
const renderedComponent = shallowRef(component.value)
watch(component, (value) => {
  if (value) renderedComponent.value = value
})

const listeners = computed(
  () =>
    (params.value?.listeners ?? {}) as Record<
      string,
      (...args: unknown[]) => void
    >
)

function onOpenChange(open: boolean) {
  if (!open) dialogStore.close()
}

// persistent dialog is not closed by escape key or click outside (close button stays)
function preventIfPersistent(event: Event) {
  if (dialogProps.value?.persistent) event.preventDefault()
}
</script>
