import { makePool, settings } from "../postgres.mjs";
import { initialize, readAffairs, updateAffairs } from "./db.mjs";

const local = new Set(["::1", "127.0.0.1", "::ffff:127.0.0.1"]);

export function affairsMiddleware(base, { read, update }) {
  let busy = false;
  return async (req, res, next) => {
    if (req.url !== base + "api/current-affairs") return next();
    function reply(status, data) {
      res.writeHead(status, { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" });
      res.end(JSON.stringify(data));
    }
    const host = req.headers.host;
    if (!local.has(req.socket.remoteAddress) || !/^(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/.test(host)) {
      return reply(403, { error: "请在本机打开时政设置。" });
    }
    try {
      if (req.method === "GET") return reply(200, await read());
      if (req.method !== "POST" || req.headers.origin !== "http://" + host ||
          req.headers["content-type"] !== "application/json") {
        return reply(403, { error: "请从本机主站更新。" });
      }
      if (busy) return reply(409, { error: "正在更新，请稍后再试。" });
      busy = true;
      try {
        return reply(200, await update());
      } finally {
        busy = false;
      }
    } catch {
      return reply(503, { error: "时政数据库暂不可用，请检查本机数据库配置或稍后重试。" });
    }
  };
}

export function affairsPlugin() {
  function register(server) {
    let pool;
    function database() {
      return pool ??= makePool(settings().DATABASE_URL);
    }
    server.middlewares.use(affairsMiddleware(server.config.base, {
      read: () => readAffairs(database()),
      update: async () => {
        const db = database();
        await initialize(db);
        return updateAffairs(db);
      },
    }));
    server.httpServer?.once("close", () => pool?.end());
  }
  return { name: "local-current-affairs", configureServer: register, configurePreviewServer: register };
}
