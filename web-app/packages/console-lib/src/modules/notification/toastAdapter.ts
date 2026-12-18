// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import { toast } from 'vue-sonner'

const severityToast = {
  success: 'success',
  info: 'info',
  warn: 'warning',
  error: 'error'
} as const

/**
 * The notification store from @mergin/lib expects PrimeVue's ToastService API.
 * This adapter translates it to vue-sonner toasts, so all store actions
 * (errors from API calls, form errors, ...) end up in <Toaster /> of the app.
 */
export function createToastAdapter() {
  return {
    add(message: {
      severity?: keyof typeof severityToast
      summary?: string
      detail?: string
      life?: number
    }) {
      const type = severityToast[message.severity ?? 'success'] ?? 'info'
      // sonner needs a title, detail is the title when there is no summary
      const title = message.summary ?? message.detail
      toast[type](title, {
        description: message.summary ? message.detail : undefined,
        // undefined life means sticky notification
        duration: message.life ?? Infinity
      })
    },
    removeAllGroups() {
      toast.dismiss()
    }
  }
}
