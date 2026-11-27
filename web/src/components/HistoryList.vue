<script setup>
defineProps({
  items: { type: Array, default: () => [] }
})

const emit = defineEmits(['select'])
</script>

<template>
  <section class="panel history">
    <div class="panel-head">
      <h2>最近设计</h2>
      <span class="count">{{ items.length }} 条</span>
    </div>
    <p v-if="!items.length" class="empty-line">暂无历史记录</p>
    <ul v-else class="rows">
      <li v-for="item in items" :key="item.id" @click="emit('select', item.id)">
        <span class="id">#{{ item.id }}</span>
        <span class="host">{{ item.host }}</span>
        <span class="stat">CAI {{ item.cai.toFixed(3) }}</span>
        <span class="stat">GC {{ (item.gc * 100).toFixed(1) }}%</span>
        <span class="stat">{{ item.nt_length }} nt</span>
        <span class="flag" :class="item.feasible ? 'ok' : 'bad'">
          {{ item.feasible ? '满足' : '违规' }}
        </span>
        <span class="time">{{ item.created_at }}</span>
      </li>
    </ul>
  </section>
</template>
