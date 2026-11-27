<script setup>
import { computed } from 'vue'

const props = defineProps({
  nt: { type: String, default: '' },
  window: { type: Number, default: 60 },
  low: { type: Number, default: 0.3 },
  high: { type: Number, default: 0.7 }
})

const WIDTH = 640
const HEIGHT = 180
const PAD = { left: 38, right: 12, top: 14, bottom: 24 }

const series = computed(() => {
  const nt = (props.nt || '').toUpperCase()
  const window = props.window
  if (!nt || window <= 0 || nt.length < window) return []
  const isGc = (base) => base === 'G' || base === 'C'
  let count = 0
  for (let i = 0; i < window; i += 1) if (isGc(nt[i])) count += 1
  const values = [count / window]
  for (let i = window; i < nt.length; i += 1) {
    if (isGc(nt[i])) count += 1
    if (isGc(nt[i - window])) count -= 1
    values.push(count / window)
  }
  return values
})

const plotWidth = WIDTH - PAD.left - PAD.right
const plotHeight = HEIGHT - PAD.top - PAD.bottom

const x = (index) => {
  const n = series.value.length
  if (n <= 1) return PAD.left
  return PAD.left + (index / (n - 1)) * plotWidth
}
const y = (value) => PAD.top + (1 - value) * plotHeight

const path = computed(() =>
  series.value.map((value, index) => `${index === 0 ? 'M' : 'L'}${x(index).toFixed(1)},${y(value).toFixed(1)}`).join(' ')
)

const ticks = [0, 0.5, 1]
</script>

<template>
  <figure class="chart">
    <figcaption>
      GC 滑窗 <span>窗口 {{ window }} nt</span>
    </figcaption>
    <svg v-if="series.length" :viewBox="`0 0 ${WIDTH} ${HEIGHT}`" role="img">
      <rect
        :x="PAD.left"
        :y="y(high)"
        :width="plotWidth"
        :height="Math.max(0, y(low) - y(high))"
        class="band"
      />
      <line
        v-for="tick in ticks"
        :key="tick"
        :x1="PAD.left"
        :x2="PAD.left + plotWidth"
        :y1="y(tick)"
        :y2="y(tick)"
        class="grid"
      />
      <line :x1="PAD.left" :x2="PAD.left + plotWidth" :y1="y(low)" :y2="y(low)" class="threshold low" />
      <line :x1="PAD.left" :x2="PAD.left + plotWidth" :y1="y(high)" :y2="y(high)" class="threshold high" />
      <path :d="path" class="line" />
      <text v-for="tick in ticks" :key="`t-${tick}`" :x="PAD.left - 8" :y="y(tick) + 4" class="axis" text-anchor="end">
        {{ Math.round(tick * 100) }}%
      </text>
      <text :x="PAD.left" :y="HEIGHT - 6" class="axis">0</text>
      <text :x="PAD.left + plotWidth" :y="HEIGHT - 6" class="axis" text-anchor="end">{{ nt.length }} nt</text>
    </svg>
    <p v-else class="chart-empty">序列短于窗口长度，无法绘制</p>
  </figure>
</template>
