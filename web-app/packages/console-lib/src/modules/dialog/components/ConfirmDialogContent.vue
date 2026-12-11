<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <div class="grid gap-6">
    <div class="grid gap-4">
      <div class="flex flex-col items-center gap-2 text-center">
        <img :src="logoSrc" alt="" class="mb-2" />
        <DialogDescription class="text-foreground text-base font-medium">
          {{ text }}
        </DialogDescription>
        <p v-if="description" class="text-muted-foreground text-sm">
          {{ description }}
        </p>
        <p v-if="hint" class="text-sm font-medium whitespace-pre-wrap">
          {{ hint }}
        </p>
      </div>
      <div v-if="confirmField" class="grid gap-2">
        <Label :for="confirmInputId">{{ confirmField.label }}</Label>
        <Input
          :id="confirmInputId"
          v-model="confirmValue"
          autofocus
          :placeholder="confirmField.placeholder ?? 'Type in value to confirm'"
        />
      </div>
      <slot />
    </div>
    <DialogFooter>
      <DialogClose as-child>
        <Button variant="outline" data-cy="clone-dialog-close-btn">
          {{ cancelText }}
        </Button>
      </DialogClose>
      <Button
        :variant="severity === 'danger' ? 'destructive' : 'default'"
        :disabled="!isConfirmed"
        data-cy="confirm-yes"
        @click="confirm"
      >
        {{ confirmText }}
      </Button>
    </DialogFooter>
  </div>
</template>

<script setup lang="ts">
import { useDialogStore } from '@mergin/lib'
import { computed, ref, useId } from 'vue'
import { useRouter } from 'vue-router'

import { Button } from '@/components/ui/button'
import {
  DialogClose,
  DialogDescription,
  DialogFooter
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

/**
 * Confirmation body for the dialog store (shadcn counterpart of `ConfirmDialog`
 * of @mergin/lib, takes the same props except `message`):
 *
 * dialogStore.show({
 *   component: ConfirmDialogContent,
 *   params: {
 *     props: { text: 'Delete the project?', severity: 'danger', confirmText: 'Delete' },
 *     listeners: { confirm: onDelete },
 *     dialog: { header: 'Delete project' }
 *   }
 * })
 *
 * Confirm closes the dialog and emits `confirm`. For a confirmation declared in a
 * template, use `ConfirmDialog` (keeps open while its action runs).
 */
const props = withDefaults(
  defineProps<{
    text: string
    description?: string
    hint?: string
    severity?: 'primary' | 'danger' | 'warning'
    /** Picture above the text, `auto` follows `severity` */
    logoVariant?: 'auto' | 'primary' | 'danger' | 'warning' | 'negative'
    confirmText?: string
    cancelText?: string
    confirmField?: { label: string; expected: string; placeholder?: string }
  }>(),
  {
    description: undefined,
    hint: undefined,
    severity: 'primary',
    logoVariant: 'auto',
    confirmText: 'Ok',
    cancelText: 'Cancel',
    confirmField: undefined
  }
)

const emit = defineEmits<{ confirm: [] }>()

const dialogStore = useDialogStore()
const confirmInputId = useId()
const confirmValue = ref('')

// trailing slash matters: new URL() resolves relative to the last "/"
const appBase = new URL(
  `${useRouter().options.history.base}/`,
  window.location.origin
)
const logos = {
  primary: 'neutral.svg',
  danger: 'trash.svg',
  warning: 'warning-dialog.svg',
  negative: 'negative.svg'
}

const logoSrc = computed(() => {
  const variant =
    props.logoVariant === 'auto' ? props.severity : props.logoVariant
  return new URL(logos[variant], appBase).href
})

const isConfirmed = computed(
  () =>
    !props.confirmField || props.confirmField.expected === confirmValue.value
)

function confirm() {
  dialogStore.close()
  emit('confirm')
}
</script>
