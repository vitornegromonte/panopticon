<script setup lang="ts">
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import type { Score } from '@/lib/types'

defineProps<{ score: Score }>()
const when = (ms: number) => new Date(ms).toLocaleString('pt-BR')
</script>

<template>
  <Card>
    <CardHeader>
      <CardDescription>
        <h3>{{ score.variable }}</h3>
      </CardDescription>
      <CardTitle class="text-2xl tabular-nums">{{ score.score }} / 5</CardTitle>
      <div><Badge variant="secondary">{{ score.model }}</Badge></div>
    </CardHeader>
    <CardContent class="flex flex-col gap-3 text-sm">
      <p v-if="score.rationale">{{ score.rationale }}</p>
      <ul v-if="score.evidence.length" class="flex list-disc flex-col gap-1.5 pl-5">
        <li v-for="item in score.evidence" :key="item.message_id">
          <span class="text-muted-foreground">
            {{ item.channel_name }} · {{ when(item.created_at) }} —
          </span>{{ item.snippet }}
        </li>
      </ul>
    </CardContent>
  </Card>
</template>
