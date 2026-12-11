<template>
  <Masthead />

  <main class="wrap auth-wrap">
    <section class="auth-card">
      <h1 class="auth-mark">司南导航</h1>
      <p class="auth-sub">登录后进入行测模拟题库</p>
      <div class="tabs">
        <button
          class="tab"
          :class="{ active: pane === 'login' }"
          type="button"
          @click="showPane('login')"
        >登录</button>
        <button
          class="tab"
          :class="{ active: pane === 'signup' }"
          type="button"
          @click="showPane('signup')"
        >注册</button>
      </div>

      <!-- 登录 -->
      <form
        class="pane"
        :class="{ active: pane === 'login' }"
        @submit.prevent="onLogin"
      >
        <label>邮箱
          <input v-model="login.email" type="email" required autocomplete="email" placeholder="you@example.com">
        </label>
        <label>密码
          <input v-model="login.password" type="password" required autocomplete="current-password" placeholder="至少 6 位">
        </label>
        <button type="submit" class="btn primary">登录</button>
        <button type="button" class="link" @click="showPane('forgot')">忘记密码？</button>
      </form>

      <!-- 注册 -->
      <form
        class="pane"
        :class="{ active: pane === 'signup' }"
        @submit.prevent="onSignup"
      >
        <label>邮箱
          <input v-model="signup.email" type="email" required autocomplete="email" placeholder="you@example.com">
        </label>
        <label>密码
          <input v-model="signup.password" type="password" required autocomplete="new-password" placeholder="至少 6 位">
        </label>
        <button type="submit" class="btn primary">注册并登录</button>
      </form>

      <!-- 找回密码 -->
      <form
        class="pane"
        :class="{ active: pane === 'forgot' }"
        @submit.prevent="onForgot"
      >
        <p class="hint">输入注册邮箱，我们会发送重置密码链接。</p>
        <label>邮箱
          <input v-model="forgot.email" type="email" required autocomplete="email" placeholder="you@example.com">
        </label>
        <button type="submit" class="btn primary">发送重置邮件</button>
        <button type="button" class="link" @click="showPane('login')">返回登录</button>
      </form>

      <p class="msg" :class="msgType">{{ msg }}</p>
    </section>
  </main>
</template>

<script setup>
import { reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import Masthead from "../components/Masthead.vue";

const auth = useAuthStore();
const route = useRoute();
const router = useRouter();

const pane = ref("login");
const msg = ref("");
const msgType = ref("");
const login = reactive({ email: "", password: "" });
const signup = reactive({ email: "", password: "" });
const forgot = reactive({ email: "" });

function setMsg(text, type = "") {
  msg.value = text || "";
  msgType.value = type;
}
function showPane(name) {
  pane.value = name;
  setMsg("");
}

async function onLogin() {
  setMsg("登录中…");
  const { error } = await auth.signIn(login.email.trim(), login.password);
  if (error) {
    setMsg(auth.translate(error.message), "error");
    return;
  }
  setMsg("");
  router.replace(route.query.redirect || "/");
}

async function onSignup() {
  if ((signup.password || "").length < 6) {
    setMsg("密码至少 6 位", "error");
    return;
  }
  setMsg("注册中…");
  const { data, error } = await auth.signUp(signup.email.trim(), signup.password);
  if (error) {
    setMsg(auth.translate(error.message), "error");
    return;
  }
  if (data.session) {
    setMsg("注册成功，已登录", "ok");
    router.replace("/");
  } else {
    setMsg("注册成功，请查收邮件完成验证后再登录。", "ok");
  }
}

async function onForgot() {
  setMsg("发送中…");
  // 重置邮件回跳到应用根地址，Supabase 会把 token 追加到 hash 上
  const redirectTo = location.origin + import.meta.env.BASE_URL;
  const { error } = await auth.resetPassword(forgot.email.trim(), redirectTo);
  if (error) setMsg(auth.translate(error.message), "error");
  else setMsg("重置邮件已发送，请到邮箱查收（含垃圾箱）。", "ok");
}
</script>
