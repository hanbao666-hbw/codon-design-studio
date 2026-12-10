<script setup>
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'

const props = defineProps({
  items: { type: Array, default: () => [] },
  hosts: { type: Array, default: () => [] },
  open: { type: Boolean, default: false },
  error: { type: String, default: '' }
})

const emit = defineEmits(['select', 'close'])

const closeButton = ref(null)
const drawer = ref(null)
let previousOverflow = ''

function focusableElements() {
  if (!drawer.value) return []
  return [...drawer.value.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])')].filter(
    (element) => !element.disabled && element.offsetParent !== null
  )
}

function trapFocus(event) {
  if (event.key !== 'Tab') return
  const nodes = focusableElements()
  if (!nodes.length) return
  const first = nodes[0]
  const last = nodes[nodes.length - 1]
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault()
    first.focus()
  }
}

watch(
  () => props.open,
  async (open) => {
    if (open) {
      previousOverflow = document.body.style.overflow
      document.body.style.overflow = 'hidden'
      document.addEventListener('keydown', trapFocus)
      await nextTick()
      closeButton.value?.focus()
    } else {
      document.body.style.overflow = previousOverflow
      document.removeEventListener('keydown', trapFocus)
    }
  }
)

onBeforeUnmount(() => {
  document.removeEventListener('keydown', trapFocus)
  document.body.style.overflow = previousOverflow
})

function hostName(key) {
  return props.hosts.find((item) => item.key === key)?.label || key || '未知宿主'
}

function numberOrNull(value) {
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : null
}

function fmtCai(value) {
  const parsed = numberOrNull(value)
  return parsed === null ? '—' : parsed.toFixed(3)
}

function fmtGc(value) {
  const parsed = numberOrNull(value)
  return parsed === null ? '—' : `${(parsed * 100).toFixed(1)}%`
}

function fmtTime(value) {
  if (!value) return '时间未知'
  return String(value).replace('T', ' ').slice(0, 16)
}

function labelFor(item) {
  return `记录 ${item.id}，宿主 ${hostName(item.host)}，CAI ${fmtCai(item.cai)}，GC ${fmtGc(item.gc)}，${
    item.feasible ? '满足约束' : '存在违规'
  }，点击载入`
}
</script>

<template>
  <div v-if="open" class="drawer-layer">
    <div class="drawer-scrim" @click="emit('close')"></div>
    <aside
      ref="drawer"
      class="drawer"
      role="dialog"
      aria-modal="true"
      aria-labelledby="history-title"
    >
      <div class="drawer-head">
        <div>
          <h2 id="history-title">最近设计</h2>
          <p>{{ items.length }} 条记录 · 点击可载入并重新校验</p>
        </div>
        <button
          ref="closeButton"
          class="btn btn-icon"
          type="button"
          aria-label="关闭历史记录"
          @click="emit('close')"
        >
          ×
        </button>
      </div>

      <div class="drawer-body">
        <p v-if="error" class="alert" role="alert">{{ error }}</p>
        <p v-else-if="!items.length" class="drawer-empty">
          暂无历史记录。完成一次设计后，结果会保存在本机 SQLite 中。
        </p>
        <ul v-else class="history-list">
          <li v-for="item in items" :key="item.id" class="history-item">
            <button class="history-row" type="button" :aria-label="labelFor(item)" @click="emit('select', item.id)">
              <span class="history-id">#{{ item.id }}</span>
              <span class="history-host">{{ hostName(item.host) }}</span>
              <span class="history-stat">CAI <b>{{ fmtCai(item.cai) }}</b></span>
              <span class="history-stat">GC <b>{{ fmtGc(item.gc) }}</b></span>
              <span class="history-flag" :class="item.feasible ? 'is-success' : 'is-danger'">
                {{ item.feasible ? '满足' : '违规' }}
              </span>
              <span class="history-time">
                {{ item.nt_length ?? '—' }} nt · {{ fmtTime(item.created_at) }}
              </span>
            </button>
          </li>
        </ul>
      </div>

      <p class="drawer-note">记录仅保存在本机，最多显示最近 20 条。</p>
    </aside>
  </div>
</template>
