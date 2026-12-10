import { defineStore } from "pinia";
import { ref } from "vue";
import { supabase, recoveryInUrl } from "../lib/supabase";

export const useAuthStore = defineStore("auth", () => {
  const session = ref(null);
  const user = ref(null);
  // 打开重置密码邮件链接时，Supabase 会触发 PASSWORD_RECOVERY
  const recovery = ref(false);

  let initialized = false;
  let readyResolve;
  const ready = new Promise((r) => (readyResolve = r));

  function apply(s) {
    session.value = s || null;
    user.value = (s && s.user) || null;
  }

  // 必须在路由初始化前 await：让 Supabase 先消费 URL hash 里的重置 token 并清理地址
  async function init() {
    if (initialized) return ready;
    initialized = true;
    supabase.auth.onAuthStateChange((evt, s) => {
      apply(s);
      if (evt === "PASSWORD_RECOVERY") recovery.value = true;
    });
    const { data } = await supabase.auth.getSession();
    apply(data.session);
    if (recoveryInUrl && data.session) recovery.value = true;
    readyResolve();
    return ready;
  }

  const signIn = (email, password) =>
    supabase.auth.signInWithPassword({ email, password });
  const signUp = (email, password) =>
    supabase.auth.signUp({ email, password });
  const signOut = () => supabase.auth.signOut();
  const resetPassword = (email, redirectTo) =>
    supabase.auth.resetPasswordForEmail(email, { redirectTo });
  const updatePassword = (password) =>
    supabase.auth.updateUser({ password });

  // 常见错误英文 → 中文
  function translate(m) {
    if (!m) return "操作失败";
    const pairs = [
      ["Invalid login credentials", "邮箱或密码错误"],
      ["Email not confirmed", "邮箱未验证（请在 Supabase 关闭 Confirm email）"],
      ["User already registered", "该邮箱已注册"],
      ["Password should be at least", "密码至少 6 位"],
      ["Unable to validate email address", "邮箱格式不正确"],
      ["Email rate limit exceeded", "发送过于频繁，请稍后再试"],
    ];
    for (const [k, v] of pairs) if (m.includes(k)) return v;
    return m;
  }

  return {
    session,
    user,
    recovery,
    init,
    signIn,
    signUp,
    signOut,
    resetPassword,
    updatePassword,
    translate,
  };
});
