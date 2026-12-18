<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <Popover v-model:open="open">
    <PopoverTrigger as-child>
      <Button
        variant="outline"
        :class="
          cn(
            'justify-start font-normal',
            !model && 'text-muted-foreground',
            props.triggerClass
          )
        "
        :data-cy="dataCy"
      >
        <IconCalendar />
        {{ label }}
      </Button>
    </PopoverTrigger>
    <PopoverContent class="w-auto p-0" align="start">
      <RangeCalendar
        v-model="draft"
        v-model:placeholder="calendarPlaceholder"
        :number-of-months="numberOfMonths"
        :min-value="minDate"
        :max-value="maxDate"
        initial-focus
        @update:model-value="onSelect"
      />
      <div
        v-if="presets.length || model"
        class="flex flex-wrap items-center gap-1 border-t p-2"
      >
        <Button
          v-for="preset in presets"
          :key="preset.label"
          variant="ghost"
          size="sm"
          @click="applyPreset(preset.days)"
        >
          {{ preset.label }}
        </Button>
        <Button
          v-if="model"
          variant="ghost"
          size="sm"
          class="ml-auto"
          data-cy="date-range-clear"
          @click="clear"
        >
          Clear
        </Button>
      </div>
    </PopoverContent>
  </Popover>
</template>

<script setup lang="ts">
import {
  DateFormatter,
  getLocalTimeZone,
  parseDate,
  today
} from '@internationalized/date'
import { IconCalendar } from '@tabler/icons-vue'
import { computed, ref, shallowRef, watch } from 'vue'

import type { DateRangeValue } from './types'
import type { DateValue } from '@internationalized/date'
import type { DateRange } from 'reka-ui'
import type { HTMLAttributes } from 'vue'

import { Button } from '@/components/ui/button'
import {
  Popover,
  PopoverContent,
  PopoverTrigger
} from '@/components/ui/popover'
import { RangeCalendar } from '@/components/ui/range-calendar'
import { cn } from '@/lib/utils'

/**
 * Button with date range calendar in popover (shadcn-vue date range picker).
 * `v-model` is set once both days are picked (or `null` when cleared),
 * presets select the last N days up to today.
 */
const props = withDefaults(
  defineProps<{
    /** Text of the button without a range */
    placeholder?: string
    /** Earliest day, `YYYY-MM-DD` */
    min?: string
    /** Latest day, `YYYY-MM-DD` */
    max?: string
    numberOfMonths?: number
    /** Quick ranges ending today, `days: 1` is today */
    presets?: { label: string; days: number }[]
    /** Classes of the button */
    triggerClass?: HTMLAttributes['class']
    dataCy?: string
  }>(),
  {
    placeholder: 'Pick a date range',
    min: undefined,
    max: undefined,
    numberOfMonths: 2,
    presets: () => [
      { label: 'Today', days: 1 },
      { label: 'Last 7 days', days: 7 },
      { label: 'Last 30 days', days: 30 }
    ],
    triggerClass: undefined,
    dataCy: 'date-range-picker'
  }
)

const model = defineModel<DateRangeValue | null>({ default: null })

const open = ref(false)

const formatter = new DateFormatter('en-GB', { dateStyle: 'medium' })

function toDate(value: string | undefined): DateValue | undefined {
  if (!value) return undefined
  try {
    return parseDate(value)
  } catch {
    return undefined
  }
}

const minDate = computed(() => toDate(props.min))
const maxDate = computed(() => toDate(props.max))

function fromModel(): DateRange {
  return { start: toDate(model.value?.start), end: toDate(model.value?.end) }
}

/** Range being picked (start only after first click) */
const draft = shallowRef<DateRange>(fromModel())

/** First visible month: the last months end with selected range end (or today) */
function initialPlaceholder(): DateValue {
  const end = draft.value.end ?? maxDate.value ?? today(getLocalTimeZone())
  return end.subtract({ months: props.numberOfMonths - 1 })
}
const calendarPlaceholder = shallowRef<DateValue>(initialPlaceholder())

// opening shows the current range, unfinished selection is dropped
watch(open, (isOpen) => {
  if (!isOpen) return
  draft.value = fromModel()
  calendarPlaceholder.value = initialPlaceholder()
})

const label = computed(() => {
  const range = fromModel()
  if (!range.start || !range.end) return props.placeholder
  const timeZone = getLocalTimeZone()
  const start = formatter.format(range.start.toDate(timeZone))
  if (range.start.compare(range.end) === 0) return start
  return `${start} – ${formatter.format(range.end.toDate(timeZone))}`
})

function onSelect(range: DateRange) {
  if (!range.start || !range.end) return
  model.value = { start: range.start.toString(), end: range.end.toString() }
  open.value = false
}

function applyPreset(days: number) {
  const end = maxDate.value ?? today(getLocalTimeZone())
  let start = end.subtract({ days: days - 1 })
  if (minDate.value && start.compare(minDate.value) < 0) start = minDate.value
  onSelect({ start, end })
}

function clear() {
  model.value = null
  open.value = false
}
</script>
