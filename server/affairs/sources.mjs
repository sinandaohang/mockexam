import { parse } from "parse5";

const qiushi = "https://www.qstheory.cn/qs/mulu.htm";
const articlePath = /^\/\d{8}\/[a-f0-9]{32}\/c\.html$/i;

async function loadPage(url) {
  const response = await fetch(url, { redirect: "error", signal: AbortSignal.timeout(12000) });
  if (!response.ok) throw new Error("HTTP " + response.status);
  const chunks = [];
  let size = 0;
  for await (const chunk of response.body) {
    size += chunk.length;
    if (size > 3000000) throw new Error("Page too large");
    chunks.push(chunk);
  }
  return Buffer.concat(chunks).toString("utf8");
}

function attr(node, name) {
  return node.attrs?.find(a => a.name === name)?.value;
}

function text(node) {
  if (node.nodeName === "#text") return node.value;
  if (node.tagName === "img") return attr(node, "alt") || "";
  return (node.childNodes || []).map(text).join("");
}

// 只接受目录本站的原文链接，不跟随页面内的第三方跳转。
function links(document, base) {
  const origin = new URL(base).origin;
  const result = [];
  function visit(node) {
    if (node.tagName === "a" && attr(node, "href")) {
      let url;
      try { url = new URL(attr(node, "href"), base); } catch { return; }
      if (url.protocol === "http:") url.protocol = "https:";
      if (url.origin !== origin || url.username || url.password) return;
      const title = text(node).replace(/\s+/g, " ").trim();
      if (title) result.push({ title, path: url.pathname, url: origin + url.pathname });
      return;
    }
    node.childNodes?.forEach(visit);
  }
  visit(document);
  return result;
}

function pathDate(path) {
  return path.match(/\/t?(20\d{2})\/?(\d{2})\/?(\d{2})[\/_]/)?.slice(1).join("-");
}

function validDate(date, today) {
  if (!date || date < "2024-01-01" || date > today) return false;
  const value = Date.parse(date);
  return Number.isFinite(value) && new Date(value).toISOString().slice(0, 10) === date;
}

async function issueArticles(load) {
  const issue = links(parse(await load(qiushi)), qiushi)
    .find(a => /^20\d{2}年第\d+期$/.test(a.title) && articlePath.test(a.path));
  if (!issue) throw new Error("Missing issue");
  const document = parse(await load(issue.url));
  const html = document.childNodes.find(n => n.tagName === "html");
  const head = html.childNodes.find(n => n.tagName === "head");
  const date = head.childNodes.find(n => attr(n, "name") === "publishdate");
  const published = date && attr(date, "content");
  const source = "求是网 · " + issue.title;
  return links(document, issue.url)
    .filter(a => articlePath.test(a.path) && !/^(本期导读|——|【)/.test(a.title))
    .map(a => ({ ...a, date: published || pathDate(a.path), source }));
}

function sources(today) {
  // 全国两会召开前使用上一年专题。报告以新华社受权发布的全文为准。
  const year = Number(today.slice(0, 4)) - (today.slice(5) < "03-01" ? 1 : 0);
  return [
    { name: "求是网", category: "《求是》文章", collect: issueArticles },
    {
      name: "共产党员网", category: "重大会议公报",
      url: "https://www.12371.cn/special/lczgzyqh/",
      accept: a => /^中国共产党第.+届中央委员会第.+次全体会议公报$/.test(a.title)
        && a.path.endsWith(".shtml"),
    },
    {
      name: "新华网 · 全国两会", category: "政府工作报告",
      url: "https://www.news.cn/politics/" + year + "lh/",
      accept: a => /^(两会受权发布[丨|｜]|李强作)?《?政府工作报告》?(（全文）|、)?$/.test(a.title)
        && a.path.startsWith("/politics/" + year + "03") && a.path.endsWith("/c.html"),
      title: year + " 年政府工作报告",
    },
    {
      name: "新华网 · 考察调研", category: "地方考察 / 省情文件",
      url: "https://www.news.cn/politics/leaders/xijinping/kcdy.htm",
      accept: a => /^习近平在.+考察/.test(a.title) && a.path.endsWith("/c.html"),
    },
    {
      name: "上海市统计局", category: "地方考察 / 省情文件",
      url: "https://tjj.sh.gov.cn/tjgb/index.html",
      accept: a => /^\d{4}年上海市国民经济和社会发展统计公报$/.test(a.title),
    },
    {
      name: "湖北省人民政府", category: "地方考察 / 省情文件",
      url: "https://www.hubei.gov.cn/hbfb/sj/tjgb/",
      accept: a => /^湖北省\d{4}年国民经济和社会发展统计公报$/.test(a.title),
    },
  ];
}

async function readDirectory(feed, load) {
  return links(parse(await load(feed.url)), feed.url).filter(feed.accept).map(a => ({
    ...a, date: pathDate(a.path), title: feed.title || a.title, source: feed.name,
  }));
}

export async function collect(load = loadPage, now = new Date()) {
  const today = now.toLocaleDateString("sv-SE", { timeZone: "Asia/Shanghai" });
  const results = await Promise.all(sources(today).map(async feed => {
    try {
      const links = feed.collect ? await feed.collect(load) : await readDirectory(feed, load);
      const rows = new Map();
      for (const { url, title, date, source } of links) {
        if (!validDate(date, today) || title.length > 240 || rows.has(url)) continue;
        rows.set(url, { url, title, date, source, category: feed.category });
      }
      if (rows.size && rows.size <= 100) return { name: feed.name, items: [...rows.values()] };
    } catch {
      // 栏目相互独立，某个目录暂不可用时保留其历史数据。
    }
    return { name: feed.name, items: [] };
  }));
  return {
    items: results.flatMap(r => r.items),
    failed: results.filter(r => !r.items.length).map(r => r.name),
    total: results.length,
  };
}
