import type { ChartConfiguration, ChartOptions } from 'chart.js'
import { PALETTE } from './format'
import type { ThemeColors } from './theme'
import type { ChartSeries } from './types'

/** Plain axis options. Chart.js types each axis kind separately, so build them loosely. */
type Axis = Record<string, unknown>
type Scales = Record<string, Axis>

/** Line, bar and bubble charts all use cartesian axes. */
function asScales(scales: Scales): ChartOptions<'line'>['scales'] {
  return scales as ChartOptions<'line'>['scales']
}

function axisDefaults(theme: ThemeColors): { x: Axis; y: Axis } {
  return {
    x: { ticks: { maxTicksLimit: 10, color: theme.muted }, grid: { display: false } },
    y: {
      beginAtZero: true,
      ticks: { precision: 0, color: theme.muted },
      grid: { color: theme.line },
    },
  }
}

function legend(theme: ThemeColors, display: boolean) {
  return { display, labels: { color: theme.ink, usePointStyle: true, boxWidth: 8 } }
}

/**
 * Line chart with one or more series that share the same labels.
 * A series may set `dashed`, `fill`, or `axis: "right"`. The right axis runs
 * from 1 to 5, so it fits evaluation scores.
 */
export function lineConfig(
  theme: ThemeColors,
  labels: string[],
  series: ChartSeries[],
  options: { yMax?: number; legend?: boolean } = {},
): ChartConfiguration<'line'> {
  const axes = axisDefaults(theme)
  const scales: Scales = { x: axes.x, y: { ...axes.y, max: options.yMax } }
  if (series.some((item) => item.axis === 'right')) {
    scales.y1 = {
      position: 'right',
      min: 1,
      max: 5,
      ticks: { stepSize: 1, color: theme.muted },
      grid: { drawOnChartArea: false },
    }
  }
  return {
    type: 'line',
    data: {
      labels,
      datasets: series.map((item, index) => {
        const color = item.color ?? PALETTE[index % PALETTE.length]
        const right = item.axis === 'right'
        return {
          label: item.label,
          data: item.data,
          borderColor: color,
          backgroundColor: item.fill ? `${color}26` : color,
          fill: Boolean(item.fill),
          yAxisID: right ? 'y1' : 'y',
          borderDash: item.dashed ? [6, 4] : [],
          tension: 0.3,
          pointRadius: right ? 4 : 2,
          pointHoverRadius: 6,
          borderWidth: item.dashed ? 1.5 : 2,
          spanGaps: true,
        }
      }),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 250 },
      interaction: { mode: 'index', intersect: false },
      plugins: { legend: legend(theme, options.legend ?? false), tooltip: { mode: 'index', intersect: false } },
      scales: asScales(scales),
    },
  }
}

export interface BarSeries { label: string; data: number[]; color?: string }

export function barConfig(
  theme: ThemeColors,
  labels: string[],
  series: BarSeries[],
  options: { horizontal?: boolean; stacked?: boolean; legend?: boolean } = {},
): ChartConfiguration<'bar'> {
  const axes = axisDefaults(theme)
  const horizontal = options.horizontal ?? false
  const stacked = options.stacked ?? false
  const category = { ...axes.x, ticks: { color: theme.muted, autoSkip: false }, stacked }
  const value = { ...axes.y, stacked }
  return {
    type: 'bar',
    data: {
      labels,
      datasets: series.map((item, index) => ({
        label: item.label,
        data: item.data,
        backgroundColor: item.color ?? PALETTE[index % PALETTE.length],
        borderRadius: 3,
        maxBarThickness: 28,
      })),
    },
    options: {
      indexAxis: horizontal ? 'y' : 'x',
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 250 },
      plugins: { legend: legend(theme, options.legend ?? false) },
      scales: asScales(
        horizontal ? { x: value, y: { ...category, grid: { display: false } } } : { x: category, y: value },
      ),
    },
  }
}

export function doughnutConfig(
  theme: ThemeColors,
  labels: string[],
  data: number[],
): ChartConfiguration<'doughnut'> {
  return {
    type: 'doughnut',
    data: {
      labels,
      datasets: [
        {
          data,
          backgroundColor: labels.map((_, i) => PALETTE[i % PALETTE.length]),
          borderColor: theme.surface,
          borderWidth: 2,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '62%',
      animation: { duration: 250 },
      plugins: { legend: { ...legend(theme, true), position: 'bottom' } },
    },
  }
}

export interface BubblePoint { x: number; y: number; r: number; label: string; id: string }

export function bubbleConfig(
  theme: ThemeColors,
  points: BubblePoint[],
  axisTitles: { x: string; y: string },
): ChartConfiguration<'bubble'> {
  const axes = axisDefaults(theme)
  const title = (text: string) => ({ display: true, text, color: theme.muted })
  return {
    type: 'bubble',
    data: {
      datasets: [
        {
          label: 'Membros',
          data: points,
          backgroundColor: `${PALETTE[0]}99`,
          borderColor: PALETTE[0],
          hoverBackgroundColor: PALETTE[0],
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 250 },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (item) => {
              const raw = item.raw as BubblePoint
              return `${raw.label}: ${raw.x} mensagens, ${raw.y} colaboradores`
            },
          },
        },
      },
      scales: asScales({
        x: { ...axes.x, beginAtZero: true, title: title(axisTitles.x), grid: { color: theme.line } },
        y: { ...axes.y, title: title(axisTitles.y) },
      }),
    },
  }
}
