<script setup lang="ts">
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

defineProps<{ title: string; description?: string }>()
</script>

<template>
  <Card>
    <CardHeader>
      <CardTitle>
        <h2>{{ title }}</h2>
      </CardTitle>
      <CardDescription v-if="description">{{ description }}</CardDescription>
    </CardHeader>
    <CardContent class="flex flex-col gap-3">
      <slot />
    </CardContent>
  </Card>
</template>
