<script setup lang="ts">
import { computed } from 'vue'
import { WEEKDAYS, fmt } from '@/lib/format'
import type { HeatmapCell } from '@/lib/types'

const props = defineProps<{ cells: HeatmapCell[] }>()

const counts = computed(() => {
  const map = new Map<string, number>()
  for (const cell of props.cells) {
    map.set(`${cell.weekday}-${cell.hour}`, cell.count)
  }
  return map
})
const max = computed(() => Math.max(1, ...props.cells.map((cell) => cell.count)))
const rows = computed(() =>
  WEEKDAYS.map((name, weekday) => ({
    name,
    cells: Array.from({ length: 24 }, (_, hour) => {
      const count = counts.value.get(`${weekday}-${hour}`) ?? 0
      return {
        key: `${weekday}-${hour}`,
        // Opacity of the primary color encodes the count.
        opacity: count > 0 ? 0.15 + 0.85 * (count / max.value) : 0,
        title: `${name} ${String(hour).padStart(2, '0')}:00 UTC: ${fmt(count)} mensagens`,
      }
    }),
  })),
)
</script>

<template>
  <div class="overflow-x-auto">
    <div
      class="grid min-w-[36rem] items-center gap-0.5"
      style="grid-template-columns: 2.5rem repeat(24, minmax(0, 1fr))"
      role="table"
      aria-label="Mensagens por dia da semana e hora (UTC)"
    >
      <template v-for="row in rows" :key="row.name">
        <div class="text-xs text-muted-foreground">{{ row.name }}</div>
        <div
          v-for="cell in row.cells"
          :key="cell.key"
          :title="cell.title"
          class="relative aspect-square rounded-[3px] bg-muted"
        >
          <div class="absolute inset-0 rounded-[3px] bg-[var(--ligia-orange-1)]" :style="{ opacity: cell.opacity }" />
        </div>
      </template>
    </div>
    <div class="mt-3 flex items-center gap-2 text-xs text-muted-foreground">
      <span>0</span>
      <span class="h-2 w-24 rounded-full bg-gradient-to-r from-[var(--ligia-orange-1)]/15 to-[var(--ligia-orange-1)]" />
      <span>{{ fmt(max) }} mensagens</span>
    </div>
  </div>
</template>
