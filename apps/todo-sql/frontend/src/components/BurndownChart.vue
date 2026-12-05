<script setup lang="ts">
import { computed } from 'vue'
import type { BurndownPoint } from '../reportsApi'

const props = defineProps<{
  points: BurndownPoint[]
}>()

const WIDTH = 600
const HEIGHT = 160
const PAD = 8

const peak = computed(() => Math.max(1, ...props.points.map((p) => p.remaining)))

// one point per day, spread over the width; a single day is drawn as a dot in the middle
const line = computed(() =>
  props.points
    .map((p, i) => {
      const x = props.points.length === 1 ? WIDTH / 2 : PAD + (i * (WIDTH - 2 * PAD)) / (props.points.length - 1)
      const y = HEIGHT - PAD - (p.remaining * (HEIGHT - 2 * PAD)) / peak.value
      return `${Math.round(x * 10) / 10},${Math.round(y * 10) / 10}`
    })
    .join(' '),
)

const summary = computed(() => {
  const first = props.points[0]
  const last = props.points[props.points.length - 1]
  return `Tasks remaining, ${first.date} to ${last.date}: from ${first.remaining} to ${last.remaining}`
})
</script>

<template>
  <figure v-if="points.length > 0" class="burndown">
    <svg class="burndown-chart" :viewBox="`0 0 ${WIDTH} ${HEIGHT}`" role="img" :aria-label="summary" preserveAspectRatio="none">
      <polyline class="burndown-line" :points="line" fill="none" />
    </svg>
    <figcaption class="burndown-caption muted">
      <span class="burndown-from">{{ points[0].date }}</span>
      <span class="burndown-peak">most remaining: {{ peak }}</span>
      <span class="burndown-to">{{ points[points.length - 1].date }}</span>
    </figcaption>
  </figure>
  <p v-else class="empty burndown-empty">Not enough history for a burndown yet.</p>
</template>
