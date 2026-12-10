<script setup>
import { computed } from 'vue'
import GcChart from './GcChart.vue'

const props = defineProps({
  result: { type: Object, default: null },
  weights: { type: Object, default: () => ({}) },
  hostLabel: { type: String, default: '' },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' },
  sample: { type: String, default: '' }
})

const emit = defineEmits(['clear', 'retry', 'sample', 'toast'])

const STOP_CODONS = new Set(['TAA', 'TAG', 'TGA'])
const CODONS_PER_LINE = 20

const params = computed(() => props.result?.params || {})
const violations = computed(() => props.result?.violations || [])
const feasible = computed(() => Boolean(props.result?.feasible ?? props.result?.ok))

const lines = computed(() => {
  const nt = (props.result?.nt || '').toUpperCase()
  const groups = []
  for (let i = 0; i < nt.length; i += 3) groups.push(nt.slice(i, i + 3))
  const rows = []
  for (let i = 0; i < groups.length; i += CODONS_PER_LINE) {
    rows.push({
      start: i * 3 + 1,
      codons: groups.slice(i, i + CODONS_PER_LINE)
    })
  }
  return rows
})

const fasta = computed(() => {
  if (!props.result) return ''
  const lines70 = (props.result.nt.match(/.{1,70}/g) || []).join('\n')
  const cai = Number(props.result.cai).toFixed(3)
  const gc = (Number(props.result.gc) * 100).toFixed(1)
  return `>codon_design host=${props.hostLabel || props.result.host} cai=${cai} gc=${gc}%\n${lines70}\n`
})

const caiLevel = computed(() => {
  if (!props.result) return ''
  const value = Number(props.result.cai)
  if (value >= 0.8) return 'is-success'
  if (value >= 0.6) return 'is-warn'
  return 'is-danger'
})

const gcLevel = computed(() => {
  if (!props.result) return ''
  const value = Number(props.result.gc)
  const low = numberOr(params.value.gc_min, 0.4)
  const high = numberOr(params.value.gc_max, 0.6)
  if (value >= low && value <= high) return 'is-success'
  if (value >= low - 0.05 && value <= high + 0.05) return 'is-warn'
  return 'is-danger'
})

const violationLevel = computed(() => {
  const count = violations.value.length
  if (count === 0) return 'is-success'
  if (count <= 2) return 'is-warn'
  return 'is-danger'
})

const paramChips = computed(() => {
  if (!props.result) return []
  const p = params.value
  const chips = [{ label: '宿主', value: props.hostLabel || props.result.host || '—' }]
  if (p.gc_min !== undefined || p.gc_max !== undefined) {
    chips.push({
      label: '全局 GC',
      value: `${pct(p.gc_min, 40)}–${pct(p.gc_max, 60)}%`
    })
  }
  if (p.window !== undefined) {
    chips.push({ label: '滑窗', value: `${p.window} nt` })
    chips.push({
      label: '滑窗 GC',
      value: `${pct(p.window_min, 30)}–${pct(p.window_max, 70)}%`
    })
  }
  if (p.max_run !== undefined) chips.push({ label: '同聚物', value: `≤ ${p.max_run}` })
  chips.push({ label: '种子', value: `${p.seed ?? 0}` })
  if (p.iterations !== undefined) chips.push({ label: '迭代', value: `${p.iterations}` })
  if (props.result.id) chips.push({ label: '记录', value: `#${props.result.id}` })
  return chips
})

function numberOr(value, fallback) {
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : fallback
}

function pct(value, fallback) {
  return Math.round(numberOr(value, fallback / 100) * 100)
}

function codonClass(codon) {
  if (STOP_CODONS.has(codon)) return ''
  const weight = props.weights?.[codon]
  if (weight === undefined) return 'is-mid'
  if (weight >= 0.9) return 'is-high'
  if (weight >= 0.55) return 'is-mid'
  return 'is-low'
}

async function copyFasta() {
  const text = fasta.value
  if (!text) return
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text)
    } else {
      throw new Error('clipboard unavailable')
    }
    emit('toast', '已复制 FASTA 到剪贴板')
  } catch {
    const helper = document.createElement('textarea')
    helper.value = text
    helper.setAttribute('readonly', '')
    helper.style.position = 'fixed'
    helper.style.opacity = '0'
    document.body.appendChild(helper)
    helper.select()
    let copied = false
    try {
      copied = document.execCommand('copy')
    } catch {
      copied = false
    }
    document.body.removeChild(helper)
    emit('toast', copied ? '已复制 FASTA 到剪贴板' : '复制失败，请手动选择序列复制')
  }
}

function downloadFasta() {
  if (!fasta.value) return
  const blob = new Blob([fasta.value], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `codon_design_${props.result.id || 'result'}.fasta`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
  emit('toast', '已下载 FASTA 文件')
}
</script>

<template>
  <section class="panel result-panel">
    <div class="panel-header">
      <div>
        <h2>设计结果</h2>
        <p v-if="result">独立校验器复核 · 记录 #{{ result.id ?? '—' }}</p>
        <p v-else>优化后的核酸序列与约束满足情况</p>
      </div>
      <button v-if="result && !loading" class="btn btn-ghost" type="button" @click="emit('clear')">
        清空
      </button>
    </div>

    <!-- 加载态 -->
    <div v-if="loading" class="skeleton" aria-busy="true" aria-live="polite">
      <p class="skeleton-caption">正在求解：精确 DP 搜索模式约束，再用退火修复 GC 约束，序列越长耗时越久…</p>
      <div class="skeleton-cards">
        <div class="skeleton-card"></div>
        <div class="skeleton-card"></div>
        <div class="skeleton-card"></div>
      </div>
      <div class="skeleton-chart"></div>
      <div class="skeleton-line" style="width: 88%"></div>
      <div class="skeleton-line" style="width: 76%"></div>
      <div class="skeleton-line" style="width: 64%"></div>
    </div>

    <!-- 错误态 -->
    <div v-else-if="error" class="error-state" role="alert">
      <span class="empty-icon" aria-hidden="true">!</span>
      <h3>设计未完成</h3>
      <p>参数已保留，检查后可直接重试。若提示约束不可行，可放宽 GC 区间或关闭部分约束。</p>
      <p class="error-detail">{{ error }}</p>
      <button class="btn btn-primary" style="width: auto" type="button" @click="emit('retry')">
        重试求解
      </button>
    </div>

    <!-- 空态 -->
    <div v-else-if="!result" class="empty-state">
      <span class="empty-icon" aria-hidden="true">CDS</span>
      <h3>还没有设计结果</h3>
      <p>
        填入蛋白序列后运行：先由精确动态规划满足酶切位点、同聚物与内部 SD 等模式约束，
        再用模拟退火修复全局与滑窗 GC，最后由独立校验器复核。
      </p>
      <button class="btn" type="button" :disabled="!sample" @click="emit('sample')">
        载入示例蛋白
      </button>
      <ol class="empty-steps" aria-label="求解流程">
        <li><span>01</span>序列输入</li>
        <li><span>02</span>精确 DP</li>
        <li><span>03</span>退火修复 GC</li>
        <li><span>04</span>独立校验</li>
      </ol>
    </div>

    <!-- 结果 -->
    <div v-else class="result-body">
      <div class="metrics">
        <div class="metric" :class="caiLevel" :style="{ '--i': 0 }">
          <span class="metric-label">CAI <em>密码子适应指数</em></span>
          <div class="metric-value">{{ Number(result.cai).toFixed(3) }}</div>
        </div>
        <div class="metric" :class="gcLevel" :style="{ '--i': 1 }">
          <span class="metric-label">GC <em>全局含量</em></span>
          <div class="metric-value">
            {{ (Number(result.gc) * 100).toFixed(1) }}<span class="metric-unit">%</span>
          </div>
        </div>
        <div class="metric" :class="violationLevel" :style="{ '--i': 2 }">
          <span class="metric-label">违规 <em>约束冲突</em></span>
          <div class="metric-value">
            {{ violations.length }}<span class="metric-unit">项</span>
          </div>
        </div>
      </div>

      <div class="status-line">
        <span class="badge" :class="feasible ? 'is-success' : 'is-danger'">
          {{ feasible ? '全部约束满足' : '存在未满足约束' }}
        </span>
        <span
          class="badge"
          :class="result.translation_ok === false ? 'is-danger' : 'is-success'"
          v-if="result.translation_ok !== undefined"
        >
          {{ result.translation_ok === false ? '翻译不一致' : '翻译一致' }}
        </span>
        <span v-for="chip in paramChips" :key="chip.label" class="chip">
          {{ chip.label }} <b>{{ chip.value }}</b>
        </span>
      </div>

      <GcChart
        :nt="result.nt"
        :window="Number(params.window) || 60"
        :low="numberOr(params.window_min, 0.3)"
        :high="numberOr(params.window_max, 0.7)"
      />

      <div>
        <div class="section-head">
          <h3>编码序列</h3>
          <span>{{ result.nt.length }} nt · 每行 60 bp · {{ lines.length }} 行</span>
        </div>
        <div class="seq-block" tabindex="0" aria-label="编码序列，按 60 个碱基分行">
          <div v-for="line in lines" :key="line.start" class="seq-line">
            <span class="seq-index">{{ line.start }}</span>
            <span class="seq-codons">
              <span
                v-for="(codon, index) in line.codons"
                :key="index"
                class="codon"
                :class="codonClass(codon)"
                :title="`${codon}${weights[codon] !== undefined ? ' · 相对适应度 ' + Number(weights[codon]).toFixed(2) : ''}`"
              >{{ codon }}</span>
            </span>
          </div>
        </div>
        <div class="legend" style="margin-top: 8px">
          <span><i class="is-high"></i>高适应度</span>
          <span><i class="is-mid"></i>中等</span>
          <span><i class="is-low"></i>稀有密码子</span>
          <span>终止密码子不着色</span>
        </div>
      </div>

      <div v-if="violations.length" class="violations">
        <h3>未满足的约束（{{ violations.length }}）</h3>
        <ul>
          <li v-for="(item, index) in violations" :key="index">
            <span class="rule">{{ item.rule }}</span>
            <span class="pos">{{ item.position === null || item.position === undefined ? '—' : `@${item.position}` }}</span>
            <span>{{ item.detail }}</span>
          </li>
        </ul>
      </div>

      <div class="result-actions">
        <button class="btn" type="button" @click="copyFasta">
          <svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <rect x="5.6" y="5.6" width="7.6" height="7.6" rx="1.3" />
            <path d="M10.6 5.6V3.9c0-.8-.6-1.4-1.4-1.4H3.9c-.8 0-1.4.6-1.4 1.4v5.3c0 .8.6 1.4 1.4 1.4h1.7" />
          </svg>
          复制 FASTA
        </button>
        <button class="btn" type="button" @click="downloadFasta">
          <svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M8 2.6v7.1" />
            <path d="M5.1 6.9 8 9.8l2.9-2.9" />
            <path d="M2.9 11.1v1.2c0 .9.7 1.5 1.5 1.5h7.2c.9 0 1.5-.7 1.5-1.5v-1.2" />
          </svg>
          下载 FASTA
        </button>
      </div>
    </div>
  </section>
</template>
