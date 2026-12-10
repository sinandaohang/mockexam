import { createClient } from "@supabase/supabase-js";

// 公开的 Project URL 与 publishable(anon) 密钥，放前端是安全的。
// 切勿把 service_role 密钥写进前端。
export const SUPABASE_URL = "https://gukrmdkvkfwhrxtvnxmj.supabase.co";
export const SUPABASE_ANON_KEY =
  "sb_publishable_RaRTM6JVZsrf0M03bPBz4A_PI9-poZY";

// 在客户端异步消费 URL 中的 token 之前，同步记录本次是否为“重置密码”回跳。
// 否则可能在注册监听前就错过了 PASSWORD_RECOVERY 事件。
export const recoveryInUrl =
  typeof location !== "undefined" &&
  /(?:^#|&)type=recovery(?:&|$)/.test(location.hash);

export const supabase = createClient(SUPABASE_URL, SUPABASE_ANON_KEY, {
  flowType: "implicit",
  auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true },
});
