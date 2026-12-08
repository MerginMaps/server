<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<script setup lang="ts">
import { MerginMapsLogo, useAdminStore } from '@mergin/console-lib'
import { useFormStore, useInstanceStore, useUserStore } from '@mergin/lib'
import { computed, onBeforeUnmount, reactive, ref, useId } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const adminStore = useAdminStore()
const formStore = useFormStore()
const userStore = useUserStore()
const instanceStore = useInstanceStore()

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
  const branding = instanceStore.configData?.['dashboard_logo_url'] as string
  return branding && !brandingLogoFailed.value ? branding : undefined
})

async function onSubmit() {
  formStore.clearErrors({ componentId })
  loading.value = true
  try {
    // errors are handled by the store (form errors / notifications)
    await adminStore.adminLogin({
      data: {
        login: state.login.trim(),
        password: state.password.trim()
      },
      currentRoute: route,
      componentId
    } as never)
  } finally {
    loading.value = false
  }

  if (userStore.isSuperUser) {
    const redirect = route.query.redirect
    await router.push(typeof redirect === 'string' ? redirect : '/')
  }
}

onBeforeUnmount(() => {
  formStore.clearErrors({ componentId, keepNotification: true })
})
</script>

<template>
  <main
    class="min-h-screen flex items-center justify-center p-4 bg-light-green dark:bg-default"
  >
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
      <h1 class="text-center text-3xl font-semibold text-highlighted">
        Sign in
      </h1>

      <form class="flex flex-col gap-4" @submit.prevent="onSubmit">
        <UFormField
          label="Username or email"
          name="login"
          :error="errors.login?.[0]"
        >
          <UInput
            v-model="state.login"
            placeholder="Please enter username or email"
            autocomplete="username"
            size="xl"
            variant="outline"
            class="w-full"
            autofocus
          />
        </UFormField>

        <UFormField
          label="Password"
          name="password"
          :error="errors.password?.[0]"
        >
          <UInput
            v-model="state.password"
            :type="passwordVisible ? 'text' : 'password'"
            placeholder="Please enter your password"
            autocomplete="current-password"
            size="xl"
            variant="outline"
            class="w-full"
          >
            <template #trailing>
              <UButton
                color="neutral"
                variant="link"
                size="sm"
                :icon="passwordVisible ? 'i-tabler-eye-off' : 'i-tabler-eye'"
                :aria-label="
                  passwordVisible ? 'Hide password' : 'Show password'
                "
                @click="passwordVisible = !passwordVisible"
              />
            </template>
          </UInput>
        </UFormField>

        <UButton
          type="submit"
          label="Sign in"
          size="xl"
          block
          class="mt-6"
          :loading="loading"
          :disabled="!state.login || !state.password"
        />
      </form>
    </section>
  </main>
</template>
