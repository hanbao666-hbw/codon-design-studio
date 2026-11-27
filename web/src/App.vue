<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import ControlPanel from './components/ControlPanel.vue'
import HistoryList from './components/HistoryList.vue'
import ResultPanel from './components/ResultPanel.vue'
import { getHistory, getHistoryItem, getHosts, postDesign, postValidate } from './api'

const form = reactive({
  protein: '',
  host: 'ecoli_k12',
  gc_min: 0.4,
  gc_max: 0.6,
  window: 60,
  window_min: 0.3,
  window_max: 0.7,
  max_run: 5,
  no_restriction: false,
  seed: 0
})

const hosts = ref([])
const result = ref(null)
const history = ref([])
const loading = ref(false)
const error = ref('')

const hostLabel = computed(
  () => hosts.value.find((item) => item.key === result.value?.host)?.label || result.value?.host || ''
)
const hostWeights = computed(
  () => hosts.value.find((item) => item.key === result.value?.host)?.weights || {}
)

async function loadHosts() {
  try {
    hosts.value = await getHosts()
  } catch (err) {
    error.value = err.message
  }
}

async function loadHistory() {
  try {
    history.value = await getHistory(20)
  } catch {
    history.value = []
  }
}

async function runDesign() {
  if (!form.protein.trim()) {
    error.value = '请先输入蛋白序列'
    return
  }
  loading.value = true
  error.value = ''
  try {
    result.value = await postDesign({ ...form })
    await loadHistory()
  } catch (err) {
    error.value = err.kind === 'infeasible' ? `约束不可行：${err.message}` : err.message
    result.value = null
  } finally {
    loading.value = false
  }
}

async function openHistory(id) {
  try {
    const record = await getHistoryItem(id)
    const report = await postValidate({
      ...record.params,
      nt: record.nt,
      protein: record.protein,
      host: record.host
    })
    result.value = { ...record, ...report }
    error.value = ''
  } catch (err) {
    error.value = err.message
  }
}

onMounted(() => {
  loadHosts()
  loadHistory()
})
</script>

<template>
  <header class="topbar">
    <div class="brand">
      <span class="mark"></span>
      <div>
        <h1>Codon Design Studio</h1>
        <p>约束感知的密码子优化 / Constraint-aware codon optimization</p>
      </div>
    </div>
    <div class="badge">多约束 · 可复现 · 可解释</div>
  </header>

  <main class="layout">
    <ControlPanel
      :form="form"
      :hosts="hosts"
      :loading="loading"
      :error="error"
      @run="runDesign"
    />
    <ResultPanel
      :result="result"
      :weights="hostWeights"
      :host-label="hostLabel"
      @clear="result = null"
    />
  </main>

  <HistoryList :items="history" @select="openHistory" />

  <footer class="footer">
    精确 DP（酶切位点 / 同聚物 / 内部 SD）+ 模拟退火（GC 约束） · 独立校验器复核
  </footer>
</template>
