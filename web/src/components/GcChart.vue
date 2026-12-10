<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  nt: { type: String, default: '' },
  window: { type: Number, default: 60 },
  low: { type: Number, default: 0.3 },
  high: { type: Number, default: 0.7 }
})

const WIDTH = 720
const HEIGHT = 220
const PAD = { left: 46, right: 18, top: 18, bottom: 30 }

const cursorIndex = ref(null)
const hovering = ref(false)

const sequence = computed(() => (props.nt || '').toUpperCase())

const series = computed(() => {
  const nt = sequence.value
  const window = Math.max(1, Number(props.window) || 60)
  if (!nt || nt.length < window) return []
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

const xOf = (index) => {
  const n = series.value.length
  if (n <= 1) return PAD.left + plotWidth / 2
  return PAD.left + (index / (n - 1)) * plotWidth
}

const yOf = (value) => PAD.top + (1 - Math.min(1, Math.max(0, value))) * plotHeight

const linePath = computed(() =>
  series.value
    .map((value, index) => `${index === 0 ? 'M' : 'L'}${xOf(index).toFixed(1)},${yOf(value).toFixed(1)}`)
    .join(' ')
)

const areaPath = computed(() => {
  if (!series.value.length) return ''
  const base = yOf(0)
  return `${linePath.value} L${xOf(series.value.length - 1).toFixed(1)},${base.toFixed(1)} L${xOf(0).toFixed(1)},${base.toFixed(1)} Z`
})

const yTicks = [0, 0.25, 0.5, 0.75, 1]
const xTicks = computed(() => {
  const n = series.value.length
  if (!n) return []
  const positions = [0, 0.25, 0.5, 0.75, 1]
  const window = Number(props.window) || 60
  return positions.map((ratio) => {
    const index = Math.round(ratio * (n - 1))
    return { index, label: `${index + window}` }
  })
})

const bandTop = computed(() => yOf(props.high))
const bandHeight = computed(() => Math.max(0, yOf(props.low) - yOf(props.high)))

const cursor = computed(() => {
  const index = cursorIndex.value
  if (index === null || !series.value.length) return null
  const value = series.value[index]
  return {
    index,
    value,
    left: (xOf(index) / WIDTH) * 100,
    top: (yOf(value) / HEIGHT) * 100,
    bp: index + (Number(props.window) || 60),
    outside: value < props.low || value > props.high
  }
})

const summary = computed(() => {
  if (!series.value.length) {
    return `序列长度 ${sequence.value.length} nt 小于窗口 ${props.window} nt，无法计算滑窗 GC`
  }
  const values = series.value
  const min = Math.min(...values)
  const max = Math.max(...values)
  return `滑窗 GC 曲线，窗口 ${props.window} nt，共 ${values.length} 个窗口，最低 ${(min * 100).toFixed(1)}%，最高 ${(max * 100).toFixed(1)}%，允许区间 ${(props.low * 100).toFixed(0)}% 到 ${(props.high * 100).toFixed(0)}%`
})

function indexFromClientX(event) {
  const svg = event.currentTarget.ownerSVGElement || event.currentTarget
  const rect = svg.getBoundingClientRect()
  if (!rect.width) return null
  const viewX = ((event.clientX - rect.left) / rect.width) * WIDTH
  const ratio = (viewX - PAD.left) / plotWidth
  const clamped = Math.min(1, Math.max(0, ratio))
  return Math.round(clamped * (series.value.length - 1))
}

function onPointerMove(event) {
  if (!series.value.length) return
  const index = indexFromClientX(event)
  if (index !== null) {
    cursorIndex.value = index
    hovering.value = true
  }
}

function onPointerLeave() {
  hovering.value = false
}

function onKeydown(event) {
  if (!series.value.length) return
  const last = series.value.length - 1
  const step = event.shiftKey ? 10 : 1
  const current = cursorIndex.value ?? 0
  let next = current
  if (event.key === 'ArrowRight') next = Math.min(last, current + step)
  else if (event.key === 'ArrowLeft') next = Math.max(0, current - step)
  else if (event.key === 'Home') next = 0
  else if (event.key === 'End') next = last
  else return
  event.preventDefault()
  cursorIndex.value = next
  hovering.value = true
}
</script>

<template>
  <figure class="chart">
    <div class="chart-head">
      <h3>滑窗 GC</h3>
      <span>窗口 {{ window }} nt · 允许 {{ (low * 100).toFixed(0) }}–{{ (high * 100).toFixed(0) }}%</span>
    </div>

    <template v-if="series.length">
      <div class="chart-plot">
        <svg
          :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
          role="img"
          tabindex="0"
          :aria-label="summary"
          @mousemove="onPointerMove"
          @mouseleave="onPointerLeave"
          @keydown="onKeydown"
          @blur="onPointerLeave"
        >
          <rect :x="PAD.left" :y="PAD.top" :width="plotWidth" :height="plotHeight" fill="transparent" />

          <rect
            class="band"
            :x="PAD.left"
            :y="bandTop"
            :width="plotWidth"
            :height="bandHeight"
          />
          <line
            class="band-edge"
            :x1="PAD.left"
            :x2="PAD.left + plotWidth"
            :y1="bandTop"
            :y2="bandTop"
          />
          <line
            class="band-edge"
            :x1="PAD.left"
            :x2="PAD.left + plotWidth"
            :y1="bandTop + bandHeight"
            :y2="bandTop + bandHeight"
          />

          <g>
            <line
              v-for="tick in yTicks"
              :key="`gy-${tick}`"
              class="grid-line"
              :x1="PAD.left"
              :x2="PAD.left + plotWidth"
              :y1="yOf(tick)"
              :y2="yOf(tick)"
            />
            <text
              v-for="tick in yTicks"
              :key="`ty-${tick}`"
              class="axis-text"
              :x="PAD.left - 8"
              :y="yOf(tick) + 4"
              text-anchor="end"
            >
              {{ Math.round(tick * 100) }}%
            </text>
          </g>

          <line
            class="threshold"
            :x1="PAD.left"
            :x2="PAD.left + plotWidth"
            :y1="yOf(high)"
            :y2="yOf(high)"
          />
          <line
            class="threshold"
            :x1="PAD.left"
            :x2="PAD.left + plotWidth"
            :y1="yOf(low)"
            :y2="yOf(low)"
          />
          <text class="threshold-text" :x="PAD.left + plotWidth - 2" :y="yOf(high) - 4" text-anchor="end">
            上限 {{ (high * 100).toFixed(0) }}%
          </text>
          <text class="threshold-text" :x="PAD.left + plotWidth - 2" :y="yOf(low) + 12" text-anchor="end">
            下限 {{ (low * 100).toFixed(0) }}%
          </text>

          <path class="area" :d="areaPath" />
          <path v-if="series.length > 1" class="curve" :d="linePath" />
          <circle
            v-else
            class="cursor-dot"
            :cx="xOf(0)"
            :cy="yOf(series[0])"
            r="3.5"
          />

          <line
            v-if="cursor"
            class="crosshair"
            :x1="xOf(cursor.index)"
            :x2="xOf(cursor.index)"
            :y1="PAD.top"
            :y2="PAD.top + plotHeight"
          />
          <circle
            v-if="cursor"
            class="cursor-dot"
            :cx="xOf(cursor.index)"
            :cy="yOf(cursor.value)"
            r="3.5"
          />

          <text
            v-for="tick in xTicks"
            :key="`tx-${tick.index}`"
            class="axis-text"
            :x="xOf(tick.index)"
            :y="HEIGHT - 8"
            :text-anchor="tick.index === 0 ? 'start' : tick.index === series.length - 1 ? 'end' : 'middle'"
          >
            {{ tick.label }}
          </text>
        </svg>

        <div
          v-if="cursor && hovering"
          class="chart-tooltip"
          :class="{ 'is-outside': cursor.outside }"
          :style="{ left: `${cursor.left}%`, top: `${cursor.top}%` }"
        >
          第 {{ cursor.index + 1 }} 窗口 · 末端 {{ cursor.bp }} bp<br />
          GC <b>{{ (cursor.value * 100).toFixed(1) }}%</b>
          <template v-if="cursor.outside"> · 越界</template>
        </div>
      </div>

      <p class="sr-only" aria-live="polite">
        <template v-if="cursor">
          第 {{ cursor.index + 1 }} 个窗口，末端 {{ cursor.bp }} bp，GC {{ (cursor.value * 100).toFixed(1) }}%
        </template>
      </p>
      <p class="hint">鼠标悬停或用 Tab 聚焦后按方向键逐窗口查看（按住 Shift 每次 10 个窗口）。</p>
    </template>

    <p v-else class="chart-empty">
      序列长度 {{ sequence.length }} nt 小于窗口 {{ window }} nt，无法计算滑窗 GC；可缩小滑窗长度后重新求解。
    </p>
  </figure>
</template>
