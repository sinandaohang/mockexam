<template>
  <router-link :to="to" class="module-card">
    <div class="module-icon"><slot name="icon" /></div>
    <div class="module-body">
      <div class="module-name">{{ title }}</div>
      <div class="module-desc">{{ desc }}</div>
    </div>
    <div class="module-arrow">›</div>
  </router-link>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
  desc: { type: String, default: "" },
  to: { type: [String, Object], required: true },
});
</script>
