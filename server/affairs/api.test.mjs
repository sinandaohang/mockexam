import { test } from "node:test";
import assert from "node:assert/strict";
import { collect } from "./sources.mjs";
import { affairsMiddleware } from "./api.mjs";
import { currentAffairs } from "../../src/data/currentAffairs.js";

const today = new Date("2026-12-25T01:00:00Z");
const issue = "/20261215/" + "a".repeat(32) + "/c.html";
const article = "/20261215/" + "b".repeat(32) + "/c.html";
const anchor = (url, title) => '<a href="' + url + '">' + title + '</a>';

function fixture(url) {
  if (url.endsWith("mulu.htm")) return anchor(issue, '<img alt="2026年第24期">');
  if (url.endsWith(issue)) return '<meta name="publishdate" content="2026-12-16">' +
    anchor(article, "<strong>文章</strong>") + anchor(article, "重复文章") +
    anchor("https://example.org" + article, "站外链接") + anchor(issue, "本期导读");
  if (url.includes("12371.cn")) return anchor("/2026/10/29/ARTI123.shtml", "中国共产党第二十届中央委员会第五次全体会议公报");
  if (url.includes("2026lh")) return anchor("/politics/20260313/abc/c.html","两会受权发布丨政府工作报告、") +
    anchor("/politics/20260305/def/c.html","一图速览政府工作报告");
  if (url.includes("kcdy")) return anchor("/politics/leaders/20261116/abc/c.html", "习近平在广东中山考察");
  if (url.includes("sh.gov.cn")) return anchor("/tjgb/20260330/abc.html", "2025年上海市国民经济和社会发展统计公报");
  if (url.includes("hubei")) return anchor("./202603/t20260318_5894552.shtml", "湖北省2025年国民经济和社会发展统计公报");
  throw new Error("Unexpected URL");
}

test("六个目录解析为四类，排除重复、其他域名及报告解读", async () => {
  const { items, failed } = await collect(fixture, today);
  assert.deepEqual(failed, []);
  assert.equal(items.length, 6);
  assert.deepEqual(new Set(items.map(i => i.category)), new Set(currentAffairs.map(c => c.name)));
  assert.equal(items[0].title, "文章");
  assert.equal(items[0].date, "2026-12-16");
  assert.equal(items[2].title, "2026 年政府工作报告");
  assert.equal(items[5].date, "2026-03-18");
  assert.ok(items.every(i => i.url.startsWith("https://")));
});

test("目录失败或空结果单独报告，不影响成功来源", async () => {
  const result = await collect(url => {
    if (url.includes("qstheory")) throw new Error("timeout");
    if (url.includes("12371")) return "<html></html>";
    return fixture(url);
  }, today);
  assert.deepEqual(result.failed, ["求是网", "共产党员网"]);
  assert.equal(result.items.length, 4);
});

test("跨年时两会召开前仍取上一年报告", async () => {
  const { items } = await collect(fixture, new Date("2027-01-01T08:00:00Z"));
  assert.ok(items.some(item => item.title === "2026 年政府工作报告"));
});

function client(update) {
  const api = affairsMiddleware("/mockexam/", { read: () => ({ items: [] }), update });
  const host = "localhost:5173";
  return async ({ method = "POST", origin = "http://" + host, address = "::1" } = {}) => {
    const req = { method, url: "/mockexam/api/current-affairs", socket: { remoteAddress: address },
      headers: { host, origin, "content-type": "application/json" } };
    const res = { writeHead(status) { this.status = status; }, end(body) { this.body = JSON.parse(body); } };
    await api(req, res);
    return res;
  };
}

test("仅本机同源请求可以触发更新，GET 仅读取", async () => {
  let called = 0;
  const request = client(() => { called++; return {}; });
  assert.equal((await request({ method: "GET" })).status, 200);
  assert.equal((await request({ origin: "https://example.org" })).status, 403);
  assert.equal((await request({ address: "192.168.1.4" })).status, 403);
  assert.equal(called, 0);
  assert.equal((await request()).status, 200);
  assert.equal(called, 1);
});

test("更新互斥，失败时不返回连接详情并允许重试", async () => {
  let reject;
  let retry = false;
  const request = client(() => retry ? {} : new Promise((_, fail) => { reject = fail; }));
  const first = request();
  assert.equal((await request()).status, 409);
  reject(new Error("sensitive"));
  const failure = await first;
  assert.equal(failure.status, 503);
  assert.doesNotMatch(failure.body.error, /sensitive/);
  retry = true;
  assert.equal((await request()).status, 200);
});
