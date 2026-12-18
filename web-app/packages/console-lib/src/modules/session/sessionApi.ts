// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import { AxiosResponse } from 'axios'

import type { ConsoleLoginData, ConsoleUser } from './types'

import { ConsoleModule } from '@/modules/console/module'

/** Console session endpoints, served by the standalone console backend */
export const SessionApi = {
  /** CSRF token, returned also in `X-CSRF-Token` response header */
  getCsrf(): Promise<AxiosResponse<{ csrf: string }>> {
    return ConsoleModule.httpService.get('/api/csrf')
  },

  getProfile(): Promise<AxiosResponse<ConsoleUser>> {
    return ConsoleModule.httpService.get('/api/profile')
  },

  login(data: ConsoleLoginData): Promise<AxiosResponse<ConsoleUser>> {
    return ConsoleModule.httpService.post('/api/login', data)
  },

  logout(): Promise<AxiosResponse<void>> {
    return ConsoleModule.httpService.post('/api/logout')
  }
}
