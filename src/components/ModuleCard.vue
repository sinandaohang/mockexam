<template>
  <router-link :to="to" class="module-item">
    <div class="mi-icon"><slot name="icon" /></div>
    <div class="mi-body">
      <div class="mi-name">{{ title }}</div>
      <div class="mi-desc">{{ desc }}</div>
    </div>
    <div class="mi-go" aria-hidden="true">
      <span>进入</span>
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6l6 6-6 6" /></svg>
    </div>
  </router-link>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
  desc: { type: String, default: "" },
  to: { type: [String, Object], required: true },
});
</script>
