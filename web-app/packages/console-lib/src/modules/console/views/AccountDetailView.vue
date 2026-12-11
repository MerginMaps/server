<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <DetailLayout :loading="loading">
    <template #back>
      <RouterLink :to="{ name: ConsoleRoutes.ACCOUNTS }">
        <IconArrowLeft />
        Accounts
      </RouterLink>
    </template>

    <template v-if="user" #title>
      <span class="flex items-center gap-3">
        <Avatar class="size-9">
          <AvatarFallback class="text-base">{{ initials }}</AvatarFallback>
        </Avatar>
        <span data-cy="profile-name">
          {{
            user.profile?.name
              ? `${user.profile.name} (${user.username})`
              : user.username
          }}
        </span>
      </span>
    </template>
    <template v-if="user" #description>
      <span class="inline-flex items-center gap-1.5 break-all">
        <Tooltip v-if="!user.verified_email">
          <TooltipTrigger as-child>
            <IconAlertCircleFilled
              class="size-4 shrink-0 text-destructive"
              aria-label="Email is not verified"
              data-cy="profile-email-unverified"
            />
          </TooltipTrigger>
          <TooltipContent>Email is not verified</TooltipContent>
        </Tooltip>
        <span data-cy="profile-email">{{ user.email }}</span>
      </span>
    </template>

    <template v-if="user">
      <Card>
        <CardContent>
          <dl
            class="grid gap-x-6 gap-y-4 text-sm sm:grid-cols-2 lg:grid-cols-3"
            data-cy="profile-details"
          >
            <div class="flex flex-col gap-1">
              <dt class="text-muted-foreground">User ID</dt>
              <dd class="font-semibold" data-cy="profile-id">
                <CopyPill :value="user.id" label="User ID" />
              </dd>
            </div>
            <div class="flex flex-col gap-1">
              <dt class="text-muted-foreground">Last signed in</dt>
              <dd class="font-semibold" data-cy="profile-last-signed-in">
                {{ dateUtils.formatDate(user.last_signed_in) || '-' }}
              </dd>
            </div>
            <div class="flex flex-col gap-1">
              <dt class="text-muted-foreground">Registered</dt>
              <dd class="font-semibold" data-cy="profile-registered">
                {{ dateUtils.formatDate(user.registration_date) }}
              </dd>
            </div>
          </dl>
        </CardContent>
      </Card>

      <!-- edition specific content (e.g. workspaces of the account) -->
      <slot :user="user" />

      <section
        v-if="!isSignedInUser"
        class="flex flex-col gap-3"
        data-cy="profile-settings"
      >
        <h2 class="text-lg font-semibold">Advanced</h2>
        <Card class="gap-0 divide-y py-0">
          <SettingsItem
            v-slot="{ id }"
            title="Receive notifications"
            :description="
              user.profile?.receive_notifications
                ? 'User has enabled receiving notifications.'
                : 'User has disabled notifications.'
            "
          >
            <Switch
              :id="id"
              :model-value="!!user.profile?.receive_notifications"
              disabled
            />
          </SettingsItem>
          <SettingsItem
            v-slot="{ id }"
            title="Access to console"
            :description="consolePermissionDescription"
          >
            <Select
              v-model="consolePermission"
              :disabled="!canChangeConsolePermission"
            >
              <SelectTrigger
                :id="id"
                class="w-44"
                data-cy="account-console-permission"
              >
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem
                  v-for="option in consolePermissionOptions"
                  :key="option.value"
                  :value="option.value"
                >
                  {{ option.label }}
                </SelectItem>
              </SelectContent>
            </Select>
          </SettingsItem>
          <SettingsItem
            v-slot="{ id }"
            title="Account activation"
            :description="
              user.active
                ? 'The user\'s account is currently active. Deactivation will lead to a temporary ban from Mergin Maps usage.'
                : 'The user\'s account is currently inactive. Activating it will allow access to Mergin Maps.'
            "
          >
            <Button
              :id="id"
              :variant="user.active ? 'outline' : 'default'"
              :disabled="!canWrite"
              data-cy="profile-status"
              @click="confirmStatusChange"
            >
              {{ user.active ? 'Deactivate account' : 'Activate account' }}
            </Button>
          </SettingsItem>
          <SettingsItem
            v-slot="{ id }"
            title="Delete account"
            :description="
              user.console_permission
                ? 'Remove access to the console before deleting this user.'
                : 'Deleting this user will remove them and all their data. This action cannot be undone.'
            "
          >
            <Button
              :id="id"
              variant="destructive"
              :disabled="!canWrite || !!user.console_permission"
              data-cy="profile-close-account-btn"
              @click="confirmDelete"
            >
              Delete account
            </Button>
          </SettingsItem>
        </Card>
      </section>
    </template>

    <Empty v-else data-cy="profile-not-found">
      <EmptyHeader>
        <EmptyTitle>Account not found</EmptyTitle>
        <EmptyDescription>
          The account does not exist or it could not be loaded.
        </EmptyDescription>
      </EmptyHeader>
    </Empty>
  </DetailLayout>
</template>

<script setup lang="ts">
import { dateUtils, merginUtils, useDialogStore } from '@mergin/lib'
import { IconAlertCircleFilled, IconArrowLeft } from '@tabler/icons-vue'
import { storeToRefs } from 'pinia'
import { computed, onUnmounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import type { ConsolePermission } from '@/modules/session/types'

import { CopyPill } from '@/common/components'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle
} from '@/components/ui/empty'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select'
import { Switch } from '@/components/ui/switch'
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger
} from '@/components/ui/tooltip'
import SettingsItem from '@/modules/console/components/SettingsItem.vue'
import { ConsoleRoutes } from '@/modules/console/routes'
import { useConsoleStore } from '@/modules/console/store'
import { ConfirmDialogContent } from '@/modules/dialog'
import { DetailLayout } from '@/modules/layout/components'
import { useSessionStore } from '@/modules/session/store'

/**
 * Account detail (shared by console apps): info, notifications, console access,
 * activation and deletion. Changes need console write permission, own account has no settings.
 * Default slot (with `user`) adds edition specific content above the settings.
 */
const route = useRoute()
const dialogStore = useDialogStore()
const consoleStore = useConsoleStore()
const { user, config } = storeToRefs(consoleStore)
const sessionStore = useSessionStore()
const { canWrite } = storeToRefs(sessionStore)

const loading = ref(true)

watch(
  () => route.params.username as string | undefined,
  async (username) => {
    if (!username) return
    // never show previously opened account
    consoleStore.user = null
    loading.value = true
    await consoleStore.fetchUserByName({ username })
    loading.value = false
  },
  { immediate: true }
)

onUnmounted(() => {
  consoleStore.user = null
})

const isSignedInUser = computed(() => sessionStore.user?.id === user.value?.id)

const initials = computed(() =>
  merginUtils.getAvatar(user.value?.email ?? '', user.value?.profile?.name)
)

function confirmStatusChange() {
  const active = user.value.active
  dialogStore.show({
    component: ConfirmDialogContent,
    params: {
      props: active
        ? {
            text: 'Do you really want to deactivate this account?',
            description:
              'Deactivating this account will lead to a temporary ban from Mergin Maps usage.',
            severity: 'warning',
            confirmText: 'Deactivate'
          }
        : {
            text: 'Do you really want to activate this account?',
            confirmText: 'Activate'
          },
      listeners: {
        confirm: () =>
          consoleStore.updateUser({
            username: user.value.username,
            data: { active: !active }
          })
      },
      dialog: { header: 'User activation' }
    }
  })
}

function confirmDelete() {
  const { username } = user.value
  dialogStore.show({
    component: ConfirmDialogContent,
    params: {
      props: {
        text: 'Are you sure you want to permanently delete this account?',
        description:
          'Deleting this user will remove them and all their data. This action cannot be undone. Type in username to confirm:',
        hint: username,
        severity: 'danger',
        confirmText: 'Delete permanently',
        confirmField: { label: 'Username', expected: username }
      },
      listeners: {
        confirm: () => consoleStore.deleteUser({ username })
      },
      dialog: { header: 'Delete user' }
    }
  })
}

const NO_CONSOLE_ACCESS = 'none'
const consolePermissionOptions = [
  { label: 'No access', value: NO_CONSOLE_ACCESS },
  { label: 'Read only', value: 'read' },
  { label: 'Read and write', value: 'write' }
]

const consolePermissionDescription = computed(() => {
  switch (user.value?.console_permission) {
    case 'write':
      return 'User can view and manage all users and projects in the console.'
    case 'read':
      return 'User can view all users and projects in the console, but cannot change them.'
    default:
      return 'User does not have access to the console.'
  }
})

const canChangeConsolePermission = computed(
  () =>
    canWrite.value &&
    !!config.value?.enable_superadmin_assignment &&
    !!user.value?.active
)

/** Selected value is applied only after confirmation, so getter always reflects stored user */
const consolePermission = computed<string>({
  get: () => user.value?.console_permission ?? NO_CONSOLE_ACCESS,
  set: (value) => {
    if (value === consolePermission.value) return
    confirmConsolePermission(
      value === NO_CONSOLE_ACCESS ? null : (value as ConsolePermission)
    )
  }
})

function confirmConsolePermission(permission: ConsolePermission | null) {
  const { username } = user.value
  dialogStore.show({
    component: ConfirmDialogContent,
    params: {
      props: permission
        ? {
            text: `Are you sure to grant ${
              permission === 'write' ? 'read and write' : 'read-only'
            } access to the console to this user?`,
            description:
              permission === 'write'
                ? 'This person will have full management access to all data on the server. They will see all users and projects and can update or remove them.'
                : 'This person will see all users and projects on the server, but will not be able to change them.',
            hint: username,
            severity: 'warning',
            confirmText: 'Grant access',
            confirmField: { label: 'Username', expected: username }
          }
        : {
            text: 'Are you sure you want to revoke access to the console from this user?',
            description:
              'This person will no longer have access to the console.',
            hint: username,
            severity: 'danger',
            confirmText: 'Revoke access',
            confirmField: { label: 'Username', expected: username }
          },
      listeners: {
        confirm: () =>
          consoleStore.updateConsolePermission({ username, permission })
      },
      dialog: { header: 'Console access' }
    }
  })
}
</script>
