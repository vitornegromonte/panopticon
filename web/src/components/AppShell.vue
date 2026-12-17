<script setup lang="ts">
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { RANGES } from '@/lib/format'

const logo = `${import.meta.env.BASE_URL}favicon.svg`
const days = defineModel<number>('days', { required: true })

function select(value: unknown) {
  // A single toggle group reports an empty value when the active item is clicked again.
  if (value) {
    days.value = Number(value)
  }
}

const links = [
  { href: '#overview', label: 'Visão geral' },
  { href: '#activity', label: 'Atividade' },
  { href: '#network', label: 'Rede' },
  { href: '#members', label: 'Membros' },
] as const
</script>

<template>
  <div class="min-h-screen bg-background text-foreground">
    <a
      href="#content"
      class="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-md focus:bg-primary focus:px-3 focus:py-2 focus:text-primary-foreground"
    >Pular para o conteúdo</a>
    <header class="sticky top-0 z-40 border-b bg-background/90 backdrop-blur">
      <div class="mx-auto flex max-w-7xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
        <span class="flex items-center gap-2 font-semibold">
          <img :src="logo" alt="" class="size-7" width="28" height="28" />Panopticon
        </span>
        <nav class="flex gap-1" aria-label="Principal">
          <a
            v-for="link in links"
            :key="link.href"
            :href="link.href"
            class="rounded-md px-3 py-1.5 text-sm text-muted-foreground hover:bg-muted hover:text-foreground"
          >{{ link.label }}</a>
        </nav>
        <div class="ml-auto flex items-center gap-3">
          <span class="hidden text-sm text-muted-foreground sm:inline">Últimos {{ days }} dias</span>
          <ToggleGroup
            type="single"
            variant="outline"
            aria-label="Período"
            :model-value="String(days)"
            @update:model-value="select"
          >
            <ToggleGroupItem
              v-for="option in RANGES"
              :key="option"
              :value="String(option)"
              class="data-[state=on]:bg-primary data-[state=on]:text-primary-foreground"
            >
              {{ option }}d
            </ToggleGroupItem>
          </ToggleGroup>
        </div>
      </div>
    </header>
    <main id="content" tabindex="-1" class="mx-auto flex max-w-7xl flex-col gap-8 px-4 py-6 outline-none">
      <slot />
    </main>
  </div>
</template>
