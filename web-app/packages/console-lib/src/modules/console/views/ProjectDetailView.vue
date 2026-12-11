<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <DetailLayout :loading="loading">
    <template #back>
      <RouterLink :to="{ name: ConsoleRoutes.PROJECTS }">
        <IconArrowLeft />
        Projects
      </RouterLink>
    </template>

    <template v-if="project" #title>
      <span data-cy="project-name">
        <template v-if="showNamespace"
          ><slot name="namespace" :project="project">{{
            project.workspace
          }}</slot>
          / </template
        >{{ project.name }}
      </span>
    </template>

    <template v-if="project && !project.removed_at" #actions>
      <!-- files, history and downloads are in dashboard, console and dashboard share session -->
      <Button v-if="dashboardUrl" variant="outline" as-child>
        <a
          :href="dashboardUrl"
          target="_blank"
          rel="noopener"
          data-cy="project-dashboard"
        >
          <IconExternalLink />
          Open in dashboard
        </a>
      </Button>
      <Tooltip v-else>
        <TooltipTrigger as-child>
          <!-- disabled button does not trigger tooltip, wrapper does -->
          <span tabindex="0">
            <Button variant="outline" disabled data-cy="project-dashboard">
              <IconExternalLink />
              Open in dashboard
            </Button>
          </span>
        </TooltipTrigger>
        <TooltipContent
          >Base URL of the server is not configured</TooltipContent
        >
      </Tooltip>
    </template>

    <template v-if="project">
      <Alert
        v-if="project.removed_at"
        variant="destructive"
        data-cy="project-removal-alert"
      >
        <IconAlertTriangle />
        <AlertTitle>This project is scheduled for removal</AlertTitle>
        <AlertDescription>
          <p>
            Removed {{ dateUtils.formatDateTime(project.removed_at) }}
            <template v-if="project.removed_by">
              by {{ project.removed_by }}</template
            >.
          </p>
          <Button
            v-if="canWrite"
            variant="outline"
            size="sm"
            class="mt-2"
            :disabled="restoring"
            data-cy="project-restore"
            @click="restore"
          >
            <Spinner v-if="restoring" />
            Restore project
          </Button>
        </AlertDescription>
      </Alert>

      <Card>
        <CardContent>
          <dl
            class="grid gap-x-6 gap-y-4 text-sm sm:grid-cols-2 lg:grid-cols-3"
            data-cy="project-details"
          >
            <div class="flex flex-col gap-1">
              <dt class="text-muted-foreground">Project ID</dt>
              <dd class="font-semibold" data-cy="project-id">
                <CopyPill :value="project.id" label="Project ID" />
              </dd>
            </div>
            <div class="flex flex-col gap-1">
              <dt class="text-muted-foreground">Version</dt>
              <dd class="font-semibold" data-cy="project-version">
                {{ project.version }}
              </dd>
            </div>
            <div class="flex flex-col gap-1">
              <dt class="text-muted-foreground">Disk usage</dt>
              <dd class="font-semibold" data-cy="project-disk-usage">
                {{ numberUtils.formatFileSize(project.disk_usage) }}
              </dd>
            </div>
            <div class="flex flex-col gap-1">
              <dt class="text-muted-foreground">Created</dt>
              <dd class="font-semibold" data-cy="project-created">
                {{ dateUtils.formatDateTime(project.created) }}
              </dd>
            </div>
            <div class="flex flex-col gap-1">
              <dt class="text-muted-foreground">Updated</dt>
              <dd class="font-semibold" data-cy="project-updated">
                {{ dateUtils.formatDateTime(project.updated) }}
              </dd>
            </div>
          </dl>
        </CardContent>
      </Card>

      <!-- edition specific content -->
      <slot :project="project" />

      <section class="flex flex-col gap-3" data-cy="project-settings">
        <h2 class="text-lg font-semibold">Advanced</h2>
        <Card class="gap-0 divide-y py-0">
          <SettingsItem
            v-slot="{ id }"
            title="Public project"
            description="The project will be visible to everyone if it is marked as public."
          >
            <Switch :id="id" :model-value="!!project.public" disabled />
          </SettingsItem>
          <SettingsItem
            v-slot="{ id }"
            title="Delete project"
            description="Deleting this project will remove it and all its data. This action cannot be undone."
          >
            <Button
              :id="id"
              variant="destructive"
              :disabled="!canWrite"
              data-cy="project-delete-btn"
              @click="confirmDelete"
            >
              Delete project
            </Button>
          </SettingsItem>
        </Card>
      </section>
    </template>

    <Empty v-else data-cy="project-not-found">
      <EmptyHeader>
        <EmptyTitle>Project not found</EmptyTitle>
        <EmptyDescription>
          The project does not exist or it could not be loaded.
        </EmptyDescription>
      </EmptyHeader>
    </Empty>
  </DetailLayout>
</template>

<script setup lang="ts">
import { dateUtils, numberUtils, useDialogStore } from '@mergin/lib'
import {
  IconAlertTriangle,
  IconArrowLeft,
  IconExternalLink
} from '@tabler/icons-vue'
import { storeToRefs } from 'pinia'
import { computed, onUnmounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import { CopyPill } from '@/common/components'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle
} from '@/components/ui/empty'
import { Spinner } from '@/components/ui/spinner'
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
 * Project detail (shared by console apps): info, link to dashboard, restore of project
 * scheduled for removal and deletion. Changes need console write permission.
 * Project data (files, history) are not in console, they are opened in dashboard.
 * Default slot (with `project`) adds edition specific content above the settings,
 * `namespace` slot replaces workspace name in title (e.g. link to workspace detail).
 */
withDefaults(
  defineProps<{
    /** Shows workspace in title (servers with more workspaces) */
    showNamespace?: boolean
  }>(),
  { showNamespace: false }
)

const route = useRoute()
const dialogStore = useDialogStore()
const consoleStore = useConsoleStore()
const { project, config } = storeToRefs(consoleStore)
const { canWrite } = storeToRefs(useSessionStore())

const loading = ref(true)
const restoring = ref(false)

async function fetchProject(projectId: string) {
  loading.value = true
  // store resets project, never shows previously opened one
  await consoleStore.fetchProject({ projectId })
  loading.value = false
}

watch(
  () => route.params.id as string | undefined,
  (id) => id && fetchProject(id),
  { immediate: true }
)

onUnmounted(() => {
  consoleStore.project = undefined
})

const dashboardUrl = computed(() => {
  const baseUrl = config.value?.mergin_base_url?.replace(/\/$/, '')
  if (!baseUrl || !project.value) return undefined
  const { workspace, name } = project.value
  return `${baseUrl}/projects/${encodeURIComponent(
    workspace
  )}/${encodeURIComponent(name)}`
})

async function restore() {
  const { id } = project.value
  restoring.value = true
  try {
    await consoleStore.restoreProject({ projectId: id })
    await fetchProject(id)
  } finally {
    restoring.value = false
  }
}

function confirmDelete() {
  const { id, name } = project.value
  dialogStore.show({
    component: ConfirmDialogContent,
    params: {
      props: {
        text: 'Are you sure you want to permanently delete this project?',
        description:
          'Deleting this project will remove it and all its data. This action cannot be undone. Type in project name to confirm:',
        hint: name,
        severity: 'danger',
        confirmText: 'Delete permanently',
        confirmField: { label: 'Project name', expected: name }
      },
      listeners: {
        confirm: () => consoleStore.deleteProject({ projectId: id })
      },
      dialog: { header: 'Delete project' }
    }
  })
}
</script>
