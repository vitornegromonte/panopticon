<script setup lang="ts">
import { computed } from 'vue'
import Section from '@/components/Section.vue'
import { Badge } from '@/components/ui/badge'
import { fmt } from '@/lib/format'
import type { EvalHealth } from '@/lib/types'

const props = defineProps<{ health: EvalHealth | null }>()
const lastRun = computed(() =>
  props.health?.last_run ? new Date(props.health.last_run).toLocaleString('pt-BR') : 'desconhecida',
)
</script>

<template>
  <Section title="Status da avaliação">
    <p v-if="!health || health.scores === 0" class="text-sm text-muted-foreground">
      Nenhuma avaliação executada ainda. Execute <code class="rounded bg-muted px-1 py-0.5 font-mono text-xs">uv run discord-analytics-eval</code>.
    </p>
    <p v-else class="text-sm text-muted-foreground">
      Última execução {{ lastRun }} · <Badge variant="secondary">{{ health.model }}</Badge> ·
      {{ fmt(health.scores) }} notas para {{ fmt(health.users) }} membros · prompt
      <code class="rounded bg-muted px-1 py-0.5 font-mono text-xs">{{ health.prompt_hash?.slice(0, 8) }}</code>
    </p>
  </Section>
</template>
