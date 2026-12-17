<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import AppShell from '@/components/AppShell.vue'
import ChartCanvas from '@/components/ChartCanvas.vue'
import EvalHealthCard from '@/components/EvalHealth.vue'
import Heatmap from '@/components/Heatmap.vue'
import MemberSheet from '@/components/MemberSheet.vue'
import NetworkGraph from '@/components/NetworkGraph.vue'
import PageHeading from '@/components/PageHeading.vue'
import Section from '@/components/Section.vue'
import SortableTable, { type Column } from '@/components/SortableTable.vue'
import StatCard from '@/components/StatCard.vue'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Skeleton } from '@/components/ui/skeleton'
import { Slider } from '@/components/ui/slider'
import { syncDaysToUrl, useData } from '@/composables/useData'
import { getJSON } from '@/lib/api'
import { barConfig, bubbleConfig, doughnutConfig, lineConfig } from '@/lib/charts'
import { COLORS, WEEKDAYS, change, fmt, fmt2, initialDays } from '@/lib/format'
import { defaultMinWeight, mergeEdges, neighborCount, sentTotals, type Tie } from '@/lib/network'
import type { ChartSeries, EvalHealth, Network, NetworkNode, Overview } from '@/lib/types'

const days = ref(initialDays())
const { data, error, loading, updatedLabel } = useData(async (range) => {
  const [overview, health, network] = await Promise.all([
    getJSON<Overview>(`/api/overview?days=${range}`),
    getJSON<EvalHealth>('/api/eval-health'),
    getJSON<Network>(`/api/network?days=${range}`),
  ])
  return { overview, health, network }
}, days)
syncDaysToUrl(days)

const overview = computed(() => data.value?.overview ?? null)
const health = computed(() => data.value?.health ?? null)
const network = computed(() => data.value?.network ?? null)

// The open member lives in the URL, so a shared link opens the same panel.
const memberId = ref<string | null>(new URLSearchParams(location.search).get('member'))
watch(memberId, (value) => {
  const url = new URL(location.href)
  if (value) {
    url.searchParams.set('member', value)
  } else {
    url.searchParams.delete('member')
  }
  history.replaceState(null, '', url)
})

// The headline names the window, in UTC like the API's day buckets.
const heading = computed(() => {
  const end = new Date()
  const start = new Date(end.getTime() - (days.value - 1) * 86_400_000)
  const short = (d: Date) =>
    d.toLocaleDateString('pt-BR', { month: 'short', day: 'numeric', timeZone: 'UTC' })
  return `Atividade, ${short(start)} a ${short(end)}`
})

const deltas = computed(() => {
  const o = overview.value
  return o
    ? {
        messages: change(o.total_messages, o.previous.messages),
        users: change(o.active_users, o.previous.active_users),
        channels: change(o.active_channels, o.previous.active_channels),
      }
    : null
})
const perMember = computed(() =>
  overview.value && overview.value.active_users > 0
    ? Math.round(overview.value.total_messages / overview.value.active_users)
    : 0,
)

const dailyLabels = computed(() => overview.value?.daily.map((d) => d.date) ?? [])
const dailySeries = computed<ChartSeries[]>(() => {
  const o = overview.value
  return o
    ? [
        { label: 'Mensagens', data: o.daily.map((d) => d.count), fill: true },
        {
          label: 'Período anterior',
          data: o.previous_daily.map((d) => d.count),
          dashed: true,
          color: COLORS.khaki,
        },
      ]
    : []
})
const weekdayTotals = computed(() => {
  const totals = new Array<number>(7).fill(0)
  overview.value?.hourly.forEach((cell) => {
    totals[cell.weekday] += cell.count
  })
  return totals
})
const hourTotals = computed(() => {
  const totals = new Array<number>(24).fill(0)
  overview.value?.hourly.forEach((cell) => {
    totals[cell.hour] += cell.count
  })
  return totals
})
const hourLabels = Array.from({ length: 24 }, (_, h) => String(h).padStart(2, '0'))

// Network data.
const nodes = computed(() => network.value?.nodes ?? [])
const ties = computed(() => mergeEdges(network.value?.edges ?? []))
const maxWeight = computed(() => Math.max(1, ...ties.value.map((t) => t.weight)))
const minWeight = ref(1)
const touched = ref(false)
// Pick a readable default threshold whenever new network data arrives.
watch(
  network,
  (value) => {
    if (value && !touched.value) {
      minWeight.value = defaultMinWeight(ties.value, value.nodes.length)
    }
  },
  { immediate: true },
)
const shownTies = computed(() => ties.value.filter((t) => t.weight >= minWeight.value).length)
function setMinWeight(value: number[] | undefined) {
  if (value?.length) {
    touched.value = true
    minWeight.value = value[0]
  }
}

type Selection = { kind: 'node'; id: string } | { kind: 'tie'; tie: Tie } | null
const selection = ref<Selection>(null)
watch(network, () => {
  selection.value = null
})
const nodeById = computed(() => new Map(nodes.value.map((n) => [n.id, n])))
const selectedId = computed(() => (selection.value?.kind === 'node' ? selection.value.id : null))
const selectedNode = computed(() => (selectedId.value ? (nodeById.value.get(selectedId.value) ?? null) : null))
const selectedTie = computed(() => {
  const s = selection.value
  if (s?.kind !== 'tie') {
    return null
  }
  return {
    ...s.tie,
    a: nodeById.value.get(s.tie.a)?.name ?? s.tie.a,
    b: nodeById.value.get(s.tie.b)?.name ?? s.tie.b,
  }
})
const topConnectors = computed(() =>
  [...nodes.value].sort((a, b) => b.betweenness - a.betweenness).slice(0, 6),
)

const channelPicks = computed(() => overview.value?.top_channels ?? [])
const topUsers = computed(() => (overview.value?.top_users ?? []).slice(0, 10))
const sent = computed(() => {
  const totals = sentTotals(nodes.value, network.value?.edges ?? [])
  return [...nodes.value]
    .sort((a, b) => b.messages - a.messages)
    .slice(0, 10)
    .map((n) => ({ name: n.name, ...(totals.get(n.id) ?? { replies: 0, mentions: 0 }) }))
})

const memberColumns = computed<Column<NetworkNode>[]>(() => [
  { key: 'name', label: 'Membro', onClick: (row) => (memberId.value = row.id) },
  { key: 'messages', label: 'Mensagens', num: true, format: fmt },
  { key: 'collaborators', label: 'Colaboradores', num: true, format: fmt },
  { key: 'betweenness', label: 'Intermediação', num: true, format: (v) => fmt2(Number(v)) },
])

function pickMember(payload: { index: number }) {
  const user = topUsers.value[payload.index]
  if (user) {
    memberId.value = user.user_id
  }
}
function pickBubble(payload: { index: number }) {
  const node = nodes.value[payload.index]
  if (node) {
    memberId.value = node.id
  }
}
</script>

<template>
  <AppShell v-model:days="days">
    <section id="overview" class="flex scroll-mt-20 flex-col gap-4">
      <PageHeading :title="heading" :error="error" :updated="updatedLabel">
        Atividade de mensagens do servidor no período selecionado. As notas são evidência
        de apoio. Uma pessoa toma a decisão de seleção.
      </PageHeading>

      <template v-if="overview">
        <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <StatCard label="Mensagens" :value="fmt(overview.total_messages)" :delta="deltas?.messages" />
          <StatCard label="Membros ativos" :value="fmt(overview.active_users)" :delta="deltas?.users" />
          <StatCard label="Canais" :value="fmt(overview.active_channels)" :delta="deltas?.channels" />
          <StatCard label="Mensagens por membro" :value="fmt(perMember)" />
          <StatCard label="Tamanho médio" :value="`${Math.round(overview.avg_length)} caracteres`" />
        </div>
        <div class="grid gap-4 lg:grid-cols-3">
          <Section title="Mensagens por dia" class="lg:col-span-2">
            <ChartCanvas
              label="Mensagens por dia comparadas ao período anterior"
              :build="(theme) => lineConfig(theme, dailyLabels, dailySeries, { legend: true })"
            />
          </Section>
          <Section title="Participação por canal" description="Principais canais no período.">
            <ChartCanvas
              label="Participação das mensagens por canal"
              :build="(theme) => doughnutConfig(theme, channelPicks.map((c) => c.name), channelPicks.map((c) => c.count))"
            />
          </Section>
        </div>
      </template>
      <div v-else-if="loading" class="flex flex-col gap-4" aria-busy="true">
        <Skeleton class="h-24 w-full" />
        <Skeleton class="h-72 w-full" />
        <span class="sr-only">Carregando…</span>
      </div>
    </section>

    <template v-if="overview">
      <section id="activity" class="flex scroll-mt-20 flex-col gap-4">
        <h2 class="text-xl font-semibold tracking-tight">Ritmo de atividade</h2>
        <div class="grid gap-4 lg:grid-cols-2">
          <Section title="Por dia da semana" description="Mensagens por dia da semana, em UTC.">
            <ChartCanvas
              label="Mensagens por dia da semana"
              height="h-60"
              :build="(theme) => barConfig(theme, WEEKDAYS, [{ label: 'Mensagens', data: weekdayTotals }])"
            />
          </Section>
          <Section title="Por hora" description="Mensagens por hora do dia, em UTC.">
            <ChartCanvas
              label="Mensagens por hora do dia"
              height="h-60"
              :build="(theme) => barConfig(theme, hourLabels, [{ label: 'Mensagens', data: hourTotals, color: COLORS.orangeDeep }])"
            />
          </Section>
        </div>
        <Section title="Dia da semana e hora" description="As colunas são horas em UTC. As linhas são dias da semana.">
          <Heatmap :cells="overview.hourly" />
        </Section>
      </section>

      <section id="network" class="flex scroll-mt-20 flex-col gap-4">
        <div>
          <h2 class="text-xl font-semibold tracking-tight">Rede de colaboração</h2>
          <p class="mt-1 max-w-3xl text-sm text-muted-foreground">
            As linhas ligam membros que respondem ou mencionam uns aos outros. Linhas mais
            grossas indicam mais interação. Nós maiores escrevem mais. Nós mais escuros
            conectam grupos. Passe o mouse para ver os laços de um membro. Clique para selecionar.
          </p>
        </div>
        <div class="grid gap-4 xl:grid-cols-[minmax(0,1fr)_20rem]">
          <Section title="Grafo">
            <div class="flex flex-wrap items-center gap-4">
              <Label for="min-weight" class="whitespace-nowrap">
                Força mínima do laço: <strong>{{ minWeight }}</strong>
              </Label>
              <Slider
                id="min-weight"
                class="max-w-xs flex-1"
                :min="1"
                :max="maxWeight"
                :step="1"
                :model-value="[minWeight]"
                @update:model-value="setMinWeight"
              />
              <span class="text-sm text-muted-foreground">
                {{ shownTies }} de {{ ties.length }} laços exibidos
              </span>
            </div>
            <NetworkGraph
              :nodes="nodes"
              :ties="ties"
              :min-weight="minWeight"
              :selected-id="selectedId"
              @select-node="(id) => (selection = { kind: 'node', id })"
              @select-tie="(tie) => (selection = { kind: 'tie', tie })"
              @clear="selection = null"
            />
            <p v-if="network && !nodes.length" class="text-sm text-muted-foreground">
              Sem dados de colaboração neste período.
            </p>
            <div class="flex flex-wrap items-center gap-x-5 gap-y-1 text-xs text-muted-foreground">
              <span class="flex items-center gap-1.5">
                <span class="size-3 rounded-full" style="background: #ffc2a8" />Poucas conexões
              </span>
              <span class="flex items-center gap-1.5">
                <span class="size-3 rounded-full" style="background: #b8330f" />Muitas conexões
              </span>
              <span>Tamanho do nó: mensagens</span>
              <span>Espessura da linha: respostas e menções</span>
            </div>
          </Section>
          <div class="flex flex-col gap-4">
            <Section title="Seleção" aria-live="polite">
              <template v-if="selectedNode">
                <div class="text-lg font-semibold">{{ selectedNode.name }}</div>
                <dl class="grid grid-cols-2 gap-3 text-sm">
                  <div><dt class="text-muted-foreground">Mensagens</dt><dd class="font-semibold tabular-nums">{{ fmt(selectedNode.messages) }}</dd></div>
                  <div><dt class="text-muted-foreground">Colaboradores</dt><dd class="font-semibold tabular-nums">{{ selectedNode.collaborators }}</dd></div>
                  <div><dt class="text-muted-foreground">Intermediação</dt><dd class="font-semibold tabular-nums">{{ fmt2(selectedNode.betweenness) }}</dd></div>
                  <div><dt class="text-muted-foreground">Laços visíveis</dt><dd class="font-semibold tabular-nums">{{ neighborCount(selectedNode.id, ties, minWeight) }}</dd></div>
                </dl>
                <Button size="sm" @click="memberId = selectedNode.id">Abrir detalhes do membro</Button>
              </template>
              <template v-else-if="selectedTie">
                <div class="font-semibold">{{ selectedTie.a }} ↔ {{ selectedTie.b }}</div>
                <p class="text-sm">
                  {{ selectedTie.replies }} respostas e {{ selectedTie.mentions }} menções
                  nos dois sentidos (força {{ selectedTie.weight }}).
                </p>
              </template>
              <p v-else class="text-sm text-muted-foreground">
                Clique em um membro ou em uma linha do grafo para ver os detalhes aqui.
              </p>
            </Section>
            <Section title="Principais conectores" description="Maior intermediação. Clique para selecionar.">
              <ol class="flex flex-col gap-1">
                <li v-for="node in topConnectors" :key="node.id">
                  <button
                    type="button"
                    class="flex w-full items-center justify-between rounded-md px-2 py-1.5 text-left text-sm hover:bg-muted"
                    :class="{ 'bg-muted': node.id === selectedId }"
                    @click="selection = { kind: 'node', id: node.id }"
                  >
                    <span>{{ node.name }}</span>
                    <span class="tabular-nums text-muted-foreground">{{ fmt2(node.betweenness) }}</span>
                  </button>
                </li>
              </ol>
            </Section>
          </div>
        </div>
      </section>

      <section id="members" class="flex scroll-mt-20 flex-col gap-4">
        <h2 class="text-xl font-semibold tracking-tight">Membros</h2>
        <div class="grid gap-4 lg:grid-cols-2">
          <Section title="Membros mais ativos" description="Clique em uma barra para abrir o membro.">
            <ChartCanvas
              label="Mensagens dos membros mais ativos"
              height="h-80"
              clickable
              :build="(theme) => barConfig(theme, topUsers.map((u) => u.name), [{ label: 'Mensagens', data: topUsers.map((u) => u.count) }], { horizontal: true })"
              @pick="pickMember"
            />
          </Section>
          <Section title="Respostas e menções enviadas" description="Para os dez membros mais ativos.">
            <ChartCanvas
              label="Respostas e menções enviadas pelos membros mais ativos"
              height="h-80"
              :build="(theme) => barConfig(theme, sent.map((s) => s.name), [
                { label: 'Respostas', data: sent.map((s) => s.replies), color: COLORS.orangeDeep },
                { label: 'Menções', data: sent.map((s) => s.mentions), color: COLORS.ink },
              ], { horizontal: true, stacked: true, legend: true })"
            />
          </Section>
        </div>
        <Section title="Volume e alcance" description="Cada bolha é um membro. O tamanho da bolha é a intermediação. Clique para abrir.">
          <ChartCanvas
            label="Mensagens e colaboradores de cada membro"
            clickable
            :build="(theme) => bubbleConfig(theme, nodes.map((n) => ({
              x: n.messages,
              y: n.collaborators,
              r: 5 + n.betweenness * 60,
              label: n.name,
              id: n.id,
            })), { x: 'Mensagens', y: 'Colaboradores' })"
            @pick="pickBubble"
          />
        </Section>
        <div class="grid gap-4 lg:grid-cols-2">
          <Section title="Todos os membros" description="Clique em um nome para ver os detalhes.">
            <SortableTable
              :columns="memberColumns"
              :rows="nodes"
              row-key="id"
              filter-key="name"
              filter-label="Filtrar membros"
              :initial-sort="{ key: 'messages', dir: 'desc' }"
            />
          </Section>
          <EvalHealthCard :health="health" />
        </div>
      </section>
    </template>

    <MemberSheet :member-id="memberId" :days="days" @close="memberId = null" />
  </AppShell>
</template>
