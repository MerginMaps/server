<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <AccountsTable ref="accountsTable">
    <template v-if="canWrite" #actions>
      <Button data-cy="accounts-add-user" @click="createUserOpen = true">
        <IconUserPlus />
        Add user
      </Button>
    </template>
  </AccountsTable>

  <CreateUserSheet
    v-if="canWrite"
    v-model:open="createUserOpen"
    @created="accountsTable?.reload()"
  />
</template>

<script setup lang="ts">
import { IconUserPlus } from '@tabler/icons-vue'
import { storeToRefs } from 'pinia'
import { ref, useTemplateRef } from 'vue'

import { Button } from '@/components/ui/button'
import AccountsTable from '@/modules/console/components/AccountsTable.vue'
import CreateUserSheet from '@/modules/console/components/CreateUserSheet.vue'
import { useSessionStore } from '@/modules/session/store'

/** Accounts of CE console: all server accounts, console users with write permission can add users */
const { canWrite } = storeToRefs(useSessionStore())

const accountsTable = useTemplateRef('accountsTable')
const createUserOpen = ref(false)
</script>
