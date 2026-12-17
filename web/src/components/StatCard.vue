<script setup lang="ts">
import { Card, CardContent, CardDescription } from '@/components/ui/card'
import type { Delta } from '@/lib/format'

defineProps<{ label: string; value: string | number; delta?: Delta | null }>()
</script>

<template>
  <Card>
    <CardContent class="flex flex-col gap-1">
      <CardDescription>{{ label }}</CardDescription>
      <div class="text-2xl font-semibold tabular-nums">{{ value }}</div>
      <div
        v-if="delta"
        class="text-xs"
        :class="{
          'font-medium text-foreground': delta.direction === 'up',
          'font-medium text-[var(--ligia-orange-deep)]': delta.direction === 'down',
          'text-muted-foreground': delta.direction === 'flat',
        }"
      >{{ delta.text }}</div>
    </CardContent>
  </Card>
</template>
