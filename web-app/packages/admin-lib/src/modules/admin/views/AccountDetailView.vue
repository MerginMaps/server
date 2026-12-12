<template>
  <admin-layout>
    <app-container>
      <app-section ground>
        <template #header>
          <h1 class="headline-h3">Account details</h1>
        </template>
      </app-section>
    </app-container>
    <template v-if="user">
      <app-container>
        <app-section class="p-4">
          <div class="flex flex-column row-gap-3">
            <div class="flex align-items-center gap-2">
              <PAvatar
                :label="$filters.getAvatar(user?.email, profile?.name)"
                shape="circle"
                :pt="{
                  root: {
                    class: 'font-semibold flex-shrink-0',
                    style: {
                      width: '2.25rem',
                      height: '2.25rem',
                      fontSize: '1rem'
                    }
                  }
                }"
              />
              <h2 class="headline-h2" data-cy="profile-name">
                {{
                  profile?.name
                    ? `${profile.name} (${user?.username})`
                    : user.username
                }}
              </h2>
            </div>
            <p
              class="m-0 paragraph-p6 overflow-wrap-anywhere"
              data-cy="profile-email"
            >
              <i
                v-if="!user?.verified_email"
                v-tooltip.top="{
                  value: 'Email verification status'
                }"
                class="ti ti-alert-circle-filled"
                style="color: var(--grape-color)"
              ></i>
              {{ user?.email }}
            </p>
            <dl
              class="project-view-detail-list paragraph-p5 flex flex-column gap-3"
            >
              <div>
                <dt class="paragraph-p6 opacity-80">User ID</dt>
                <dd class="font-semibold" data-cy="profile-id">
                  <copy-pill :value="user?.id" label="User ID" />
                </dd>
              </div>
              <div>
                <dt class="paragraph-p6 opacity-80">Last signed in</dt>
                <dd class="font-semibold" data-cy="profile-last-signed-in">
                  {{ $filters.date(user.last_signed_in) || '-' }}
                </dd>
              </div>
              <div>
                <dt class="paragraph-p6 opacity-80">Registered</dt>
                <dd class="font-semibold" data-cy="profile-registered">
                  {{ $filters.date(user?.registration_date) }}
                </dd>
              </div>
            </dl>
          </div>
        </app-section>
      </app-container>
      <slot name="additionalContent" />
      <app-container v-if="userStore.loggedUser?.id !== user?.id">
        <app-section>
          <template #title>Advanced</template>

          <app-settings :items="settingsItems">
            <template #notifications>
              <div class="flex-shrink-0 paragraph-p1">
                <PInputSwitch
                  :model-value="profile?.receive_notifications"
                  disabled
                />
              </div>
            </template>
            <template #adminAccess>
              <div class="flex-shrink-0 paragraph-p1" style="min-width: 12rem">
                <app-dropdown
                  data-cy="account-console-permission"
                  :options="consolePermissionOptions"
                  :disabled="!canChangeConsolePermission"
                  v-model="consolePermission"
                />
              </div>
            </template>
            <template #accountActivation>
              <div class="flex-shrink-0">
                <PButton
                  @click="changeStatusDialog"
                  :disabled="!adminStore.canWriteConsole"
                  :severity="user?.active ? 'warning' : 'secondary'"
                  :label="
                    user?.active ? 'Deactivate account' : 'Activate account'
                  "
                  class="w-auto mr-1"
                />
              </div>
            </template>
            <template #deleteAccount>
              <div class="flex-shrink-0">
                <PButton
                  @click="confirmDeleteUser"
                  :disabled="
                    !adminStore.canWriteConsole || !!user?.console_permission
                  "
                  severity="danger"
                  data-cy="profile-close-account-btn"
                  label="Delete account"
                />
              </div>
            </template>
          </app-settings>
        </app-section>
      </app-container>
    </template>
  </admin-layout>
</template>

<script setup lang="ts">
import {
  ConfirmDialog,
  useDialogStore,
  AppSection,
  AppContainer,
  ConfirmDialogProps,
  AppSettings,
  AppSettingsItemConfig,
  AppDropdown,
  ConsolePermission,
  DropdownOption,
  useUserStore
} from '@mergin/lib'
import { computed, onMounted, watch, watchEffect } from 'vue'
import { useRoute } from 'vue-router'

import CopyPill from '@/common/components/CopyPill.vue'
import AdminLayout from '@/modules/admin/components/AdminLayout.vue'
import { getAdminTitle } from '@/modules/admin/routes'
import { useAdminStore } from '@/modules/admin/store'

const route = useRoute()
const adminStore = useAdminStore()
const dialogStore = useDialogStore()
const userStore = useUserStore()

const settingsItems = computed<AppSettingsItemConfig[]>(() => [
  {
    key: 'notifications',
    title: 'Receive notifications',
    description: profile?.value?.receive_notifications
      ? 'User has enabled receiving notifications'
      : 'User has disabled notifications.'
  },
  {
    key: 'adminAccess',
    title: 'Access to admin panel',
    description: !user.value?.console_permission
      ? 'User does not have access to the admin panel.'
      : user.value.console_permission === 'write'
      ? 'User can view and manage all users and projects in the admin panel.'
      : 'User can view all users and projects in the admin panel, but cannot change them.'
  },
  {
    key: 'accountActivation',
    title: 'Account activation',
    description: user?.value?.active
      ? "The user's account is currently active. Deactivation will lead to a temporary ban from Mergin Maps usage."
      : "The user's account is currently inactive. Activating it will allow access to Mergin Maps."
  },
  {
    key: 'deleteAccount',
    title: 'Delete account',
    description: user.value?.console_permission
      ? 'Remove access to the admin panel before deleting this user.'
      : 'Deleting this user will remove them and all their data. This action cannot be undone.'
  }
])

const user = computed(() => adminStore.user)
const profile = computed(() => adminStore.user?.profile)
const routeUsername = computed(() => route?.params?.username)

const fetchProfile = (username: string) => {
  adminStore.user = null
  adminStore.fetchUserByName({ username })
}

watchEffect(() => {
  // We need to handle the title separately, as the account's email is not
  // available in the route and only loads after the profile is fetched
  if (user.value?.email) {
    document.title = getAdminTitle(route, {
      accountEmail: user.value.email
    })?.[0]
  }
})

watch(
  routeUsername,
  (username) => {
    if (username) {
      fetchProfile(username as string)
    }
  },
  { immediate: true }
)

const changeStatusDialog = () => {
  const props: ConfirmDialogProps = user.value.active
    ? {
        confirmText: 'Deactivate',
        severity: 'warning',
        text: 'Do you really want deactivate this account?',
        description:
          'Deactivating this account will lead to a temporary ban from Mergin Maps usage.'
      }
    : {
        text: 'Do you really want activate this account?',
        confirmText: 'Activate'
      }
  const dialog = { header: 'User activation' }
  const listeners = {
    confirm: async () => {
      await adminStore.updateUser({
        username: user.value.username,
        data: {
          active: !user.value.active
        }
      })
    }
  }
  dialogStore.show({
    component: ConfirmDialog,
    params: {
      props,
      listeners,
      dialog
    }
  })
}

const confirmDeleteUser = () => {
  const props: ConfirmDialogProps = {
    text: `Are you sure you want to permanently delete this account?`,
    description: `Deleting this user will remove them
      and all their data. This action cannot be undone. Type in username to confirm:`,
    hint: user.value.username,
    confirmText: 'Delete permanently',
    confirmField: {
      label: 'Username',
      expected: user.value.username
    },
    severity: 'danger'
  }
  const listeners = {
    confirm: async () =>
      await adminStore.deleteUser({ username: user.value.username })
  }
  dialogStore.show({
    component: ConfirmDialog,
    params: { props, listeners, dialog: { header: 'Delete user' } }
  })
}

const NO_CONSOLE_ACCESS = 'none'
const consolePermissionOptions: DropdownOption[] = [
  { label: 'No access', value: NO_CONSOLE_ACCESS },
  {
    label: 'Read only',
    value: 'read',
    description: 'Can view all users and projects'
  },
  {
    label: 'Read and write',
    value: 'write',
    description: 'Can view and manage all users and projects'
  }
]

const canChangeConsolePermission = computed(
  () =>
    adminStore.canWriteConsole &&
    !!adminStore.consoleConfig?.enable_superadmin_assignment &&
    !!user.value?.active
)

/** Selected value is applied only after confirmation, so getter always reflects stored user */
const consolePermission = computed<string>({
  get: () => user.value?.console_permission ?? NO_CONSOLE_ACCESS,
  set: (value) => {
    if (value !== consolePermission.value) {
      confirmConsolePermission(
        value === NO_CONSOLE_ACCESS ? null : (value as ConsolePermission)
      )
    }
  }
})

const confirmConsolePermission = (permission: ConsolePermission | null) => {
  const props: ConfirmDialogProps = permission
    ? {
        text: `Are you sure to grant ${
          permission === 'write' ? 'read and write' : 'read-only'
        } access to admin panel to this user?`,
        description:
          permission === 'write'
            ? 'This person will have full management access to all data on the server. They will see all users and projects and can update or remove them.'
            : 'This person will see all users and projects on the server, but will not be able to change them.',
        hint: user.value.username,
        confirmText: 'Grant access',
        confirmField: {
          label: 'Username',
          expected: user.value.username
        },
        severity: 'warning'
      }
    : {
        text: `Are you sure you want to revoke access to admin panel to this user?`,
        description: `This person will no longer have access to the admin panel.`,
        hint: user.value.username,
        confirmText: 'Revoke access',
        confirmField: {
          label: 'Username',
          expected: user.value.username
        },
        severity: 'danger'
      }
  const listeners = {
    confirm: async () =>
      await adminStore.updateConsolePermission({
        username: user.value.username,
        permission
      })
  }
  dialogStore.show({
    component: ConfirmDialog,
    params: { props, listeners, dialog: { header: 'Admin panel access' } }
  })
}

onMounted(() => {
  if (!adminStore.consoleConfig) {
    adminStore.fetchConsoleConfig()
  }
})
</script>

<style lang="scss" scoped>
h2 {
  color: var(--text-color);
}

.project-view-detail-list {
  max-width: 640px;
  width: 100%;
}
</style>
