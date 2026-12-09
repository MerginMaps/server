<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <Sheet :open="open" @update:open="(value) => !loading && (open = value)">
    <SheetContent class="w-full sm:max-w-md" data-cy="create-user-sheet">
      <SheetHeader>
        <SheetTitle>Create user</SheetTitle>
        <SheetDescription>
          Create an account the user can sign in with.
        </SheetDescription>
      </SheetHeader>

      <form
        :id="formId"
        class="flex flex-col gap-4 px-4"
        @submit.prevent="onSubmit"
      >
        <div class="grid gap-2">
          <Label for="create-user-email">Email</Label>
          <Input
            id="create-user-email"
            v-model="state.email"
            type="email"
            name="email"
            autocomplete="off"
            placeholder="Enter email"
            :aria-invalid="!!errors.email"
            data-cy="create-user-email"
          />
          <p v-if="errors.email" class="text-sm text-destructive">
            {{ errors.email[0] }}
          </p>
        </div>

        <div class="grid gap-2">
          <Label for="create-user-password">Password</Label>
          <InputGroup>
            <InputGroupInput
              id="create-user-password"
              v-model="state.password"
              name="password"
              :type="passwordVisible ? 'text' : 'password'"
              autocomplete="new-password"
              placeholder="Enter password"
              :aria-invalid="!!errors.password"
              aria-describedby="create-user-password-hint"
              data-cy="create-user-password"
            />
            <InputGroupAddon align="inline-end">
              <InputGroupButton
                size="icon-xs"
                :aria-label="
                  passwordVisible ? 'Hide password' : 'Show password'
                "
                @click="passwordVisible = !passwordVisible"
              >
                <IconEyeOff v-if="passwordVisible" />
                <IconEye v-else />
              </InputGroupButton>
            </InputGroupAddon>
          </InputGroup>
          <p v-if="errors.password" class="text-sm text-destructive">
            {{ errors.password[0] }}
          </p>
          <p
            id="create-user-password-hint"
            class="text-sm text-muted-foreground"
          >
            At least 8 characters, with at least 3 of: lowercase letters,
            uppercase letters, digits and special characters.
          </p>
        </div>
      </form>

      <SheetFooter>
        <Button
          type="submit"
          :form="formId"
          :disabled="loading || !state.email.trim() || !state.password"
          data-cy="create-user-submit"
        >
          <Spinner v-if="loading" />
          Create
        </Button>
        <Button variant="outline" :disabled="loading" @click="open = false">
          Cancel
        </Button>
      </SheetFooter>
    </SheetContent>
  </Sheet>
</template>

<script setup lang="ts">
import { useFormStore } from '@mergin/lib'
import { IconEye, IconEyeOff } from '@tabler/icons-vue'
import { computed, reactive, ref, useId, watch } from 'vue'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupInput
} from '@/components/ui/input-group'
import { Label } from '@/components/ui/label'
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle
} from '@/components/ui/sheet'
import { Spinner } from '@/components/ui/spinner'
import { useConsoleStore } from '@/modules/console/store'

/** Form creating user account (`v-model:open`), emits `created` on success */
const emit = defineEmits<{ created: [] }>()

const open = defineModel<boolean>('open', { default: false })

const consoleStore = useConsoleStore()
const formStore = useFormStore()

const state = reactive({ email: '', password: '' })
const passwordVisible = ref(false)
const loading = ref(false)

// errors returned from server are stored in @mergin/lib form store by component id
const componentId = useId()
const formId = `${componentId}-form`
const errors = computed(
  () => formStore.getErrorByComponentId(componentId) ?? {}
)

// fresh form each time it is opened
watch(open, (value) => {
  if (value) return
  state.email = ''
  state.password = ''
  passwordVisible.value = false
  formStore.clearErrors({ componentId, keepNotification: true })
})

async function onSubmit() {
  formStore.clearErrors({ componentId })
  loading.value = true
  try {
    const created = await consoleStore.createUser({
      data: {
        email: state.email.trim(),
        password: state.password,
        confirm: state.password
      },
      componentId
    })
    if (created) {
      open.value = false
      emit('created')
    }
  } finally {
    loading.value = false
  }
}
</script>
