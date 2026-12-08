<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <admin-layout>
    <app-container>
      <app-section ground>
        <template #header>
          <h1 class="headline-h3">Project details</h1>
        </template>
        <template #headerActions>
          <slot name="action-button"></slot>
          <PButton
            v-if="project && !project.removed_at"
            severity="secondary"
            @click="openDashboard"
            data-cy="project-dashboard"
            icon="ti ti-external-link"
            label="Open in dashboard"
          />
        </template>
      </app-section>
    </app-container>

    <template v-if="project">
      <app-container>
        <app-section class="p-4">
          <div class="flex flex-column row-gap-3">
            <h2 class="headline-h2" data-cy="project-name">
              <template v-if="showWorkspaceName"
                ><router-link
                  class="workspace-name-link"
                  v-tooltip.top="'Open workspace detail'"
                  :to="{
                    name: 'adminWorkspace',
                    params: { id: project.workspace_id }
                  }"
                >
                  {{ project.workspace }}
                </router-link>
                / </template
              >{{ project.name }}
            </h2>
            <dl
              class="project-view-detail-list paragraph-p5 flex flex-column gap-3"
            >
              <div>
                <dt class="paragraph-p6 opacity-80">Project ID</dt>
                <dd class="font-semibold" data-cy="project-id">
                  <copy-pill :value="project.id" label="Project ID" />
                </dd>
              </div>
              <div>
                <dt class="paragraph-p6 opacity-80">Version</dt>
                <dd class="font-semibold" data-cy="project-version">
                  {{ project.version }}
                </dd>
              </div>
              <div>
                <dt class="paragraph-p6 opacity-80">Created</dt>
                <dd class="font-semibold" data-cy="project-created">
                  {{ $filters.datetime(project.created) }}
                </dd>
              </div>
              <div>
                <dt class="paragraph-p6 opacity-80">Updated</dt>
                <dd class="font-semibold" data-cy="project-updated">
                  {{ $filters.datetime(project.updated) }}
                </dd>
              </div>
              <div>
                <dt class="paragraph-p6 opacity-80">Disk usage</dt>
                <dd class="font-semibold" data-cy="project-disk-usage">
                  {{ $filters.filesize(project.disk_usage, 'MB') }}
                </dd>
              </div>
              <div v-if="project.removed_at">
                <dt class="paragraph-p6 opacity-80">Removed</dt>
                <dd class="font-semibold" data-cy="project-removed">
                  {{ $filters.datetime(project.removed_at) }}
                  <template v-if="project.removed_by">
                    by {{ project.removed_by }}</template
                  >
                </dd>
              </div>
            </dl>
          </div>
        </app-section>
      </app-container>
      <project-settings-view />
    </template>
  </admin-layout>
</template>

<script setup lang="ts">
import { AppSection, AppContainer } from '@mergin/lib'
import { computed, watch, watchEffect } from 'vue'
import { useRouter, useRoute } from 'vue-router'

import CopyPill from '@/common/components/CopyPill.vue'
import AdminLayout from '@/modules/admin/components/AdminLayout.vue'
import { getAdminTitle } from '@/modules/admin/routes'
import { useAdminStore } from '@/modules/admin/store'
import ProjectSettingsView from '@/modules/admin/views/ProjectSettingsView.vue'

const route = useRoute()
const router = useRouter()
const adminStore = useAdminStore()

const project = computed(() => adminStore.project)
const routeProjectId = computed(() => route?.params?.id as string)
// TODO: prevent hardcoded route names from hasRoute checks
const showWorkspaceName = computed(
  () => router.hasRoute('adminWorkspace') && project.value?.workspace_id
)

watch(
  routeProjectId,
  (id) => {
    if (id) {
      adminStore.fetchProject({ projectId: id })
    }
  },
  { immediate: true }
)

watchEffect(() => {
  // project name is not in the route, title is set once project is fetched
  if (project.value?.name) {
    document.title = getAdminTitle(route, {
      projectName: project.value.name
    })?.[0]
  }
})

/** Project data (files, history, downloads) are available in dashboard, console and dashboard share session */
function openDashboard() {
  const baseUrl =
    adminStore.consoleConfig?.mergin_base_url?.replace(/\/$/, '') ?? ''
  window.open(
    `${baseUrl}/projects/${project.value?.workspace}/${project.value?.name}`,
    '_blank'
  )
}
</script>

<style lang="scss" scoped>
h2 {
  color: var(--text-color);
}

.project-view-detail-list {
  max-width: 640px;
  width: 100%;
}

.workspace-name-link {
  text-decoration: underline dotted;
  text-underline-offset: 3px;
  color: inherit;
}
</style>
