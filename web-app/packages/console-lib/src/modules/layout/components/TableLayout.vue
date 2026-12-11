<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <article class="flex flex-col gap-4">
    <div
      v-if="searchable || $slots.filters || $slots.actions"
      class="flex flex-wrap items-center gap-2"
      data-cy="table-toolbar"
    >
      <InputGroup v-if="searchable" class="min-w-48 flex-1 sm:max-w-md">
        <InputGroupAddon>
          <IconSearch />
        </InputGroupAddon>
        <InputGroupInput
          v-model="search"
          type="search"
          :placeholder="searchPlaceholder"
          :aria-label="searchPlaceholder"
          :data-cy="searchDataCy"
          @input="emit('search')"
        />
      </InputGroup>
      <div v-if="$slots.filters" class="flex items-center gap-2">
        <slot name="filters" />
      </div>
      <div v-if="$slots.actions" class="ml-auto flex items-center gap-2">
        <slot name="actions" />
      </div>
    </div>

    <slot />
  </article>
</template>

<script setup lang="ts">
import { IconSearch } from '@tabler/icons-vue'

import {
  InputGroup,
  InputGroupAddon,
  InputGroupInput
} from '@/components/ui/input-group'

/**
 * Page of a list (accounts, projects, ...) inside `ConsoleLayout`: toolbar with search,
 * `filters` (next to search, e.g. filter menu) and `actions` (aligned right, e.g. create button)
 * above the table in default slot (usually `DataTable`).
 * Bind search text with `v-model:search`, `search` is emitted on typing (e.g. debounced
 * `onSearch` of `useServerDataTable`).
 */
withDefaults(
  defineProps<{
    /** Shows search input */
    searchable?: boolean
    /** Placeholder and accessible label of search input */
    searchPlaceholder?: string
    searchDataCy?: string
  }>(),
  {
    searchable: true,
    searchPlaceholder: 'Search',
    searchDataCy: 'table-search'
  }
)

const emit = defineEmits<{ search: [] }>()

const search = defineModel<string>('search', { default: '' })

defineSlots<{
  default?: () => unknown
  filters?: () => unknown
  actions?: () => unknown
}>()
</script>
