<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <TableLayout
    v-model:search="search"
    search-placeholder="Search accounts"
    search-data-cy="search-members-field"
    :count="loading && !users.items.length ? undefined : users.count"
    @search="onSearch"
  >
    <template #title>Accounts</template>
    <template v-if="$slots.actions" #actions>
      <slot name="actions" />
    </template>

    <DataTable
      v-model:sorting="sorting"
      v-model:pagination="pagination"
      :columns="columns"
      :data="users.items"
      :row-count="users.count"
      :loading="loading"
      :page-size-options="options.perPageOptions"
      :get-row-id="(row) => String(row.id)"
      :row-class="() => 'relative'"
      data-cy="accounts-table"
    >
      <template #pagination-start>
        <Button
          variant="ghost"
          size="icon-sm"
          aria-label="Refresh"
          :disabled="loading"
          @click="onRefresh"
        >
          <IconRefresh />
        </Button>
      </template>
      <template #empty>
        <span class="text-muted-foreground">
          {{ search ? 'No accounts match your search.' : 'No accounts yet.' }}
        </span>
      </template>
    </DataTable>
  </TableLayout>
</template>

<script setup lang="ts">
import { PaginatedUsersParams, UserResponse } from '@mergin/lib'
import { IconRefresh } from '@tabler/icons-vue'
import { storeToRefs } from 'pinia'
import { h } from 'vue'
import { RouterLink } from 'vue-router'

import {
  ColumnDef,
  DataTable,
  useServerDataTable
} from '@/common/components/data-table'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { ConsoleRoutes } from '@/modules/console/routes'
import { useConsoleStore } from '@/modules/console/store'
import { TableLayout } from '@/modules/layout/components'

/**
 * All server user accounts with search, sorting and pagination (shared by console apps,
 * as `AccountsTable` of admin apps). Buttons next to search are given by `actions` slot.
 */
defineSlots<{ actions?: () => unknown }>()

const consoleStore = useConsoleStore()
const { users, loading } = storeToRefs(consoleStore)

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
} = useServerDataTable({ defaultSortBy: 'username', defaultSortDesc: false })

setFetchFn((signal) => {
  const params: PaginatedUsersParams = {
    page: options.page,
    per_page: options.itemsPerPage
  }
  if (options.sortBy[0]) {
    params.descending = options.sortDesc[0]
    params.order_by = options.sortBy[0]
  }
  if (search.value) params.like = search.value.trim()
  consoleStore.fetchUsers({ params, signal })
})

/** Reloads accounts from first page (e.g. after an account was created) */
function reload() {
  options.page = 1
  doFetch()
}

defineExpose({ reload })

const columns: ColumnDef<UserResponse>[] = [
  {
    accessorKey: 'username',
    header: 'Username',
    cell: ({ row }) =>
      h(
        RouterLink,
        {
          to: {
            name: ConsoleRoutes.ACCOUNT,
            params: { username: row.original.username }
          },
          // stretched over the row (`relative`), the whole row opens the detail
          // as a real link (new tab, middle click, keyboard focus)
          class:
            'font-medium hover:underline outline-none after:absolute after:inset-0 focus-visible:after:ring-2 focus-visible:after:ring-ring focus-visible:after:ring-inset',
          'data-cy': 'account-link'
        },
        () => row.original.username
      )
  },
  {
    accessorKey: 'email',
    header: 'Email'
  },
  {
    id: 'profile.name',
    accessorFn: (row) => row.profile?.name,
    header: 'Full name',
    enableSorting: false
  },
  {
    accessorKey: 'active',
    header: 'Active',
    enableSorting: false,
    cell: ({ row }) =>
      h(Badge, { variant: row.original.active ? 'secondary' : 'outline' }, () =>
        row.original.active ? 'Active' : 'Inactive'
      )
  }
]

initFromQuery()
doFetch()
</script>
