<template>
  <Masthead />

  <main class="wrap auth-wrap">
    <section class="auth-card">
      <h2 class="auth-mark" style="font-size:21px;">设置新密码</h2>
      <p class="hint">请输入新密码，至少 6 位。</p>
      <form @submit.prevent="onSubmit">
        <label>新密码
          <input v-model="password" type="password" required autocomplete="new-password" placeholder="至少 6 位" :disabled="invalid">
        </label>
        <label>确认新密码
          <input v-model="password2" type="password" required autocomplete="new-password" placeholder="再次输入" :disabled="invalid">
        </label>
        <button type="submit" class="btn primary" :disabled="invalid">更新密码</button>
      </form>
      <p class="msg" :class="msgType">{{ msg }}</p>
      <p class="link-row"><router-link to="/login" class="link">返回登录</router-link></p>
    </section>
  </main>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import Masthead from "../components/Masthead.vue";

const auth = useAuthStore();
const router = useRouter();

const password = ref("");
const password2 = ref("");
const msg = ref("");
const msgType = ref("");
const invalid = ref(false);

function setMsg(text, type = "") {
  msg.value = text || "";
  msgType.value = type;
}

onMounted(() => {
  // 重置链接会带上会话；没有会话说明链接失效
  if (!auth.session) {
    invalid.value = true;
    setMsg("链接已失效，请回到登录页重新申请找回密码。", "error");
  }
});

async function onSubmit() {
  if ((password.value || "").length < 6) {
    setMsg("密码至少 6 位", "error");
    return;
  }
  if (password.value !== password2.value) {
    setMsg("两次输入的密码不一致", "error");
    return;
  }
  setMsg("更新中…");
  const { error } = await auth.updatePassword(password.value);
  if (error) {
    setMsg(error.message, "error");
    return;
  }
  setMsg("密码已更新，正在跳转…", "ok");
  setTimeout(() => router.replace("/"), 1200);
}
</script>
