// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import { DataTableSearchOptions, useDataTableSearch } from '@mergin/lib'
import { computed } from 'vue'

import type { PaginationState, SortingState } from '@tanstack/vue-table'

/**
 * State of `DataTable` with server side data: search, sorting and pagination
 * kept in sync with URL query (`useDataTableSearch` of `@mergin/lib`).
 * Bind `sorting` / `pagination` with `v-model:*` of `DataTable`, register fetch with `setFetchFn`
 * and call `initFromQuery()` + `doFetch()` on setup.
 */
export function useServerDataTable(opts: DataTableSearchOptions = {}) {
  const tableSearch = useDataTableSearch(opts)
  const { options, doFetch } = tableSearch

  const sorting = computed<SortingState>({
    get: () =>
      options.sortBy[0]
        ? [{ id: options.sortBy[0], desc: options.sortDesc[0] }]
        : [],
    set: (value) => {
      options.sortBy[0] = value[0]?.id ?? opts.defaultSortBy ?? ''
      options.sortDesc[0] = value[0]?.desc ?? opts.defaultSortDesc ?? false
      options.page = 1
      doFetch()
    }
  })

  const pagination = computed<PaginationState>({
    get: () => ({
      pageIndex: options.page - 1,
      pageSize: options.itemsPerPage
    }),
    set: (value) => {
      const pageSizeChanged = value.pageSize !== options.itemsPerPage
      options.itemsPerPage = value.pageSize
      // keep first row of page on page size change, back to start
      options.page = pageSizeChanged ? 1 : value.pageIndex + 1
      doFetch()
    }
  })

  return { ...tableSearch, sorting, pagination }
}
