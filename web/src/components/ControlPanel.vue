<script setup>
import { computed } from 'vue'

const props = defineProps({
  form: { type: Object, required: true },
  hosts: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' }
})

const emit = defineEmits(['run'])

const SAMPLE = 'MKTAYIAKQRQISFVKSHFSRQDILDLWIYHTQGYFP'

const proteinLength = computed(() => props.form.protein.replace(/\s/g, '').length)
const invalidChars = computed(() => {
  const cleaned = props.form.protein.replace(/\s/g, '').toUpperCase().replace(/\*$/, '')
  return [...new Set(cleaned.replace(/[ACDEFGHIKLMNPQRSTVWY]/g, ''))].join('')
})

function loadSample() {
  props.form.protein = SAMPLE
}
</script>

<template>
  <section class="panel">
    <div class="panel-head">
      <h2>输入与约束</h2>
      <button class="ghost" type="button" @click="loadSample">载入示例</button>
    </div>

    <label class="field">
      <span class="label">蛋白序列 <em>Amino acid sequence</em></span>
      <textarea
        v-model="form.protein"
        class="textarea"
        rows="5"
        spellcheck="false"
        placeholder="粘贴单字母氨基酸序列，例如 MKTAYIAKQRQ..."
      ></textarea>
      <span class="hint">
        长度 {{ proteinLength }} aa
        <template v-if="invalidChars">
          · <b class="danger">非法残基：{{ invalidChars }}</b>
        </template>
      </span>
    </label>

    <label class="field">
      <span class="label">宿主 <em>Host organism</em></span>
      <select v-model="form.host" class="input">
        <option v-for="host in hosts" :key="host.key" :value="host.key">
          {{ host.label }}
        </option>
      </select>
    </label>

    <div class="field">
      <span class="label">全局 GC 区间 <em>Global GC</em></span>
      <div class="pair">
        <input v-model.number="form.gc_min" class="input" type="number" step="0.01" min="0" max="1" />
        <span class="tilde">–</span>
        <input v-model.number="form.gc_max" class="input" type="number" step="0.01" min="0" max="1" />
      </div>
    </div>

    <div class="field">
      <span class="label">滑窗 GC <em>Window GC</em></span>
      <div class="pair">
        <input v-model.number="form.window_min" class="input" type="number" step="0.01" min="0" max="1" />
        <span class="tilde">–</span>
        <input v-model.number="form.window_max" class="input" type="number" step="0.01" min="0" max="1" />
        <input v-model.number="form.window" class="input narrow" type="number" min="6" step="3" />
        <span class="unit">nt</span>
      </div>
    </div>

    <div class="pair">
      <label class="field grow">
        <span class="label">同聚物上限 <em>Max run</em></span>
        <input v-model.number="form.max_run" class="input" type="number" min="2" max="10" />
      </label>
      <label class="field grow">
        <span class="label">随机种子 <em>Seed</em></span>
        <input v-model.number="form.seed" class="input" type="number" min="0" />
      </label>
    </div>

    <label class="check">
      <input v-model="form.no_restriction" type="checkbox" />
      <span>关闭酶切位点规避（默认开启，覆盖 30 种常用 II 型酶）</span>
    </label>

    <button class="primary" type="button" :disabled="loading" @click="emit('run')">
      {{ loading ? '求解中…' : '开始设计' }}
    </button>

    <p v-if="error" class="alert">{{ error }}</p>
  </section>
</template>
