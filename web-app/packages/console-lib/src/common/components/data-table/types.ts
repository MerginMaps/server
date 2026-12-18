// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import type { RowData } from '@tanstack/vue-table'

declare module '@tanstack/vue-table' {
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  interface ColumnMeta<TData extends RowData, TValue> {
    /** Classes of header and cells of column */
    class?: string
  }
}

export type {
  ColumnDef,
  PaginationState,
  SortingState
} from '@tanstack/vue-table'

/** Option of `DataTableFacetedFilter` */
export interface FacetedFilterOption {
  label: string
  value: string
  /** Secondary text on the right of option */
  hint?: string
}
