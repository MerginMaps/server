<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <article class="flex flex-col gap-4">
    <!-- heading as in DetailLayout, actions next to it -->
    <div
      v-if="$slots.title"
      class="flex flex-wrap items-center justify-between gap-4"
    >
      <div class="flex min-w-0 flex-col gap-1">
        <h2
          class="flex items-baseline gap-2 text-2xl font-semibold break-words"
          data-cy="table-title"
        >
          <slot name="title" />
          <span
            v-if="count != null"
            class="text-base font-normal text-muted-foreground tabular-nums"
            data-cy="table-count"
          >
            {{ count }}
          </span>
        </h2>
        <p
          v-if="$slots.description"
          class="text-muted-foreground"
          data-cy="table-description"
        >
          <slot name="description" />
        </p>
      </div>
      <div v-if="$slots.actions" class="flex shrink-0 items-center gap-2">
        <slot name="actions" />
      </div>
    </div>

    <div
      v-if="searchable || $slots.filters || ($slots.actions && !$slots.title)"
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
      <div
        v-if="$slots.actions && !$slots.title"
        class="ml-auto flex items-center gap-2"
      >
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
 * Page of a list (accounts, projects, ...) inside `ConsoleLayout`: heading with `title`,
 * `count` of items and `description`, toolbar with search and `filters` (next to search,
 * e.g. filter menu), and the table in default slot (usually `DataTable`).
 * `actions` (e.g. create button) are next to the title, or aligned right in toolbar without title.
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
    /** Count of all items shown next to title, hidden while undefined (e.g. not loaded yet) */
    count?: number
  }>(),
  {
    searchable: true,
    count: undefined,
    searchPlaceholder: 'Search',
    searchDataCy: 'table-search'
  }
)

const emit = defineEmits<{ search: [] }>()

const search = defineModel<string>('search', { default: '' })

defineSlots<{
  default?: () => unknown
  title?: () => unknown
  description?: () => unknown
  filters?: () => unknown
  actions?: () => unknown
}>()
</script>
