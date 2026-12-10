<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <section
    :class="
      ground
        ? 'flex flex-col gap-4'
        : 'bg-card text-card-foreground flex flex-col overflow-hidden rounded-xl border shadow-sm'
    "
  >
    <header
      v-if="$slots.title || $slots.header || $slots.headerActions"
      :class="
        cn(
          'flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between',
          !ground && 'px-6 py-4'
        )
      "
    >
      <slot name="header">
        <div class="flex min-w-0 flex-col gap-1">
          <h2 v-if="$slots.title" class="text-lg font-semibold">
            <slot name="title" />
          </h2>
          <p v-if="$slots.description" class="text-sm text-muted-foreground">
            <slot name="description" />
          </p>
        </div>
      </slot>
      <div
        v-if="$slots.headerActions"
        class="flex shrink-0 flex-wrap items-center gap-2 lg:justify-end"
      >
        <slot name="headerActions" />
      </div>
    </header>
    <slot />
  </section>
</template>

<script setup lang="ts">
import { cn } from '@/lib/utils'

/**
 * Section of a console page (shadcn counterpart of `AppSection` of @mergin/lib):
 * header with `title`, `description` and `headerActions` (or own `header`), content in default slot.
 * `ground` section is transparent (header and content, e.g. cards, lie on the page),
 * otherwise the section is a card surface and its content sets own padding.
 * `class` attribute is added to the section.
 */
withDefaults(defineProps<{ ground?: boolean }>(), { ground: false })

defineSlots<{
  default?: () => unknown
  title?: () => unknown
  description?: () => unknown
  header?: () => unknown
  headerActions?: () => unknown
}>()
</script>
