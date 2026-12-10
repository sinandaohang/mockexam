<template>
  <div class="material-card">
    <div class="material-title">{{ material.title || "材料" }}</div>
    <div class="material-content" v-html="material.content"></div>
  </div>
</template>

<script setup>
defineProps({
  material: { type: Object, required: true },
});
</script>
