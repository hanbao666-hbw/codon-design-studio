<script setup>
import { computed } from 'vue'
import GcChart from './GcChart.vue'

const props = defineProps({
  result: { type: Object, default: null },
  weights: { type: Object, default: () => ({}) },
  hostLabel: { type: String, default: '' }
})

const emit = defineEmits(['clear'])

const codons = computed(() => {
  const nt = props.result?.nt || ''
  const groups = []
  for (let i = 0; i < nt.length; i += 3) groups.push(nt.slice(i, i + 3))
  return groups
})

const params = computed(() => props.result?.params || {})

const fasta = computed(() => {
  if (!props.result) return ''
  const lines = (props.result.nt.match(/.{1,70}/g) || []).join('\n')
  return `>synthetic_cds ${props.hostLabel}\n${lines}\n`
})

function codonClass(codon) {
  const weight = props.weights?.[codon]
  if (weight === undefined) return 'w-mid'
  if (weight >= 0.9) return 'w-high'
  if (weight >= 0.55) return 'w-mid'
  return 'w-low'
}

async function copyFasta() {
  await navigator.clipboard.writeText(fasta.value)
}

function downloadFasta() {
  const blob = new Blob([fasta.value], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = 'codon_design.fasta'
  link.click()
  URL.revokeObjectURL(url)
}
</script>

<template>
  <section class="panel result-panel">
    <div class="panel-head">
      <h2>设计结果</h2>
      <button v-if="result" class="ghost" type="button" @click="emit('clear')">清空</button>
    </div>

    <div v-if="!result" class="empty">
      <p class="empty-title">还没有结果</p>
      <p>在左侧输入蛋白序列并点击「开始设计」。工具会先做精确 DP 满足酶切位点、同聚物等模式约束，再用模拟退火修复 GC 约束。</p>
    </div>

    <template v-else>
      <div class="cards">
        <div class="card">
          <span>CAI</span>
          <strong>{{ Number(result.cai).toFixed(3) }}</strong>
        </div>
        <div class="card">
          <span>GC</span>
          <strong>{{ (Number(result.gc) * 100).toFixed(1) }}%</strong>
        </div>
        <div class="card">
          <span>长度</span>
          <strong>{{ result.nt.length }} nt</strong>
        </div>
        <div class="card">
          <span>状态</span>
          <strong :class="result.feasible ? 'ok' : 'bad'">
            {{ result.feasible ? '全部满足' : '存在违规' }}
          </strong>
        </div>
      </div>

      <p class="meta">宿主：{{ hostLabel }} · 随机种子：{{ params.seed ?? 0 }}</p>

      <GcChart
        :nt="result.nt"
        :window="params.window || 60"
        :low="params.window_min ?? 0.3"
        :high="params.window_max ?? 0.7"
      />

      <div class="legend">
        <span><i class="dot w-high"></i>高适应度</span>
        <span><i class="dot w-mid"></i>中等</span>
        <span><i class="dot w-low"></i>稀有</span>
      </div>

      <div class="sequence">
        <span v-for="(codon, index) in codons" :key="index" :class="['codon', codonClass(codon)]">
          {{ codon }}
        </span>
      </div>

      <div v-if="result.violations && result.violations.length" class="violations">
        <h3>未满足的约束</h3>
        <ul>
          <li v-for="(item, index) in result.violations" :key="index">
            <b>{{ item.rule }}</b> — {{ item.detail }}
          </li>
        </ul>
      </div>

      <div class="actions">
        <button class="secondary" type="button" @click="copyFasta">复制 FASTA</button>
        <button class="secondary" type="button" @click="downloadFasta">下载 FASTA</button>
      </div>
    </template>
  </section>
</template>
