<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import pkg from '../package.json'
import ControlPanel from './components/ControlPanel.vue'
import HistoryList from './components/HistoryList.vue'
import ResultPanel from './components/ResultPanel.vue'
import { getHistory, getHistoryItem, getHosts, postDesign, postValidate } from './api'

const SAMPLE = 'MKTAYIAKQRQISFVKSHFSRQDILDLWIYHTQGYFP'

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

const version = pkg.version
const hosts = ref([])
const hostsError = ref('')
const result = ref(null)
const history = ref([])
const historyError = ref('')
const historyOpen = ref(false)
const loading = ref(false)
const error = ref('')
const toast = ref('')
const serviceStatus = ref('checking')

let toastTimer = null

const hostLabel = computed(
  () => hosts.value.find((item) => item.key === result.value?.host)?.label || result.value?.host || ''
)
const hostWeights = computed(
  () => hosts.value.find((item) => item.key === result.value?.host)?.weights || {}
)
const serviceText = computed(
  () => ({ checking: '服务检测中', online: '服务在线', offline: '服务离线' })[serviceStatus.value]
)

async function checkService() {
  try {
    const response = await fetch('/api/health', { cache: 'no-store' })
    if (!response.ok) throw new Error(`HTTP ${response.status}`)
    const data = await response.json()
    serviceStatus.value = data.status === 'ok' ? 'online' : 'offline'
  } catch {
    serviceStatus.value = 'offline'
  }
}

function showToast(message) {
  toast.value = message
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => {
    toast.value = ''
  }, 2400)
}

async function loadHosts() {
  try {
    hosts.value = await getHosts()
    hostsError.value = ''
  } catch (err) {
    hostsError.value = `宿主列表加载失败：${err.message}`
  }
}

async function loadHistory() {
  try {
    history.value = await getHistory(20)
    historyError.value = ''
  } catch {
    history.value = []
    historyError.value = '历史记录读取失败，请检查后端服务后重试'
  }
}

async function runDesign() {
  if (!form.protein.trim()) {
    error.value = '请先输入蛋白序列'
    result.value = null
    return
  }
  if (hostsError.value) {
    error.value = hostsError.value
    result.value = null
    return
  }
  loading.value = true
  error.value = ''
  result.value = null
  try {
    result.value = await postDesign({ ...form })
    await loadHistory()
    showToast(`设计完成：CAI ${Number(result.value.cai).toFixed(3)}`)
  } catch (err) {
    serviceStatus.value = err.status ? 'online' : 'offline'
    error.value = err.kind === 'infeasible' ? `约束不可行：${err.message}` : err.message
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
    historyOpen.value = false
    showToast(`已载入历史记录 #${id}`)
  } catch (err) {
    showToast(`载入失败：${err.message}`)
  }
}

function useSample() {
  form.protein = SAMPLE
  error.value = ''
}

function clearResult() {
  result.value = null
  error.value = ''
}

function onKeydown(event) {
  if (event.key === 'Escape' && historyOpen.value) {
    historyOpen.value = false
    return
  }
  const isEnter = event.key === 'Enter'
  if (isEnter && (event.ctrlKey || event.metaKey)) {
    if (event.isComposing || event.keyCode === 229) return
    event.preventDefault()
    if (!loading.value) runDesign()
  }
}

onMounted(() => {
  loadHosts()
  loadHistory()
  checkService()
  window.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  clearTimeout(toastTimer)
})
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true">CDS</span>
        <div class="brand-text">
          <h1>Codon Design Studio</h1>
          <p>约束感知的密码子优化 · 精确 DP + 模拟退火 · 独立校验器复核</p>
        </div>
      </div>
      <div class="topbar-actions">
        <span
          class="status-pill"
          :class="`is-${serviceStatus}`"
          role="status"
          :title="serviceStatus === 'online' ? '后端 /api/health 返回正常' : '未能从 /api/health 获取正常响应'"
        >
          <span class="dot" aria-hidden="true"></span>{{ serviceText }}
        </span>
        <span class="version" title="项目版本">v{{ version }}</span>
        <button
          class="btn btn-subtle"
          type="button"
          :aria-expanded="historyOpen"
          aria-haspopup="dialog"
          @click="historyOpen = true"
        >
          <svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M2.6 8a5.4 5.4 0 1 1 1.7 3.9" />
            <path d="M2.2 12.2V8.9h3.3" />
            <path d="M8 5.4V8l1.8 1.2" />
          </svg>
          历史记录
          <span class="count-pill">{{ history.length }}</span>
        </button>
      </div>
    </header>

    <main class="workspace">
      <aside class="sidebar" aria-label="参数与约束">
        <ControlPanel
          :form="form"
          :hosts="hosts"
          :loading="loading"
          :error="error"
          :sample="SAMPLE"
          :hosts-error="hostsError"
          @run="runDesign"
        />
      </aside>

      <section class="stage" aria-label="设计结果">
        <ResultPanel
          :result="result"
          :weights="hostWeights"
          :host-label="hostLabel"
          :loading="loading"
          :error="error"
          :sample="SAMPLE"
          @clear="clearResult"
          @retry="runDesign"
          @sample="useSample"
          @toast="showToast"
        />
      </section>
    </main>

    <footer class="footer">
      模式约束走精确 DP（酶切位点 / 同聚物 / 内部 SD），聚合约束走模拟退火（全局 GC / 滑窗 GC）
    </footer>

    <HistoryList
      :items="history"
      :hosts="hosts"
      :open="historyOpen"
      :error="historyError"
      @select="openHistory"
      @close="historyOpen = false"
    />

    <div v-if="toast" class="toast" role="status" aria-live="polite">{{ toast }}</div>
  </div>
</template>
