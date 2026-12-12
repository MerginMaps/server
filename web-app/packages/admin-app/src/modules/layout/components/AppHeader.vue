<template>
  <app-header-template
    :renderNamespace="false"
    :logout-action="adminStore.logout"
  />
</template>

<script lang="ts" setup>
import { useAdminStore } from '@mergin/admin-lib'
import { AppHeaderTemplate } from '@mergin/lib'

const adminStore = useAdminStore()
</script>

<style lang="scss" scoped></style>
