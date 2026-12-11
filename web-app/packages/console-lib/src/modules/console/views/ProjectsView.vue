<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <TableLayout
    v-model:search="search"
    :search-placeholder="
      showNamespace
        ? 'Search by workspace name or project name'
        : 'Search projects'
    "
    search-data-cy="projects-search"
    :count="
      projects.loading && !projects.items.length ? undefined : projects.count
    "
    @search="onSearch"
  >
    <template #title>Projects</template>
    <DataTable
      v-model:sorting="sorting"
      v-model:pagination="pagination"
      :columns="columns"
      :data="projects.items"
      :row-count="projects.count"
      :loading="projects.loading"
      :page-size-options="options.perPageOptions"
      :get-row-id="(row) => row.id"
      :row-class="
        (row) => ['relative', row.removed_at ? 'text-muted-foreground' : '']
      "
      data-cy="projects-table"
    >
      <template #pagination-start>
        <Button
          variant="ghost"
          size="icon-sm"
          aria-label="Refresh"
          :disabled="projects.loading"
          @click="onRefresh"
        >
          <IconRefresh />
        </Button>
      </template>
      <template #empty>
        <span class="text-muted-foreground">
          {{ search ? 'No projects match your search.' : 'No projects yet.' }}
        </span>
      </template>
    </DataTable>
  </TableLayout>

  <ConfirmDialog
    v-model:open="restoreDialogOpen"
    title="Restore project"
    confirm-text="Restore"
    :action="restore"
  >
    Are you sure to restore project
    <span class="font-medium text-foreground">
      {{ restoreItem?.workspace }}/{{ restoreItem?.name }}</span
    >?
  </ConfirmDialog>
</template>

<script setup lang="ts">
import { dateUtils, numberUtils } from '@mergin/lib'
import { IconRefresh } from '@tabler/icons-vue'
import { storeToRefs } from 'pinia'
import { computed, h, ref } from 'vue'
import { RouterLink } from 'vue-router'

import ConfirmDialog from '@/common/components/ConfirmDialog.vue'
import {
  ColumnDef,
  DataTable,
  useServerDataTable
} from '@/common/components/data-table'
import { Button } from '@/components/ui/button'
import { ConsoleRoutes } from '@/modules/console/routes'
import { useConsoleStore } from '@/modules/console/store'
import { ConsoleProjectListItem } from '@/modules/console/types'
import { TableLayout } from '@/modules/layout/components'
import { useSessionStore } from '@/modules/session/store'

/** All server projects, including those scheduled for removal (shared by console apps) */
const props = withDefaults(
  defineProps<{
    /** Shows workspace column (servers with more workspaces) */
    showNamespace?: boolean
  }>(),
  { showNamespace: false }
)

const consoleStore = useConsoleStore()
const { projects } = storeToRefs(consoleStore)
const { canWrite } = storeToRefs(useSessionStore())

const {
  search,
  options,
  sorting,
  pagination,
  setFetchFn,
  initFromQuery,
  doFetch,
  onSearch,
  onRefresh
} = useServerDataTable({ defaultSortBy: 'updated', defaultSortDesc: true })

setFetchFn((signal) => {
  consoleStore.getProjects({
    params: { ...options, like: search.value },
    signal
  })
})

/** Relative time with full date in tooltip */
const timeDiffCell = (value?: string) =>
  value
    ? h(
        'span',
        { title: dateUtils.formatDateTime(value) },
        dateUtils.formatTimeDiff(value)
      )
    : null

const restoreDialogOpen = ref(false)
const restoreItem = ref<ConsoleProjectListItem | null>(null)

function confirmRestore(item: ConsoleProjectListItem) {
  restoreItem.value = item
  restoreDialogOpen.value = true
}

async function restore() {
  await consoleStore.restoreProject({ projectId: restoreItem.value.id })
  doFetch()
}

const columns = computed<ColumnDef<ConsoleProjectListItem>[]>(() => [
  ...(props.showNamespace
    ? [{ accessorKey: 'workspace', header: 'Workspace' }]
    : []),
  {
    accessorKey: 'name',
    header: 'Name',
    cell: ({ row }) =>
      h(
        RouterLink,
        {
          to: {
            name: ConsoleRoutes.PROJECT,
            params: { id: row.original.id }
          },
          // stretched over the row (`relative`), the whole row opens the detail
          // as a real link (new tab, middle click, keyboard focus)
          class: 'font-medium hover:underline outline-none after:absolute after:inset-0 focus-visible:after:ring-2 focus-visible:after:ring-ring focus-visible:after:ring-inset',
          'data-cy': 'project-link'
        },
        () => row.original.name
      )
  },
  {
    accessorKey: 'updated',
    header: 'Last update',
    cell: ({ row }) => timeDiffCell(row.original.updated)
  },
  {
    accessorKey: 'disk_usage',
    header: 'Size',
    cell: ({ row }) => numberUtils.formatFileSize(row.original.disk_usage)
  },
  {
    accessorKey: 'removed_at',
    header: 'Scheduled removal at',
    cell: ({ row }) => timeDiffCell(row.original.removed_at)
  },
  {
    accessorKey: 'removed_by',
    header: 'Removed by'
  },
  // actions of projects scheduled for removal, for console users with write permission
  ...(canWrite.value
    ? [
        {
          id: 'actions',
          header: '',
          enableSorting: false,
          meta: { class: 'w-0 text-right' },
          cell: ({ row }) =>
            row.original.removed_at
              ? h(
                  Button,
                  {
                    variant: 'outline',
                    size: 'sm',
                    // above the row link
                    class: 'relative z-10',
                    'data-cy': 'project-restore',
                    onClick: () => confirmRestore(row.original)
                  },
                  () => 'Restore'
                )
              : null
        } satisfies ColumnDef<ConsoleProjectListItem>
      ]
    : [])
])

initFromQuery()
doFetch()
</script>
