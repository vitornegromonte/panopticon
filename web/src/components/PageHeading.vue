<script setup lang="ts">
import { Alert, AlertDescription } from '@/components/ui/alert'

defineProps<{ title: string; error?: string; updated?: string }>()
</script>

<template>
  <div class="flex flex-col gap-2">
    <h1 class="text-2xl font-semibold tracking-tight">{{ title }}</h1>
    <p class="max-w-3xl text-sm text-muted-foreground"><slot /></p>
    <Alert v-if="error" variant="destructive" role="alert">
      <AlertDescription>{{ error }}</AlertDescription>
    </Alert>
    <p v-if="updated" class="text-xs text-muted-foreground">
      Atualizado às {{ updated }}. Atualiza a cada minuto.
    </p>
  </div>
</template>
