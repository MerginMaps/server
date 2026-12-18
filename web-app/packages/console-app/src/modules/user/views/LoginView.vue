<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <main class="min-h-screen flex items-center justify-center p-4">
    <header class="fixed top-0 left-0 p-3 md:p-4">
      <img
        v-if="brandingLogo"
        :src="brandingLogo"
        alt="Logo"
        class="h-6 w-auto max-w-[129px] object-contain"
        @error="brandingLogoFailed = true"
      />
      <MerginMapsLogo v-else class="h-6 w-auto" />
    </header>

    <section class="w-full max-w-[480px] flex flex-col gap-4">
      <h1 class="text-center text-3xl font-semibold">Sign in</h1>

      <form class="flex flex-col gap-4" @submit.prevent="onSubmit">
        <div class="grid gap-2">
          <Label for="login">Username or email</Label>
          <Input
            id="login"
            v-model="state.login"
            name="login"
            placeholder="Please enter username or email"
            autocomplete="username"
            :aria-invalid="!!errors.login"
            autofocus
          />
          <p v-if="errors.login" class="text-sm text-destructive">
            {{ errors.login[0] }}
          </p>
        </div>

        <div class="grid gap-2">
          <Label for="password">Password</Label>
          <InputGroup>
            <InputGroupInput
              id="password"
              v-model="state.password"
              name="password"
              :type="passwordVisible ? 'text' : 'password'"
              placeholder="Please enter your password"
              autocomplete="current-password"
              :aria-invalid="!!errors.password"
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
        </div>

        <Button
          type="submit"
          size="lg"
          class="mt-6 w-full"
          :disabled="loading || !state.login || !state.password"
        >
          <Spinner v-if="loading" />
          Sign in
        </Button>
      </form>
    </section>
  </main>
</template>

<script setup lang="ts">
import {
  Button,
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupInput,
  Input,
  Label,
  MerginMapsLogo,
  Spinner,
  useConsoleStore,
  useSessionStore
} from '@mergin/console-lib'
import { useFormStore } from '@mergin/lib'
import { IconEye, IconEyeOff } from '@tabler/icons-vue'
import { computed, onBeforeUnmount, reactive, ref, useId } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const consoleStore = useConsoleStore()
const sessionStore = useSessionStore()
const formStore = useFormStore()

const state = reactive({ login: '', password: '' })
const passwordVisible = ref(false)
const loading = ref(false)

// errors returned from server are stored in @mergin/lib form store by component id
const componentId = useId()
const errors = computed(
  () => formStore.getErrorByComponentId(componentId) ?? {}
)

// custom branding logo (same as in admin-app), fallback to Mergin Maps logo
const brandingLogoFailed = ref(false)
const brandingLogo = computed(() => {
  const branding = consoleStore.config?.['dashboard_logo_url'] as string
  return branding && !brandingLogoFailed.value ? branding : undefined
})

async function onSubmit() {
  formStore.clearErrors({ componentId })
  loading.value = true
  try {
    // errors are handled by the store (form errors / notifications)
    await sessionStore.login({
      data: {
        login: state.login.trim(),
        password: state.password.trim()
      },
      componentId
    })
  } finally {
    loading.value = false
  }

  if (sessionStore.isLoggedIn) {
    const redirect = route.query.redirect
    await router.push(typeof redirect === 'string' ? redirect : '/')
  }
}

onBeforeUnmount(() => {
  formStore.clearErrors({ componentId, keepNotification: true })
})
</script>
