<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <article class="flex flex-col gap-6">
    <!-- styled as ghost button, slot gives the link (e.g. RouterLink with icon and label) -->
    <Button
      v-if="$slots.back"
      variant="ghost"
      size="sm"
      class="-ml-2 self-start"
      as-child
      data-cy="detail-back"
    >
      <slot name="back" />
    </Button>

    <div v-if="loading" class="flex flex-col gap-4" aria-busy="true">
      <Skeleton class="h-8 w-64" />
      <Skeleton class="h-4 w-96 max-w-full" />
      <Skeleton class="h-24 w-full" />
    </div>

    <template v-else>
      <div class="flex flex-wrap items-start justify-between gap-4">
        <div class="flex min-w-0 flex-col gap-1">
          <h2 class="text-2xl font-semibold break-words" data-cy="detail-title">
            <slot name="title" />
          </h2>
          <p
            v-if="$slots.description"
            class="text-muted-foreground"
            data-cy="detail-description"
          >
            <slot name="description" />
          </p>
        </div>
        <div v-if="$slots.actions" class="flex shrink-0 items-center gap-2">
          <slot name="actions" />
        </div>
      </div>

      <slot />
    </template>
  </article>
</template>

<script setup lang="ts">
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'

/**
 * Page of a detail (account, project, workspace, ...) inside `ConsoleLayout`,
 * filled by slots: `back` (link to the list, single element styled as ghost button),
 * `title`, `description`, `actions` (next to the title) and the content (default).
 * While `loading`, skeletons are shown instead of the title and content.
 */
withDefaults(defineProps<{ loading?: boolean }>(), { loading: false })

defineSlots<{
  default?: () => unknown
  back?: () => unknown
  title?: () => unknown
  description?: () => unknown
  actions?: () => unknown
}>()
</script>
