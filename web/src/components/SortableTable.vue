<script setup lang="ts" generic="Row extends Record<string, any>">
import { ArrowDown, ArrowUp, ArrowUpDown } from '@lucide/vue'
import { computed, ref } from 'vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
  Table,
  TableBody,
  TableCell,
  TableEmpty,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'

export interface Column<R> {
  key: string
  label: string
  num?: boolean
  format?: (value: any) => string
  onClick?: (row: R) => void
}

const props = withDefaults(
  defineProps<{
    columns: Column<Row>[]
    rows: Row[]
    rowKey?: string
    initialSort?: { key: string; dir: 'asc' | 'desc' }
    filterKey?: string
    filterLabel?: string
    emptyText?: string
  }>(),
  {
    rowKey: 'id',
    initialSort: undefined,
    filterKey: undefined,
    filterLabel: 'Filtrar',
    emptyText: 'Sem dados neste período.',
  },
)

const query = ref('')
const sortKey = ref<string | null>(props.initialSort?.key ?? null)
const sortDir = ref<'asc' | 'desc'>(props.initialSort?.dir ?? 'asc')

const visible = computed(() => {
  const needle = query.value.trim().toLowerCase()
  let rows = props.rows
  if (props.filterKey && needle) {
    const key = props.filterKey
    rows = rows.filter((row) => String(row[key]).toLowerCase().includes(needle))
  }
  const key = sortKey.value
  if (!key) {
    return rows
  }
  const col = props.columns.find((c) => c.key === key)
  const sign = sortDir.value === 'asc' ? 1 : -1
  return [...rows].sort((a, b) =>
    col?.num
      ? (Number(a[key]) - Number(b[key])) * sign
      : String(a[key]).localeCompare(String(b[key])) * sign,
  )
})

function sortBy(col: Column<Row>) {
  if (sortKey.value === col.key) {
    sortDir.value = sortDir.value === 'asc' ? 'desc' : 'asc'
  } else {
    sortKey.value = col.key
    sortDir.value = col.num ? 'desc' : 'asc'
  }
}

function ariaSort(col: Column<Row>) {
  if (sortKey.value !== col.key) {
    return undefined
  }
  return sortDir.value === 'asc' ? 'ascending' : 'descending'
}

function display(col: Column<Row>, row: Row): string {
  return col.format ? col.format(row[col.key]) : String(row[col.key])
}
</script>

<template>
  <div class="flex flex-col gap-3">
    <Input
      v-if="filterKey"
      v-model="query"
      type="search"
      class="max-w-xs"
      :placeholder="filterLabel"
      :aria-label="filterLabel"
    />
    <div class="max-h-96 overflow-auto rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead
              v-for="col in columns"
              :key="col.key"
              :aria-sort="ariaSort(col)"
              :class="{ 'text-right': col.num }"
            >
              <Button variant="ghost" size="sm" class="-mx-2 h-7" @click="sortBy(col)">
                {{ col.label }}
                <ArrowUp v-if="sortKey === col.key && sortDir === 'asc'" aria-hidden="true" />
                <ArrowDown v-else-if="sortKey === col.key" aria-hidden="true" />
                <ArrowUpDown v-else class="opacity-40" aria-hidden="true" />
              </Button>
            </TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          <TableRow v-for="row in visible" :key="row[rowKey]">
            <TableCell
              v-for="col in columns"
              :key="col.key"
              :class="{ 'text-right tabular-nums': col.num }"
            >
              <button
                v-if="col.onClick"
                type="button"
                class="font-medium underline-offset-4 hover:underline"
                @click="col.onClick(row)"
              >
                {{ row[col.key] }}
              </button>
              <span v-else>{{ display(col, row) }}</span>
            </TableCell>
          </TableRow>
          <TableEmpty v-if="!visible.length" :colspan="columns.length">{{ emptyText }}</TableEmpty>
        </TableBody>
      </Table>
    </div>
  </div>
</template>
