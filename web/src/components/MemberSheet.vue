<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import ChartCanvas from '@/components/ChartCanvas.vue'
import ScoreCard from '@/components/ScoreCard.vue'
import SortableTable, { type Column } from '@/components/SortableTable.vue'
import StatCard from '@/components/StatCard.vue'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { Skeleton } from '@/components/ui/skeleton'
import { getJSON } from '@/lib/api'
import { lineConfig } from '@/lib/charts'
import { COLORS, PALETTE, fmt, fmt2, isoDay } from '@/lib/format'
import type { ChannelCount, ChartSeries, MemberDetail, ScorePoint } from '@/lib/types'

const NO_OVERLAY = 'none'

const props = defineProps<{ memberId: string | null; days: number }>()
const emit = defineEmits<{ close: [] }>()

const detail = ref<MemberDetail | null>(null)
const scores = ref<ScorePoint[]>([])
const error = ref('')
const loading = ref(false)
const overlay = ref(NO_OVERLAY)

async function load() {
  if (!props.memberId) {
    return
  }
  const id = encodeURIComponent(props.memberId)
  loading.value = true
  try {
    const [d, s] = await Promise.all([
      getJSON<MemberDetail>(`/api/member/${id}?days=${props.days}`),
      getJSON<ScorePoint[]>(`/api/member/${id}/scores`),
    ])
    detail.value = d
    scores.value = s
    error.value = ''
  } catch (err) {
    detail.value = null
    error.value = `Não foi possível carregar o membro: ${(err as Error).message}`
  } finally {
    loading.value = false
  }
}

watch(
  () => [props.memberId, props.days],
  (next, previous) => {
    if (next[0] !== previous?.[0]) {
      detail.value = null
      overlay.value = NO_OVERLAY
    }
    void load()
  },
  { immediate: true },
)

const dailyLabels = computed(() => detail.value?.daily.map((d) => d.date) ?? [])
const variables = computed(() => [...new Set(scores.value.map((p) => p.variable))].sort())
const scoreEnds = computed(() =>
  [...new Set(scores.value.map((p) => p.window_end))].sort((a, b) => a - b),
)
const scoreSeries = computed<ChartSeries[]>(() =>
  variables.value.map((variable, index) => {
    const byEnd = new Map(
      scores.value.filter((p) => p.variable === variable).map((p) => [p.window_end, p.score]),
    )
    return {
      label: variable,
      color: PALETTE[index % PALETTE.length],
      data: scoreEnds.value.map((end) => byEnd.get(end) ?? null),
    }
  }),
)
const overlaySeries = computed<ChartSeries[]>(() => {
  const base: ChartSeries[] = [
    { label: 'Mensagens', data: detail.value?.daily.map((d) => d.count) ?? [], fill: true },
  ]
  if (overlay.value === NO_OVERLAY) {
    return base
  }
  const byDay = new Map(
    scores.value.filter((p) => p.variable === overlay.value).map((p) => [isoDay(p.window_end), p.score]),
  )
  return [
    ...base,
    {
      label: `${overlay.value} (nota)`,
      color: COLORS.orange,
      axis: 'right',
      data: dailyLabels.value.map((day) => byDay.get(day) ?? null),
    },
  ]
})

const channelColumns: Column<ChannelCount>[] = [
  { key: 'name', label: 'Canal' },
  { key: 'count', label: 'Mensagens', num: true, format: fmt },
]
const collaborationStats = computed(() => {
  const c = detail.value?.collaboration
  return c
    ? [
        { label: 'Respostas recebidas', value: String(c.replies_received) },
        { label: 'Menções enviadas', value: String(c.mentions_sent) },
        { label: 'Menções recebidas', value: String(c.mentions_received) },
        { label: 'Reciprocidade', value: `${Math.round(c.reciprocity * 100)}%` },
      ]
    : []
})
</script>

<template>
  <Sheet :open="memberId !== null" @update:open="(open: boolean) => !open && emit('close')">
    <SheetContent class="w-full gap-0 overflow-y-auto data-[side=right]:sm:max-w-2xl">
      <SheetHeader>
        <SheetTitle>{{ detail?.name ?? 'Membro' }}</SheetTitle>
        <SheetDescription>
          Últimos {{ days }} dias. As notas são evidência de apoio. Uma pessoa toma a decisão de seleção.
        </SheetDescription>
      </SheetHeader>
      <div class="flex flex-col gap-6 p-4">
        <Alert v-if="error" variant="destructive" role="alert">
          <AlertDescription>{{ error }}</AlertDescription>
        </Alert>
        <template v-if="detail">
          <section class="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <StatCard label="Mensagens" :value="fmt(detail.total_messages)" />
            <StatCard label="Colaboradores" :value="fmt(detail.collaboration.collaborators)" />
            <StatCard label="Respostas enviadas" :value="fmt(detail.collaboration.replies_sent)" />
            <StatCard label="Intermediação" :value="fmt2(detail.collaboration.betweenness)" />
          </section>
          <section class="flex flex-col gap-3">
            <h3 class="font-semibold">Mensagens por dia</h3>
            <div v-if="variables.length" class="flex items-center gap-2">
              <Label for="overlay">Sobrepor nota:</Label>
              <Select v-model="overlay">
                <SelectTrigger id="overlay" class="w-48"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem :value="NO_OVERLAY">Nenhuma</SelectItem>
                  <SelectItem v-for="name in variables" :key="name" :value="name">{{ name }}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <ChartCanvas
              label="Mensagens por dia deste membro"
              height="h-56"
              :build="(theme) => lineConfig(theme, dailyLabels, overlaySeries, { legend: true })"
            />
          </section>
          <section class="flex flex-col gap-3">
            <h3 class="font-semibold">Colaboração</h3>
            <dl class="grid grid-cols-2 gap-4 sm:grid-cols-4">
              <div v-for="stat in collaborationStats" :key="stat.label">
                <dt class="text-sm text-muted-foreground">{{ stat.label }}</dt>
                <dd class="text-xl font-semibold tabular-nums">{{ stat.value }}</dd>
              </div>
            </dl>
          </section>
          <section class="flex flex-col gap-3">
            <h3 class="font-semibold">Canais</h3>
            <SortableTable
              :columns="channelColumns"
              :rows="detail.channels"
              row-key="channel_id"
              :initial-sort="{ key: 'count', dir: 'desc' }"
            />
          </section>
          <section v-if="scoreSeries.length" class="flex flex-col gap-3">
            <h3 class="font-semibold">Histórico de notas</h3>
            <p class="text-sm text-muted-foreground">Um ponto por janela de avaliação. Escala de 1 a 5.</p>
            <ChartCanvas
              label="Histórico de notas"
              height="h-56"
              :build="(theme) => lineConfig(theme, scoreEnds.map(isoDay), scoreSeries, { yMax: 5, legend: true })"
            />
          </section>
          <section class="flex flex-col gap-3">
            <h3 class="font-semibold">Avaliação</h3>
            <ScoreCard v-for="score in detail.scores" :key="score.variable" :score="score" />
            <p v-if="!detail.scores.length" class="text-sm text-muted-foreground">
              Ainda não há notas de avaliação. Execute
              <code class="rounded bg-muted px-1 py-0.5 font-mono text-xs">uv run discord-analytics-eval</code>.
            </p>
          </section>
        </template>
        <div v-else-if="loading" class="flex flex-col gap-4" aria-busy="true">
          <Skeleton class="h-20 w-full" />
          <Skeleton class="h-56 w-full" />
          <span class="sr-only">Carregando…</span>
        </div>
      </div>
    </SheetContent>
  </Sheet>
</template>
