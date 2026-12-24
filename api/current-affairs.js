import { makePool } from "../server/postgres.mjs";
import { readAffairs, updateAffairs } from "../server/affairs/db.mjs";
import { SUPABASE_URL, SUPABASE_ANON_KEY } from "../src/lib/supabaseConfig.js";

const origin = "https://sinandaohang.github.io";

async function isAdmin(req, adminId, request) {
  const token = req.headers.authorization;
  if (!adminId || !/^Bearer [^\s]+$/.test(token || "")) return false;
  const response = await request(SUPABASE_URL + "/auth/v1/user", {
    headers: { apikey: SUPABASE_ANON_KEY, Authorization: token },
    redirect: "error", signal: AbortSignal.timeout(8000),
  });
  if (response.status === 401 || response.status === 403) return false;
  if (!response.ok) throw new Error("Authentication unavailable");
  return (await response.json()).id === adminId;
}

export function createHandler({ read, update, adminId, request = fetch }) {
  let busy = false;
  return async (req, res) => {
    res.setHeader("Cache-Control", "no-store");
    res.setHeader("Vary", "Origin");
    if (req.headers.origin && req.headers.origin !== origin) return res.status(403).end();
    res.setHeader("Access-Control-Allow-Origin", origin);
    if (req.method === "OPTIONS") {
      res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
      res.setHeader("Access-Control-Allow-Headers", "Authorization, Content-Type");
      return res.status(204).end();
    }
    try {
      if (req.method === "GET") {
        if (req.query?.permissions === "1") {
          return res.status(200).json({ canUpdate: await isAdmin(req, adminId, request) });
        }
        return res.status(200).json(await read());
      }
      if (req.method !== "POST") return res.status(405).end();
      if (req.headers.origin !== origin || !(await isAdmin(req, adminId, request))) {
        return res.status(403).json({ error: "仅限管理员更新，请确认登录账号。" });
      }
      if (busy) return res.status(409).json({ error: "正在更新，请稍后再试。" });
      busy = true;
      try {
        return res.status(200).json(await update());
      } finally {
        busy = false;
      }
    } catch {
      return res.status(503).json({ error: "线上服务暂不可用，请稍后重试。" });
    }
  };
}

let pool;
function database() {
  return pool ??= makePool(process.env.AFFAIRS_DB_URL);
}
export default createHandler({
  adminId: process.env.AFFAIRS_ADMIN_ID,
  read: () => readAffairs(database()),
  update: () => updateAffairs(database()),
});
