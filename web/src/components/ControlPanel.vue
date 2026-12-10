<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  form: { type: Object, required: true },
  hosts: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' },
  sample: { type: String, default: '' },
  hostsError: { type: String, default: '' }
})

const emit = defineEmits(['run'])

const PRESETS = [
  {
    key: 'loose',
    name: '宽松',
    note: 'GC 35–65%，滑窗 25–75%，同聚物 ≤ 6',
    values: { gc_min: 0.35, gc_max: 0.65, window_min: 0.25, window_max: 0.75, max_run: 6 }
  },
  {
    key: 'standard',
    name: '标准',
    note: 'GC 40–60%，滑窗 30–70%，同聚物 ≤ 5',
    values: { gc_min: 0.4, gc_max: 0.6, window_min: 0.3, window_max: 0.7, max_run: 5 }
  },
  {
    key: 'strict',
    name: '严格',
    note: 'GC 45–55%，滑窗 35–65%，同聚物 ≤ 4',
    values: { gc_min: 0.45, gc_max: 0.55, window_min: 0.35, window_max: 0.65, max_run: 4 }
  }
]

const RESTRICTION_ENZYMES = 30
const GAP = 0.01

const gcRevision = ref(0)
const windowRevision = ref(0)

const proteinLength = computed(() => props.form.protein.replace(/\s/g, '').length)
const invalidChars = computed(() => {
  const cleaned = props.form.protein.replace(/\s/g, '').toUpperCase().replace(/\*$/, '')
  return [...new Set(cleaned.replace(/[ACDEFGHIKLMNPQRSTVWY]/g, ''))].join('')
})

const activePreset = computed(() => {
  const match = PRESETS.find((preset) =>
    Object.entries(preset.values).every(([key, value]) => Math.abs(Number(props.form[key]) - value) < 1e-6)
  )
  return match ? match.key : ''
})

const gcFillStyle = computed(() => ({
  left: `${pctOf(props.form.gc_min)}%`,
  right: `${100 - pctOf(props.form.gc_max)}%`
}))

function pctOf(value) {
  return Math.round(Number(value) * 100)
}

function clamp(value, low, high) {
  return Math.min(high, Math.max(low, value))
}

function round2(value) {
  return Math.round(value * 100) / 100
}

function normalizeGc(source, rawValue) {
  const parsed = Number(rawValue)
  if (!Number.isFinite(parsed)) {
    gcRevision.value += 1
    return
  }
  let min = clamp(Number(props.form.gc_min), 0, 1)
  let max = clamp(Number(props.form.gc_max), 0, 1)
  if (source === 'min') min = clamp(parsed / 100, 0, 1)
  if (source === 'max') max = clamp(parsed / 100, 0, 1)

  if (max - min < GAP) {
    if (source === 'min') min = Math.max(0, max - GAP)
    else max = Math.min(1, min + GAP)
  }
  min = clamp(min, 0, 1 - GAP)
  max = clamp(max, GAP, 1)

  props.form.gc_min = round2(min)
  props.form.gc_max = round2(max)
}

function normalizeWindow(source, rawValue) {
  const parsed = Number(rawValue)
  if (!Number.isFinite(parsed)) {
    windowRevision.value += 1
    return
  }
  let low = clamp(Number(props.form.window_min), 0, 1)
  let high = clamp(Number(props.form.window_max), 0, 1)
  if (source === 'min') low = clamp(parsed / 100, 0, 1)
  if (source === 'max') high = clamp(parsed / 100, 0, 1)
  if (low > high) {
    if (source === 'min') high = low
    else low = high
  }
  props.form.window_min = round2(low)
  props.form.window_max = round2(high)
}

function normalizeInt(field, rawValue, low, high) {
  const parsed = Number(rawValue)
  if (!Number.isFinite(parsed)) return
  props.form[field] = Math.round(clamp(parsed, low, high))
}

function applyPreset(preset) {
  Object.assign(props.form, preset.values)
  gcRevision.value += 1
  windowRevision.value += 1
}

function loadSample() {
  if (props.sample) props.form.protein = props.sample
}
</script>

<template>
  <form class="panel control-form" @submit.prevent="emit('run')">
    <div class="panel-header">
      <div>
        <h2>输入与约束</h2>
        <p>所有约束在提交时一并送入求解器</p>
      </div>
      <button class="btn btn-ghost" type="button" @click="loadSample">载入示例</button>
    </div>

    <div class="form-section">
      <div class="section-title">
        <h3>序列输入</h3>
        <span>{{ proteinLength }} aa</span>
      </div>
      <div class="field">
        <label class="field-label" for="protein-input">
          <span>蛋白序列 <em>Amino acid sequence</em></span>
        </label>
        <textarea
          id="protein-input"
          v-model="form.protein"
          class="textarea"
          rows="5"
          spellcheck="false"
          autocomplete="off"
          placeholder="粘贴单字母氨基酸序列，例如 MKTAYIAKQRQ..."
          aria-describedby="protein-hint"
        ></textarea>
        <span id="protein-hint" class="hint">
          <template v-if="invalidChars">
            <span class="hint-danger">非法残基：{{ invalidChars }}</span>
          </template>
          <template v-else>
            仅接受 20 种标准氨基酸；末尾的 <code>*</code> 会被忽略
          </template>
        </span>
      </div>
    </div>

    <div class="form-section">
      <div class="section-title">
        <h3>宿主</h3>
        <span>{{ hosts.length || '—' }} 个密码子使用表</span>
      </div>
      <div class="field">
        <label class="field-label" for="host-select">
          <span>表达宿主 <em>Host organism</em></span>
        </label>
        <select id="host-select" v-model="form.host" class="select" :disabled="!hosts.length">
          <option v-if="!hosts.length" value="">宿主列表加载中…</option>
          <option v-for="host in hosts" :key="host.key" :value="host.key">
            {{ host.label }}
          </option>
        </select>
        <span v-if="hostsError" class="hint hint-danger">{{ hostsError }}</span>
      </div>
    </div>

    <div class="form-section">
      <div class="section-title">
        <h3>约束</h3>
        <span>可按预设快速切换</span>
      </div>

      <div class="presets" role="group" aria-label="约束预设">
        <button
          v-for="preset in PRESETS"
          :key="preset.key"
          class="preset"
          :class="{ 'is-active': activePreset === preset.key }"
          type="button"
          :title="preset.note"
          :aria-pressed="activePreset === preset.key"
          @click="applyPreset(preset)"
        >
          {{ preset.name }}
        </button>
      </div>
      <p class="preset-note">
        {{
          PRESETS.find((item) => item.key === activePreset)?.note ||
          '自定义参数：GC 与滑窗区间会按当前输入提交'
        }}
      </p>

      <div class="field">
        <span class="field-label">
          <span>全局 GC 区间 <em>Global GC</em></span>
          <span class="unit">{{ pctOf(form.gc_min) }}% – {{ pctOf(form.gc_max) }}%</span>
        </span>
        <div class="range-dual">
          <div class="range-track"></div>
          <div class="range-fill" :style="gcFillStyle"></div>
          <input
            type="range"
            min="0"
            max="100"
            step="1"
            :value="pctOf(form.gc_min)"
            aria-label="全局 GC 下限（百分比）"
            @input="normalizeGc('min', $event.target.value)"
          />
          <input
            type="range"
            min="0"
            max="100"
            step="1"
            :value="pctOf(form.gc_max)"
            aria-label="全局 GC 上限（百分比）"
            @input="normalizeGc('max', $event.target.value)"
          />
        </div>
        <div class="row">
          <div class="grow">
            <label class="sr-only" for="gc-min">全局 GC 下限（%）</label>
            <input
              :key="`gc-min-${gcRevision}`"
              id="gc-min"
              class="input input-number"
              type="number"
              min="0"
              max="99"
              step="1"
              :value="pctOf(form.gc_min)"
              @change="normalizeGc('min', $event.target.value)"
            />
          </div>
          <span class="unit">%</span>
          <span class="unit">至</span>
          <div class="grow">
            <label class="sr-only" for="gc-max">全局 GC 上限（%）</label>
            <input
              :key="`gc-max-${gcRevision}`"
              id="gc-max"
              class="input input-number"
              type="number"
              min="1"
              max="100"
              step="1"
              :value="pctOf(form.gc_max)"
              @change="normalizeGc('max', $event.target.value)"
            />
          </div>
          <span class="unit">%</span>
        </div>
      </div>

      <div class="field">
        <span class="field-label">
          <span>滑窗 GC <em>Window GC</em></span>
          <span class="unit">窗口 {{ form.window }} nt</span>
        </span>
        <div class="row">
          <div class="grow">
            <label class="sr-only" for="win-min">滑窗 GC 下限（%）</label>
            <input
              :key="`win-min-${windowRevision}`"
              id="win-min"
              class="input input-number"
              type="number"
              min="0"
              max="100"
              step="1"
              :value="pctOf(form.window_min)"
              @change="normalizeWindow('min', $event.target.value)"
            />
          </div>
          <span class="unit">% 至</span>
          <div class="grow">
            <label class="sr-only" for="win-max">滑窗 GC 上限（%）</label>
            <input
              :key="`win-max-${windowRevision}`"
              id="win-max"
              class="input input-number"
              type="number"
              min="0"
              max="100"
              step="1"
              :value="pctOf(form.window_max)"
              @change="normalizeWindow('max', $event.target.value)"
            />
          </div>
          <span class="unit">%</span>
          <div class="grow">
            <label class="sr-only" for="win-size">滑窗长度（nt）</label>
            <input
              id="win-size"
              class="input input-number"
              type="number"
              min="6"
              max="300"
              step="3"
              :value="form.window"
              @change="normalizeInt('window', $event.target.value, 6, 300)"
            />
          </div>
          <span class="unit">nt</span>
        </div>
      </div>

      <div class="row">
        <div class="field grow">
          <label class="field-label" for="max-run">
            <span>同聚物上限 <em>Max run</em></span>
          </label>
          <input
            id="max-run"
            class="input input-number"
            type="number"
            min="2"
            max="10"
            step="1"
            :value="form.max_run"
            @change="normalizeInt('max_run', $event.target.value, 2, 10)"
          />
        </div>
        <div class="field grow">
          <label class="field-label" for="seed-input">
            <span>随机种子 <em>Seed</em></span>
          </label>
          <input
            id="seed-input"
            class="input input-number"
            type="number"
            min="0"
            max="999999"
            step="1"
            :value="form.seed"
            @change="normalizeInt('seed', $event.target.value, 0, 999999)"
          />
        </div>
      </div>

      <label class="switch" for="restriction-switch">
        <input id="restriction-switch" v-model="form.no_restriction" type="checkbox" />
        <span class="switch-track" aria-hidden="true"></span>
        <span class="switch-text">
          <strong>关闭酶切位点规避</strong>
          <span>
            默认规避 {{ RESTRICTION_ENZYMES }} 种常用 II 型限制酶（如 EcoRI、BamHI）。
            该选项只提供开关，后端没有可选的酶列表。
          </span>
        </span>
      </label>
    </div>

    <div class="submit-bar">
      <button class="btn btn-primary" type="submit" :disabled="loading" :aria-busy="loading">
        <span v-if="loading" class="spinner" aria-hidden="true"></span>
        {{ loading ? '正在求解…' : '开始设计' }}
      </button>
      <p class="submit-hint"><kbd>Ctrl</kbd> + <kbd>Enter</kbd> 运行，<kbd>Esc</kbd> 关闭历史面板</p>
      <p v-if="error" class="alert" role="alert">{{ error }}</p>
    </div>
  </form>
</template>
