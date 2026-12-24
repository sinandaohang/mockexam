import { test } from "node:test";
import assert from "node:assert/strict";
import { createHandler } from "../../api/current-affairs.js";

const origin = "https://sinandaohang.github.io";
function setup(adminId = "owner") {
  let writes = 0;
  const handler = createHandler({
    read: () => ({ items: [] }),
    update: () => ({ writes: ++writes }),
    adminId,
    request: async (url, options) => {
      assert.ok(url.endsWith("/auth/v1/user"));
      assert.equal(options.redirect, "error");
      return Response.json({ id: options.headers.Authorization === "Bearer valid" ? "owner" : "other" });
    },
  });
  return async (method, authorization, source = origin, query = {}) => {
    const res = {
      headers: {},
      setHeader(name, value) { this.headers[name] = value; },
      status(value) { this.code = value; return this; },
      json(body) { this.body = body; },
      end() {},
    };
    await handler({ method, headers: { origin: source, authorization }, query, body: { id: "owner" } }, res);
    return res;
  };
}

test("公开列表、跨域预检和管理员权限查询", async () => {
  const request = setup();
  assert.deepEqual((await request("GET")).body, { items: [] });
  const preflight = await request("OPTIONS");
  assert.equal(preflight.code, 204);
  assert.equal(preflight.headers["Access-Control-Allow-Origin"], origin);
  for (const token of ["valid", "other"]) {
    const result = await request("GET", "Bearer " + token, origin, { permissions: "1" });
    assert.equal(result.body.canUpdate, token === "valid");
  }
});

test("服务端只允许指定的 Supabase 用户触发更新", async () => {
  const request = setup();
  assert.equal((await request("POST")).code, 403);
  assert.equal((await request("POST", "Bearer other")).code, 403);
  assert.equal((await request("POST", "Bearer valid", "https://example.com")).code, 403);
  assert.equal((await setup("")("POST", "Bearer valid")).code, 403);
  assert.deepEqual((await request("POST", "Bearer valid")).body, { writes: 1 });
});
