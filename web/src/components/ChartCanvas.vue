<script setup lang="ts">
import { Chart, type ChartConfiguration } from 'chart.js/auto'
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import { themeColors, type ThemeColors } from '@/lib/theme'

/**
 * Draw one Chart.js chart. The parent passes a `build` function that turns the
 * theme colors into a chart config. The chart redraws when the data it reads
 * changes and when the color scheme changes.
 */
const props = withDefaults(
  defineProps<{
    build: (theme: ThemeColors) => ChartConfiguration
    label: string
    height?: string
    clickable?: boolean
  }>(),
  { height: 'h-72', clickable: false },
)
const emit = defineEmits<{ pick: [payload: { datasetIndex: number; index: number }] }>()

const canvas = ref<HTMLCanvasElement | null>(null)
const chart = shallowRef<Chart | null>(null)
const config = computed(() => props.build(themeColors()))

function onClick(event: MouseEvent) {
  const active = chart.value?.getElementsAtEventForMode(event, 'nearest', { intersect: true }, false)
  if (active?.length) {
    emit('pick', { datasetIndex: active[0].datasetIndex, index: active[0].index })
  }
}

onMounted(() => {
  if (!canvas.value) {
    return
  }
  chart.value = new Chart(canvas.value, config.value)
})

watch(config, (next) => {
  const instance = chart.value
  if (!instance) {
    return
  }
  instance.data = next.data
  instance.options = next.options ?? {}
  instance.update()
})

onBeforeUnmount(() => {
  chart.value?.destroy()
  chart.value = null
})
</script>

<template>
  <div class="relative w-full" :class="height">
    <canvas
      ref="canvas"
      role="img"
      :aria-label="label"
      :class="{ 'cursor-pointer': clickable }"
      @click="clickable ? onClick($event) : undefined"
    />
  </div>
</template>
