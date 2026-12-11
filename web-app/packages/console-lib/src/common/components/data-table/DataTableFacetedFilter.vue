<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <Popover>
    <PopoverTrigger as-child>
      <Button variant="outline" class="border-dashed" :data-cy="dataCy">
        <IconCirclePlus />
        {{ title }}
        <template v-if="selected.size">
          <Separator orientation="vertical" class="mx-0.5 h-4" />
          <Badge
            variant="secondary"
            class="rounded-sm px-1 font-normal lg:hidden"
          >
            {{ selected.size }}
          </Badge>
          <div class="hidden gap-1 lg:flex">
            <Badge
              v-if="selected.size > maxBadges"
              variant="secondary"
              class="rounded-sm px-1 font-normal"
            >
              {{ selected.size }} selected
            </Badge>
            <template v-else>
              <Badge
                v-for="option in selectedOptions"
                :key="option.value"
                variant="secondary"
                class="rounded-sm px-1 font-normal"
              >
                {{ option.label }}
              </Badge>
            </template>
          </div>
        </template>
      </Button>
    </PopoverTrigger>
    <PopoverContent :class="cn('w-72 p-0', contentClass)" align="start">
      <Command>
        <CommandInput :placeholder="title" />
        <CommandList>
          <CommandEmpty>No results found.</CommandEmpty>
          <CommandGroup>
            <CommandItem
              v-for="option in options"
              :key="option.value"
              :value="option.value"
              @select="toggle(option.value)"
            >
              <div
                :class="
                  cn(
                    'flex size-4 items-center justify-center rounded-[4px] border border-primary',
                    selected.has(option.value)
                      ? 'bg-primary text-primary-foreground'
                      : 'opacity-50 [&_svg]:invisible'
                  )
                "
              >
                <IconCheck class="size-3.5 text-current" />
              </div>
              <span :class="cn('truncate', itemClass)">{{ option.label }}</span>
              <span
                v-if="option.hint"
                class="ml-auto shrink-0 text-xs text-muted-foreground"
              >
                {{ option.hint }}
              </span>
            </CommandItem>
          </CommandGroup>
          <template v-if="selected.size">
            <CommandSeparator />
            <CommandGroup>
              <CommandItem
                value="__clear__"
                class="justify-center text-center"
                @select="model = []"
              >
                Clear filter
              </CommandItem>
            </CommandGroup>
          </template>
        </CommandList>
      </Command>
    </PopoverContent>
  </Popover>
</template>

<script setup lang="ts">
import { IconCheck, IconCirclePlus } from '@tabler/icons-vue'
import { computed } from 'vue'

import type { FacetedFilterOption } from './types'
import type { HTMLAttributes } from 'vue'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator
} from '@/components/ui/command'
import {
  Popover,
  PopoverContent,
  PopoverTrigger
} from '@/components/ui/popover'
import { Separator } from '@/components/ui/separator'
import { cn } from '@/lib/utils'

/**
 * Multi select filter of data table in popover with search (shadcn-vue faceted filter),
 * for server side tables: selected values are bound with `v-model`.
 */
const props = withDefaults(
  defineProps<{
    title: string
    options: FacetedFilterOption[]
    /** More selected values are shown as count */
    maxBadges?: number
    /** Classes of option label */
    itemClass?: HTMLAttributes['class']
    contentClass?: HTMLAttributes['class']
    dataCy?: string
  }>(),
  {
    maxBadges: 2,
    itemClass: undefined,
    contentClass: undefined,
    dataCy: 'faceted-filter'
  }
)

const model = defineModel<string[]>({ default: () => [] })

const selected = computed(() => new Set(model.value))

const selectedOptions = computed(() =>
  props.options.filter((option) => selected.value.has(option.value))
)

function toggle(value: string) {
  model.value = selected.value.has(value)
    ? model.value.filter((item) => item !== value)
    : [...model.value, value]
}
</script>
