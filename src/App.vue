<template>
  <router-view />
</template>

<script setup>
import { watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useAuthStore } from "./stores/auth";

const auth = useAuthStore();
const router = useRouter();
const route = useRoute();

// 做题页需要浅灰背景（.exam-body），其余页面用默认背景
watch(
  () => route.name,
  (name) => document.body.classList.toggle("exam-body", name === "exam"),
  { immediate: true }
);

// 打开重置密码邮件链接时自动跳到设置新密码页
watch(
  () => auth.recovery,
  (v) => {
    if (v) {
      auth.recovery = false;
      router.push("/update-password");
    }
  },
  { immediate: true }
);
</script>
