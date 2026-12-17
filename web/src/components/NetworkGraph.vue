<script setup lang="ts">
import cytoscape, { type Core, type StylesheetJson } from 'cytoscape'
import { Maximize2, RotateCcw, ZoomIn, ZoomOut } from '@lucide/vue'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Button } from '@/components/ui/button'
import { COLORS, mixHex } from '@/lib/format'
import type { Tie } from '@/lib/network'
import { themeColors } from '@/lib/theme'
import type { NetworkNode } from '@/lib/types'

// Node color runs from light (peripheral) to dark (connector) by betweenness.
const NODE_LIGHT = '#ffc2a8'
const NODE_DARK = COLORS.orangeDeep
const ACCENT = COLORS.orange
const LABEL_LIMIT = 40

const props = defineProps<{
  nodes: NetworkNode[]
  ties: Tie[]
  minWeight: number
  selectedId: string | null
}>()
const emit = defineEmits<{
  'select-node': [id: string]
  'select-tie': [tie: Tie]
  clear: []
}>()

const container = ref<HTMLElement | null>(null)
let cy: Core | null = null
let observer: ResizeObserver | null = null

function graphStyle(): StylesheetJson {
  const theme = themeColors()
  return [
    {
      selector: 'node',
      style: {
        label: 'data(label)',
        'font-size': 11,
        'font-weight': 500,
        'min-zoomed-font-size': 7,
        'background-color': 'data(color)',
        'border-width': 2,
        'border-color': theme.surface,
        width: 'data(size)',
        height: 'data(size)',
        color: theme.ink,
        'text-valign': 'bottom',
        'text-margin-y': 5,
        'text-background-color': theme.surface,
        'text-background-opacity': 0.85,
        'text-background-padding': '2px',
        'text-background-shape': 'roundrectangle',
        'transition-property': 'opacity, border-width',
        'transition-duration': 120,
      },
    },
    {
      selector: 'edge',
      style: {
        width: 'data(width)',
        'line-color': theme.muted,
        opacity: (edge: cytoscape.EdgeSingular) => edge.data('strength'),
        'curve-style': 'straight',
      },
    },
    { selector: 'node.hover', style: { label: 'data(name)', 'z-index': 10 } },
    { selector: 'edge.hover', style: { 'line-color': ACCENT, opacity: 0.9 } },
    { selector: '.faded', style: { opacity: 0.1, 'text-opacity': 0 } },
    { selector: 'node.picked', style: { label: 'data(name)', 'border-color': ACCENT, 'border-width': 4, 'z-index': 11 } },
    { selector: 'edge.picked', style: { 'line-color': ACCENT, opacity: 0.95 } },
  ]
}

function hover(target: cytoscape.NodeSingular | cytoscape.EdgeSingular) {
  if (!cy) {
    return
  }
  const group = target.isNode() ? target.closedNeighborhood() : target.connectedNodes().union(target)
  cy.batch(() => {
    cy?.elements().not(group).addClass('faded')
    group.addClass('hover')
  })
}

function unhover() {
  cy?.batch(() => cy?.elements().removeClass('faded hover'))
}

function applyFilter() {
  if (!cy) {
    return
  }
  const instance = cy
  instance.batch(() => {
    instance.edges().forEach((edge) => {
      edge.style('display', edge.data('weight') >= props.minWeight ? 'element' : 'none')
    })
  })
}

function applySelection() {
  if (!cy) {
    return
  }
  const instance = cy
  instance.batch(() => {
    instance.elements().removeClass('picked')
    if (props.selectedId) {
      const node = instance.getElementById(props.selectedId)
      node.addClass('picked')
      node.connectedEdges().addClass('picked')
    }
  })
}

function runLayout(animate: boolean) {
  if (!cy) {
    return
  }
  cy.layout({
    name: 'cose',
    animate,
    animationDuration: 400,
    fit: true,
    padding: 40,
    randomize: true,
    nodeRepulsion: () => 600_000,
    idealEdgeLength: (edge: cytoscape.EdgeSingular) => 260 - 120 * edge.data('strength'),
    edgeElasticity: (edge: cytoscape.EdgeSingular) => 60 + 140 * edge.data('strength'),
    gravity: 0.15,
    numIter: 1800,
    nodeOverlap: 60,
  } as cytoscape.LayoutOptions).run()
}

function build() {
  cy?.destroy()
  cy = null
  const el = container.value
  if (!el || props.nodes.length === 0) {
    return
  }
  const maxBetweenness = Math.max(0, ...props.nodes.map((n) => n.betweenness))
  const maxWeight = Math.max(1, ...props.ties.map((t) => t.weight))
  const showAllLabels = props.nodes.length <= LABEL_LIMIT
  const topByMessages = new Set(
    [...props.nodes].sort((a, b) => b.messages - a.messages).slice(0, 12).map((n) => n.id),
  )
  cy = cytoscape({
    container: el,
    elements: [
      ...props.nodes.map((node) => {
        const share = maxBetweenness > 0 ? node.betweenness / maxBetweenness : 0
        return {
          data: {
            id: node.id,
            name: node.name,
            label: showAllLabels || topByMessages.has(node.id) ? node.name : '',
            size: 20 + Math.sqrt(node.messages) * 4,
            color: mixHex(NODE_LIGHT, NODE_DARK, share),
          },
        }
      }),
      ...props.ties.map((tie) => {
        const strength = maxWeight > 1 ? (tie.weight - 1) / (maxWeight - 1) : 0.5
        return {
          data: {
            id: tie.id,
            source: tie.a,
            target: tie.b,
            weight: tie.weight,
            width: 1.5 + 6.5 * strength,
            strength: 0.2 + 0.6 * strength,
          },
        }
      }),
    ],
    style: graphStyle(),
    minZoom: 0.3,
    maxZoom: 2.5,
    wheelSensitivity: 0.25,
  })
  cy.on('mouseover', 'node, edge', (event) => {
    hover(event.target)
    el.style.cursor = 'pointer'
  })
  cy.on('mouseout', 'node, edge', () => {
    unhover()
    el.style.cursor = ''
  })
  cy.on('tap', 'node', (event) => emit('select-node', event.target.id()))
  cy.on('tap', 'edge', (event) => {
    const tie = props.ties.find((t) => t.id === event.target.id())
    if (tie) {
      emit('select-tie', tie)
    }
  })
  cy.on('tap', (event) => {
    if (event.target === cy) {
      emit('clear')
    }
  })
  applyFilter()
  runLayout(false)
  applySelection()
}

function zoomBy(factor: number) {
  if (!cy) {
    return
  }
  cy.zoom({
    level: cy.zoom() * factor,
    renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 },
  })
}

onMounted(() => {
  build()
  if (container.value) {
    observer = new ResizeObserver(() => cy?.resize())
    observer.observe(container.value)
  }
})
watch(() => [props.nodes, props.ties], build)
watch(() => props.minWeight, applyFilter)
watch(() => props.selectedId, applySelection)
onBeforeUnmount(() => {
  observer?.disconnect()
  cy?.destroy()
  cy = null
})
</script>

<template>
  <div class="relative">
    <div
      ref="container"
      class="h-[34rem] w-full rounded-md border bg-card"
      role="img"
      aria-label="Grafo de colaboração. Cada nó é um membro e cada linha é um laço de respostas ou menções."
    />
    <div class="absolute right-2 top-2 flex flex-col gap-1">
      <Button variant="outline" size="icon-sm" aria-label="Aproximar" @click="zoomBy(1.3)">
        <ZoomIn />
      </Button>
      <Button variant="outline" size="icon-sm" aria-label="Afastar" @click="zoomBy(1 / 1.3)">
        <ZoomOut />
      </Button>
      <Button variant="outline" size="icon-sm" aria-label="Ajustar grafo" @click="cy?.fit(undefined, 40)">
        <Maximize2 />
      </Button>
      <Button variant="outline" size="icon-sm" aria-label="Recalcular layout" @click="runLayout(true)">
        <RotateCcw />
      </Button>
    </div>
  </div>
</template>
