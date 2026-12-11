<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <div
    class="flex flex-wrap items-center justify-between gap-x-6 gap-y-2 text-sm"
  >
    <div class="flex items-center gap-2 text-muted-foreground">
      <slot name="start" />
      <span>{{ rangeText }}</span>
    </div>

    <div class="flex items-center gap-6">
      <div class="flex items-center gap-2">
        <span class="text-muted-foreground">Rows per page</span>
        <Select
          :model-value="String(pageSize)"
          @update:model-value="(value) => table.setPageSize(Number(value))"
        >
          <SelectTrigger size="sm" class="w-18" aria-label="Rows per page">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem
              v-for="option in pageSizeOptions"
              :key="option"
              :value="String(option)"
            >
              {{ option }}
            </SelectItem>
          </SelectContent>
        </Select>
      </div>

      <span class="font-medium">
        Page {{ pageIndex + 1 }} of {{ Math.max(table.getPageCount(), 1) }}
      </span>

      <div class="flex items-center gap-1">
        <Button
          variant="outline"
          size="icon-sm"
          aria-label="First page"
          :disabled="!table.getCanPreviousPage()"
          @click="table.firstPage()"
        >
          <IconChevronsLeft />
        </Button>
        <Button
          variant="outline"
          size="icon-sm"
          aria-label="Previous page"
          :disabled="!table.getCanPreviousPage()"
          @click="table.previousPage()"
        >
          <IconChevronLeft />
        </Button>
        <Button
          variant="outline"
          size="icon-sm"
          aria-label="Next page"
          :disabled="!table.getCanNextPage()"
          @click="table.nextPage()"
        >
          <IconChevronRight />
        </Button>
        <Button
          variant="outline"
          size="icon-sm"
          aria-label="Last page"
          :disabled="!table.getCanNextPage()"
          @click="table.lastPage()"
        >
          <IconChevronsRight />
        </Button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts" generic="TData">
import {
  IconChevronLeft,
  IconChevronRight,
  IconChevronsLeft,
  IconChevronsRight
} from '@tabler/icons-vue'
import { computed } from 'vue'

import type { Table } from '@tanstack/vue-table'

import { Button } from '@/components/ui/button'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select'

/** Pagination of data table: range of rows, page size and page navigation */
const props = defineProps<{
  table: Table<TData>
  /** Total count of rows (all pages) */
  rowCount: number
  pageSizeOptions: number[]
}>()

const pageIndex = computed(() => props.table.getState().pagination.pageIndex)
const pageSize = computed(() => props.table.getState().pagination.pageSize)

const rangeText = computed(() => {
  if (!props.rowCount) return '0 rows'
  const from = pageIndex.value * pageSize.value + 1
  const to = Math.min(from + pageSize.value - 1, props.rowCount)
  return `${from}–${to} of ${props.rowCount}`
})
</script>
