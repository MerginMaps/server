<!--
Copyright (C) Lutra Consulting Limited

SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
-->

<template>
  <div class="min-h-screen flex items-center justify-center p-4">
    <UEmpty
      icon="i-tabler-map-question"
      title="Page not found"
      description="The page you are looking for does not exist."
      :actions="[
        { label: 'Back to console', to: '/', icon: 'i-tabler-arrow-left' }
      ]"
      class="max-w-md"
    />
  </div>
</template>
