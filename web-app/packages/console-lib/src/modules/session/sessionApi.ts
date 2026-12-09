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
    return ConsoleModule.httpService.get('/console/csrf')
  },

  getProfile(): Promise<AxiosResponse<ConsoleUser>> {
    return ConsoleModule.httpService.get('/console/profile')
  },

  login(data: ConsoleLoginData): Promise<AxiosResponse<ConsoleUser>> {
    return ConsoleModule.httpService.post('/console/login', data)
  },

  logout(): Promise<AxiosResponse<void>> {
    return ConsoleModule.httpService.post('/console/logout')
  }
}
