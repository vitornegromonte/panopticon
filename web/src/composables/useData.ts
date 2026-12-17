import { computed, onBeforeUnmount, onMounted, ref, watch, type Ref } from 'vue'

const REFRESH_MS = 60_000

/** Keep the range in the URL, so a reload or a shared link shows the same view. */
export function syncDaysToUrl(days: Ref<number>): void {
  watch(days, (value) => {
    const url = new URL(location.href)
    url.searchParams.set('days', String(value))
    history.replaceState(null, '', url)
  })
}

/**
 * Load data for the selected range. Reload when the range changes and every
 * REFRESH_MS while the page is open.
 */
export function useData<T>(load: (days: number) => Promise<T>, days: Ref<number>) {
  const data = ref<T | null>(null) as Ref<T | null>
  const error = ref('')
  const loading = ref(true)
  const updatedAt = ref<Date | null>(null)
  let timer: ReturnType<typeof setInterval> | undefined

  async function refresh() {
    try {
      data.value = await load(days.value)
      error.value = ''
      updatedAt.value = new Date()
    } catch (err) {
      error.value = `Não foi possível carregar os dados: ${(err as Error).message}`
    } finally {
      loading.value = false
    }
  }

  watch(days, () => {
    loading.value = true
    void refresh()
  })
  onMounted(() => {
    void refresh()
    timer = setInterval(refresh, REFRESH_MS)
  })
  onBeforeUnmount(() => clearInterval(timer))

  const updatedLabel = computed(() => (updatedAt.value ? updatedAt.value.toLocaleTimeString('pt-BR') : ''))
  return { data, error, loading, updatedLabel }
}
