<script setup lang="ts">
import { computed } from 'vue'
import type { BurndownPoint } from '../reportsApi'

const props = defineProps<{ points: BurndownPoint[] }>()

const WIDTH = 600
const HEIGHT = 160
const PADDING = 8

const round = (value: number): number => Math.round(value * 10) / 10

const first = computed<BurndownPoint | undefined>(() => props.points[0])
const last = computed<BurndownPoint | undefined>(() => props.points[props.points.length - 1])

const peak = computed<number>(() =>
  Math.max(1, ...props.points.map((point) => point.remaining)),
)

const polylinePoints = computed<string>(() => {
  const count = props.points.length
  return props.points
    .map((point, index) => {
      const x =
        count === 1 ? WIDTH / 2 : PADDING + (index * (WIDTH - PADDING * 2)) / (count - 1)
      const y = HEIGHT - PADDING - (point.remaining * (HEIGHT - PADDING * 2)) / peak.value
      return `${round(x)},${round(y)}`
    })
    .join(' ')
})

const ariaLabel = computed<string>(() => {
  if (!first.value || !last.value) return ''
  return `Tasks remaining, ${first.value.date} to ${last.value.date}: from ${first.value.remaining} to ${last.value.remaining}`
})
</script>

<template>
  <p v-if="points.length === 0" class="empty burndown-empty">
    Not enough history for a burndown yet.
  </p>
  <figure v-else class="burndown">
    <svg
      class="burndown-chart"
      viewBox="0 0 600 160"
      role="img"
      preserveAspectRatio="none"
      :aria-label="ariaLabel"
    >
      <polyline class="burndown-line" fill="none" :points="polylinePoints" />
    </svg>
    <figcaption class="burndown-caption muted">
      <span class="burndown-from">{{ first?.date }}</span>
      <span class="burndown-peak">most remaining: {{ peak }}</span>
      <span class="burndown-to">{{ last?.date }}</span>
    </figcaption>
  </figure>
</template>