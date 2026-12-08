// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import type { useToast } from '@nuxt/ui/composables'

type NuxtToast = ReturnType<typeof useToast>

const severityColor = {
  success: 'success',
  info: 'info',
  warn: 'warning',
  error: 'error'
} as const

const severityIcon = {
  success: 'i-tabler-square-rounded-check',
  info: 'i-tabler-info-square-rounded',
  warn: 'i-tabler-alert-triangle',
  error: 'i-tabler-square-rounded-x'
} as const

/**
 * The notification store from @mergin/lib expects PrimeVue's ToastService API.
 * This adapter translates it to Nuxt UI toasts, so all store actions
 * (errors from API calls, form errors, ...) end up in <UApp> toaster.
 */
export function createToastAdapter(toast: NuxtToast) {
  return {
    add(message: {
      severity?: keyof typeof severityColor
      summary?: string
      detail?: string
      life?: number
    }) {
      const severity = message.severity ?? 'success'
      toast.add({
        title: message.summary,
        description: message.detail,
        color: severityColor[severity] ?? 'neutral',
        icon: severityIcon[severity],
        // undefined life means sticky notification
        duration: message.life ?? 0,
        progress: false
      })
    },
    removeAllGroups() {
      toast.clear()
    }
  }
}
