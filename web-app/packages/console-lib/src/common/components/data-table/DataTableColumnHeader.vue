<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <Button
    v-if="column.getCanSort()"
    variant="ghost"
    size="sm"
    class="-ml-3 h-8"
    :aria-sort="ariaSort"
    @click="column.toggleSorting(column.getIsSorted() === 'asc')"
  >
    <span>{{ title }}</span>
    <IconArrowDown v-if="column.getIsSorted() === 'desc'" />
    <IconArrowUp v-else-if="column.getIsSorted() === 'asc'" />
    <IconSelector v-else class="text-muted-foreground" />
  </Button>
  <span v-else>{{ title }}</span>
</template>

<script setup lang="ts" generic="TData">
import { IconArrowDown, IconArrowUp, IconSelector } from '@tabler/icons-vue'
import { computed } from 'vue'

import type { Column } from '@tanstack/vue-table'

import { Button } from '@/components/ui/button'

/** Header of data table column, toggles sorting of the column (if sortable) */
const props = defineProps<{
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  column: Column<TData, any>
  title: string
}>()

const ariaSort = computed(() => {
  const sorted = props.column.getIsSorted()
  if (!sorted) return 'none'
  return sorted === 'asc' ? 'ascending' : 'descending'
})
</script>
