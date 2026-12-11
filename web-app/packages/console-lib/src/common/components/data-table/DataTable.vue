<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <div class="flex flex-col gap-3">
    <div class="overflow-hidden rounded-lg border bg-card">
      <Table :aria-busy="loading">
        <TableHeader>
          <TableRow
            v-for="headerGroup in table.getHeaderGroups()"
            :key="headerGroup.id"
          >
            <TableHead
              v-for="header in headerGroup.headers"
              :key="header.id"
              :class="header.column.columnDef.meta?.class"
            >
              <template v-if="!header.isPlaceholder">
                <DataTableColumnHeader
                  v-if="typeof header.column.columnDef.header === 'string'"
                  :column="header.column"
                  :title="header.column.columnDef.header"
                />
                <FlexRender
                  v-else
                  :render="header.column.columnDef.header"
                  :props="header.getContext()"
                />
              </template>
            </TableHead>
          </TableRow>
        </TableHeader>

        <TableBody :class="{ 'opacity-60': loading && data.length }">
          <!-- first load: skeleton rows -->
          <template v-if="loading && !data.length">
            <TableRow v-for="i in skeletonRows" :key="i">
              <TableCell v-for="column in columns" :key="column.id ?? i">
                <Skeleton class="h-5 w-full" />
              </TableCell>
            </TableRow>
          </template>

          <template v-else-if="table.getRowModel().rows.length">
            <TableRow
              v-for="row in table.getRowModel().rows"
              :key="row.id"
              :class="rowClass?.(row.original)"
            >
              <TableCell
                v-for="cell in row.getVisibleCells()"
                :key="cell.id"
                :class="cell.column.columnDef.meta?.class"
              >
                <FlexRender
                  :render="cell.column.columnDef.cell"
                  :props="cell.getContext()"
                />
              </TableCell>
            </TableRow>
          </template>

          <TableEmpty v-else :colspan="table.getAllLeafColumns().length">
            <slot name="empty">
              <span class="text-muted-foreground">No results.</span>
            </slot>
          </TableEmpty>
        </TableBody>
      </Table>
    </div>

    <DataTablePagination
      v-if="showPagination"
      :table="table"
      :row-count="rowCount"
      :page-size-options="pageSizeOptions"
    >
      <template #start>
        <slot name="pagination-start" />
      </template>
    </DataTablePagination>
  </div>
</template>

<script setup lang="ts" generic="TData">
import { FlexRender, getCoreRowModel, useVueTable } from '@tanstack/vue-table'
import { computed } from 'vue'

import DataTableColumnHeader from './DataTableColumnHeader.vue'
import DataTablePagination from './DataTablePagination.vue'

import type {
  ColumnDef,
  PaginationState,
  SortingState
} from '@tanstack/vue-table'
import type { HTMLAttributes } from 'vue'

import { Skeleton } from '@/components/ui/skeleton'
import {
  Table,
  TableBody,
  TableCell,
  TableEmpty,
  TableHead,
  TableHeader,
  TableRow
} from '@/components/ui/table'

/**
 * Table with server side (manual) sorting and pagination, built on TanStack Table
 * (as shadcn-vue data table). Parent fetches page of data on `sorting` / `pagination` change.
 *
 * Column `header` given as string renders sortable header (unless `enableSorting: false`),
 * `meta.class` is applied to header and cells of column.
 */
const props = withDefaults(
  defineProps<{
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    columns: ColumnDef<TData, any>[]
    /** Rows of current page */
    data: TData[]
    /** Total count of rows (all pages) */
    rowCount: number
    loading?: boolean
    pageSizeOptions?: number[]
    /** Row id, defaults to row index */
    getRowId?: (row: TData) => string
    rowClass?: (row: TData) => HTMLAttributes['class']
    /** Hide pagination while all rows fit the smallest page size */
    hideSinglePage?: boolean
  }>(),
  {
    loading: false,
    pageSizeOptions: () => [20, 50, 100],
    getRowId: undefined,
    rowClass: undefined,
    hideSinglePage: false
  }
)

const sorting = defineModel<SortingState>('sorting', { default: () => [] })
const pagination = defineModel<PaginationState>('pagination', {
  default: () => ({ pageIndex: 0, pageSize: 20 })
})

const showPagination = computed(
  () =>
    !props.hideSinglePage || props.rowCount > Math.min(...props.pageSizeOptions)
)

const skeletonRows = computed(() => Math.min(pagination.value.pageSize, 5))

const table = useVueTable({
  get data() {
    return props.data
  },
  get columns() {
    return props.columns
  },
  get rowCount() {
    return props.rowCount
  },
  getRowId: props.getRowId,
  state: {
    get sorting() {
      return sorting.value
    },
    get pagination() {
      return pagination.value
    }
  },
  onSortingChange: (updater) => {
    sorting.value =
      typeof updater === 'function' ? updater(sorting.value) : updater
  },
  onPaginationChange: (updater) => {
    pagination.value =
      typeof updater === 'function' ? updater(pagination.value) : updater
  },
  manualSorting: true,
  manualPagination: true,
  // server sorting needs a column, toggles only asc / desc
  enableSortingRemoval: false,
  getCoreRowModel: getCoreRowModel()
})
</script>
