<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <div class="min-h-screen flex items-center justify-center p-4">
    <Empty class="max-w-md">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <IconMapQuestion />
        </EmptyMedia>
        <EmptyTitle>Page not found</EmptyTitle>
        <EmptyDescription>
          The page you are looking for does not exist.
        </EmptyDescription>
      </EmptyHeader>
      <EmptyContent>
        <Button as-child>
          <RouterLink to="/">
            <IconArrowLeft />
            Back to console
          </RouterLink>
        </Button>
      </EmptyContent>
    </Empty>
  </div>
</template>

<script setup lang="ts">
import {
  Button,
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle
} from '@mergin/console-lib'
import { IconArrowLeft, IconMapQuestion } from '@tabler/icons-vue'
</script>
