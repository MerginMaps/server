// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

export type ConsolePermission = 'read' | 'write'

/** Signed-in console user (`GET /console/profile`) */
export interface ConsoleUser {
  id: number
  username: string
  email: string
  active: boolean
  console_permission: ConsolePermission | null
  verified_email: boolean
  profile: {
    first_name?: string
    last_name?: string
    name?: string
  }
  registration_date?: string
  last_signed_in?: string
}

export interface ConsoleLoginData {
  login: string
  password: string
}
