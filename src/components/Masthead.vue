<template>
  <header class="masthead">
    <div class="masthead-inner">
      <div class="mast-left">
        <router-link v-if="back" :to="back" class="mast-back" aria-label="返回">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 18l-6-6 6-6" /></svg>
        </router-link>
        <router-link to="/" class="mast-brand" aria-label="司南导航 首页">
          <span class="mast-seal" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none">
              <circle cx="12" cy="12" r="9.2" stroke="currentColor" stroke-width="1.2" opacity="0.5" />
              <path class="needle-n" d="M12 3.3 L14.3 12 L9.7 12 Z" />
              <path class="needle-s" d="M12 20.7 L14.3 12 L9.7 12 Z" />
            </svg>
          </span>
          <span class="mast-word">司南导航</span>
        </router-link>
      </div>
      <div class="mast-right"><slot /></div>
    </div>
  </header>
</template>

<script setup>
defineProps({
  back: { type: [String, Object], default: "" },
});
</script>
