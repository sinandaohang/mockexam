#!/usr/bin/env python3
"""
把「政治理论」考情分析题库（research/政治理论题库_去重98题.csv + 出处台账）
写入 Supabase，挂在一张「虚拟试卷」下（source_paper_id=kqfx-zzll-gk-std）。

复用现有 papers / materials / questions 三表，不新建表：
  papers    : 一张 category='kqfx' 的已发布虚拟试卷（前端套卷列表按 category 排除）
  materials : 每道题的「出处」→ 文献名称 + 链接（content 存 URL）
  questions : 98 道题（source_question_id = 年份序号 ID，如 2025-01）

用法:
  python3 scripts/import_kqfx.py --dry-run   # 只解析、校验，不写库
  python3 scripts/import_kqfx.py             # 写入（幂等 upsert）

密钥: scripts/.env 里的 SUPABASE_URL / SUPABASE_SERVICE_KEY（service_role，绕过 RLS）
"""
import argparse
import csv
import glob
import hashlib
import html
import json
import os
import re
import sys
import urllib.request
import urllib.error

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SCRIPT_DIR)
RESEARCH = os.path.join(ROOT, "research")
CSV_PATH = os.path.join(RESEARCH, "政治理论题库_去重98题.csv")

KQ_SOURCE_ID = "kqfx-zzll-gk-std"
PAPER_TITLE = "国考行测 · 政治理论题库（2022—2027）"
URL_RE = re.compile(r"https?://[^\s；;，、。|)>\]]+")

# 一题多材料：台账「出处文献名称」常在一格里点名多个文件，但主表只记了 1 个链接。
# 这里按题补全每个材料各自的名称与权威链接（来源：各台账末尾的「附链接」清单及同卷其他题）。
# 未列出的题按「一个名称 + 其链接」自动生成；多链接但未列的用「出处N」占位。
OVERRIDES = {
    "2022-02": [
        {"name": "《在庆祝中国人民解放军建军90周年大会上的讲话》", "url": "http://www.china.com.cn/news/2017-08/01/content_41329415.htm"},
        {"name": "党的十九大报告（及党章修正案）", "url": "http://cpc.people.com.cn/19th/n1/2017/1018/c414305-29594362.html"},
    ],
    "2022-06": [
        {"name": "《坚定不移走中国特色社会主义法治道路 为全面建设社会主义现代化国家提供有力法治保障》", "url": "http://chinapeace.gov.cn/app/c100078/2020-11/17/content_12415268.shtml"},
    ],
    "2022-08": [
        {"name": "《在全国脱贫攻坚总结表彰大会上的讲话》", "url": "https://www.henan.gov.cn/2021/02-25/2098275.html"},
    ],
    "2023-01": [
        {"name": "党的二十大报告（第三部分）", "url": "https://www.12371.cn/2022/10/16/ARTI1665900496746442.shtml"},
    ],
    "2023-12": [
        {"name": "《二〇二二年新年贺词》", "url": "http://big5.www.gov.cn/gate/big5/www.gov.cn/gongbao/content/2022/content_5669417.htm"},
        {"name": "“羲和号”发射报道", "url": "http://www.news.cn/politics/2021-10/15/c_1127962468.htm"},
    ],
    "2024-06": [
        {"name": "《习近平关于调查研究论述摘编》", "url": "https://www.12371.cn/special/dcyj/"},
        {"name": "内蒙古考察讲话", "url": "https://www.12371.cn/2023/06/09/ARTI1686276196201178.shtml"},
        {"name": "四川考察讲话", "url": "https://www.12371.cn/2023/07/31/ARTI1690793409383551.shtml"},
    ],
    "2024-08": [
        {"name": "习近平关于党的建设和组织工作的重要指示", "url": "https://www.12371.cn/2023/08/22/ARTI1692668963573633.shtml"},
    ],
    "2025-04": [
        {"name": "《在纪念红军长征胜利80周年大会上的讲话》", "url": "http://www.locpg.gov.cn/zt/2021-06/04/c_1211185828.htm"},
        {"name": "《坚定理想信念 补足精神之钙》（《求是》2021年第21期）", "url": "http://www.qizhiwang.org.cn/BIG5/n1/2021/1101/c422351-32270076.html"},
    ],
    "2026-05": [
        {"name": "《坚持法治国家、法治政府、法治社会一体建设》", "url": "http://m.people.cn/n4/0/2020/0421/c25-13885541-3_2.html"},
    ],
    "2026-11": [
        {"name": "《牢牢把住粮食安全主动权》", "url": "https://www.12371.cn/2022/09/24/ARTI1664016693719725.shtml"},
        {"name": "关于做好新时代党的统一战线工作的重要思想", "url": "https://www.qstheory.cn/zhuanqu/2024-01/16/c_1130060822.htm"},
    ],
    "2026-12": [],
    "2026-15": [
        {"name": "2022年春季中青年干部培训班讲话", "url": "https://www.qstheory.cn/wp/2022-03/03/c_1128433233.htm"},
        {"name": "2024年度民主生活会讲话（党性修养）", "url": "https://www.ccdi.gov.cn/toutiaon/202412/t20241216_394496_m.html"},
    ],
    "2026-17": [
        {"name": "恩格斯《致韦尔纳·桑巴特》（1895-03-11）", "url": "https://www.qstheory.cn/2018-05/04/c_1122784846.htm"},
        {"name": "习近平《在纪念马克思诞辰200周年大会上的讲话》", "url": "https://news.12371.cn/2018/05/04/ARTI1525405053580698.shtml"},
    ],
    "2026-19": [
        {"name": "习近平地方考察/代表团审议讲话（多源）", "url": "https://www.theorychina.org.cn/c/2025-07-08/1528644.shtml"},
        {"name": "交通运输工作相关报道", "url": "https://www.mot.gov.cn/jiaotongyaowen/202405/t20240528_4140029.html"},
    ],
    "2027-01": [
        {"name": "《树立和践行正确政绩观》（《求是》2026年第7期）", "url": "https://www.nopss.gov.cn/n1/2026/0401/c432288-40692910.html"},
    ],
    "2027-02": [
        {"name": "《习近平关于基层治理论述摘编》", "url": "https://www.12371.cn/2024/01/12/ARTI1705015679208789.shtml"},
        {"name": "《乡村全面振兴规划（2024—2027年）》", "url": "https://www.gov.cn/zhengce/202501/content_7000499.htm"},
    ],
    "2027-03": [
        {"name": "《前瞻布局和发展未来产业》（《求是》2026年第11期）", "url": "https://www.hubei.gov.cn/2019/ttxw/zsj/202605/t20260531_5947189.shtml"},
    ],
    "2027-05": [
        {"name": "《加强基础研究 实现高水平科技自立自强》（《求是》2023年第15期）", "url": "https://www.qstheory.cn/zhuanqu/2023-08/05/c_1129787626.htm"},
    ],
    "2027-10": [],
    "2027-12": [
        {"name": "《携手迎接挑战，合作开创未来》（博鳌2022年会演讲）", "url": "http://qstheory.cn/qshyjx/2022-04/23/c_1128587888.htm"},
        {"name": "《弘扬和平共处五项原则 携手构建人类命运共同体》", "url": "https://www.gov.cn/zhengce/202505/content_7023405.htm"},
    ],
    "2027-13": [
        {"name": "《关于持续推进城市更新行动的意见》", "url": "https://www.gov.cn/gongbao/2025/issue_12066/202505/content_7025479.html"},
        {"name": "广州荔湾“第五立面”私搭乱建整治实践", "url": "https://www.gz.gov.cn/xw/zwlb/gqdt/lwq/content/mpost_10586337.html"},
    ],
    "2027-14": [
        {"name": "《关于加快经济社会发展全面绿色转型的意见》", "url": "https://www.gov.cn/zhengce/202408/content_6967663.htm"},
        {"name": "天津港“智慧零碳”码头报道", "url": "http://www.news.cn/photo/20260616/11dd5160205b4e4b8b5d820ec4cb72e4/c.html"},
    ],
    "2027-15": [
        {"name": "2026年政府工作报告", "url": "http://www.ce.cn/xwzx/gnsz/gdxw/202603/t20260309_2813318.shtml"},
        {"name": "央行结构性货币政策（八项措施）", "url": "http://finance.people.com.cn/BIG5/n1/2026/0115/c1004-40646131.html"},
    ],
    "2027-18": [
        {"name": "《马克思主义基本原理》教材（马克思主义文化观）", "url": ""},
    ],
}

# 选项出处：某几个选项另有实质来源（区别于题干/材料本身），只给有实质内容的选项附链接。
# 结构：{id: [{label, name, url}]}；无实质来源的选项不列，前端就不显示「选项出处」。
OPTION_SOURCES = {
    "2022-06": [
        {"label": "③", "name": "《法治政府建设实施纲要（2021—2025年）》",
         "url": "http://cpc.people.com.cn/n1/2021/0811/c64387-32189902.html"},
    ],
    "2022-08": [
        {"label": "D", "name": "《关于实现巩固拓展脱贫攻坚成果同乡村振兴有效衔接的意见》",
         "url": "https://www.gov.cn/zhengce/2021-03/22/content_5594969.htm"},
    ],
    "2023-01": [
        {"label": "①⑤", "name": "《扎实推动共同富裕》",
         "url": "https://www.dswxyjy.org.cn/BIG5/n1/2021/1015/c423712-32255094.html"},
        {"label": "①⑤", "name": "“七一”讲话（2021-07-01）",
         "url": "https://www.ccdi.gov.cn/toutiao/202107/t20210701_245332.html"},
    ],
    "2024-08": [
        {"label": "④⑤", "name": "党的十九大报告（党的建设总要求）",
         "url": "https://cpc.people.com.cn/n1/2017/1028/c64094-29613660-15.html"},
    ],
    "2026-05": [
        {"label": "A/D", "name": "中央全面依法治国工作会议讲话（2020-11-16）",
         "url": "http://chinapeace.gov.cn/app/c100078/2020-11/17/content_12415268.shtml"},
    ],
    "2026-12": [
        {"label": "B/C", "name": "《加快建设教育强国》（《求是》2025年第11期）",
         "url": "https://www.ccps.gov.cn/xxsxk/zyls/202505/t20250531_167231.shtml"},
        {"label": "D", "name": "二十届中央政治局第五次集体学习讲话",
         "url": "http://politics.people.com.cn/n1/2023/0530/c1024-40001653.html"},
    ],
    "2027-01": [
        {"label": "①", "name": "二十届三中全会《决定》第（58）条",
         "url": "https://www.12371.cn/2024/08/14/ARTI1723601239398987.shtml"},
    ],
    "2027-03": [
        {"label": "C", "name": "新华社报道《习近平总书记指引未来产业发展》",
         "url": "https://www.nmg.gov.cn/zwyw/qgyw/202602/t20260213_2862909.html"},
    ],
    "2027-05": [
        {"label": "A", "name": "《在加强基础研究座谈会上的讲话》（《求是》2026年第18期）",
         "url": "https://www.ccdi.gov.cn/toutiaon/202609/t20260915_512564_m.html"},
    ],
    "2027-10": [
        {"label": "B", "name": "《中华人民共和国生态环境法典》第119条",
         "url": "https://sthjj.weinan.gov.cn/zfxxgk/fdzdgknr/zcfg/2072859202275127298.html"},
        {"label": "C/D", "name": "《提高防灾减灾救灾能力》（《求是》2026年第16期）",
         "url": "https://www.ccdi.gov.cn/toutiaon/202608/t20260815_506893_m.html"},
    ],
    "2027-18": [
        {"label": "B", "name": "党的十九大报告",
         "url": "https://cpc.people.com.cn/n1/2017/1028/c64094-29613660-9.html"},
    ],
}


def load_env():
    env = dict(os.environ)
    path = os.path.join(SCRIPT_DIR, ".env")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return env


ENV = load_env()
URL = (ENV.get("SUPABASE_URL") or "").rstrip("/")
KEY = ENV.get("SUPABASE_SERVICE_KEY") or ""
AUTH = {"apikey": KEY, "Authorization": f"Bearer {KEY}"}


def rest_upsert(table, rows, on_conflict, retries=3):
    """批量 upsert，返回 representation（含 id）。"""
    import time
    url = f"{URL}/rest/v1/{table}?on_conflict={on_conflict}"
    headers = {
        **AUTH,
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=representation",
    }
    body = json.dumps(rows, ensure_ascii=False).encode("utf-8")
    last = ""
    for i in range(retries):
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = f"{e.code} {e.read().decode('utf-8', 'replace')[:300]}"
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(1.5 * (i + 1))
                continue
            raise RuntimeError(f"{table} upsert 失败: {last}")
        except Exception as e:  # noqa
            last = str(e)
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"{table} upsert 重试失败: {last}")


def rest_delete(table, filt, retries=3):
    """按过滤条件删除（service_role 绕过 RLS）。"""
    import time
    url = f"{URL}/rest/v1/{table}?{filt}"
    headers = {**AUTH, "Prefer": "return=minimal"}
    last = ""
    for i in range(retries):
        req = urllib.request.Request(url, headers=headers, method="DELETE")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status
        except urllib.error.HTTPError as e:
            last = f"{e.code} {e.read().decode('utf-8', 'replace')[:200]}"
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(1.5 * (i + 1))
                continue
            raise RuntimeError(f"{table} delete 失败: {last}")
        except Exception as e:  # noqa
            last = str(e)
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"{table} delete 重试失败: {last}")


def esc_paras(text):
    """纯文本 → 每个换行一段 <p>…</p>（转义 HTML）。"""
    parts = [html.escape(x.strip()) for x in (text or "").split("\n") if x.strip()]
    return "".join(f"<p>{p}</p>" for p in parts)


def parse_ledgers():
    """返回 {id: {title, org, urls}}，ID 形如 2025-01；urls 为该题的全部出处链接。"""
    src = {}
    for fp in sorted(glob.glob(os.path.join(RESEARCH, "出处台账_20*.md"))):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) < 7:
                continue
            qid = cells[0]
            if not re.fullmatch(r"20\d\d-\d{2}", qid):
                continue
            urls = URL_RE.findall(cells[5])
            src[qid] = {
                "title": cells[1],
                "org": cells[2],
                "urls": urls,
            }
    return src


def build_sources(qid, title, urls):
    """返回该题的 [{name,url}]：优先用 OVERRIDES，否则按名称/链接生成。"""
    if qid in OVERRIDES:
        return OVERRIDES[qid]
    if len(urls) == 1:
        return [{"name": title, "url": urls[0]}]
    if len(urls) > 1:
        return [{"name": f"出处{i + 1}", "url": u} for i, u in enumerate(urls)]
    return [{"name": title, "url": ""}]


def build():
    src = parse_ledgers()
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    # 每年内按文件顺序编号（与出处台账一致）
    seq = {}
    mapped = []
    for r in rows:
        y = r["年份"]
        seq[y] = seq.get(y, 0) + 1
        mapped.append((f"{y}-{seq[y]:02d}", r))

    # 按 年份升序、年内序号升序 分配 question_no
    mapped.sort(key=lambda x: x[0])
    letter = {"A": 0, "B": 1, "C": 2, "D": 3}

    # 材料（出处）：每题一组 {name,url}；content 存该数组的 JSON
    materials = {}
    srcmap = {}
    for qid, r in mapped:
        s = src.get(qid, {})
        title = s.get("title", "").strip()
        urls = [u for u in s.get("urls", []) if u]
        if not title and not urls:
            title = "出处未收录"
        stem_sources = build_sources(qid, title, urls)
        opt_sources = OPTION_SOURCES.get(qid, [])
        content = json.dumps({"stem": stem_sources, "options": opt_sources}, ensure_ascii=False)
        smid = "src-" + hashlib.sha1(f"{title}|{content}".encode()).hexdigest()[:16]
        key = (title, content)
        if key not in materials:
            materials[key] = {"source_material_id": smid, "title": title, "content": content}
        srcmap[qid] = materials[key]["source_material_id"]

    questions = []
    for no, (qid, r) in enumerate(mapped, start=1):
        smid = srcmap[qid]
        ans = (r["正确答案"] or "").strip().upper()
        rate = r["正确率(%)"].strip()
        questions.append({
            "qid": qid,
            "question_no": no,
            "source_question_id": qid,
            "stem": esc_paras(r["题干"]),
            "options": [esc_paras(r["选项A"]), esc_paras(r["选项B"]),
                        esc_paras(r["选项C"]), esc_paras(r["选项D"])],
            "correct_options": [letter[ans]] if ans in letter else [],
            "analysis": esc_paras(r["解析"]),
            "correct_rate": float(rate) if rate else None,
            "source_material_id": smid,
        })
    return mapped, materials, questions


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--reset", action="store_true", help="先删除该虚拟试卷下的旧题目/材料再导入")
    args = ap.parse_args()

    if not URL or not KEY:
        sys.exit("缺少 SUPABASE_URL / SUPABASE_SERVICE_KEY（scripts/.env）")

    mapped, materials, questions = build()
    years = {}
    for q in questions:
        years[q["qid"][:4]] = years.get(q["qid"][:4], 0) + 1
    print(f"题目 {len(questions)} 道；材料 {len(materials)} 条；年份 {years}")

    if args.dry_run:
        print("dry-run，未写库。示例：")
        print(json.dumps(questions[0], ensure_ascii=False, indent=2)[:600])
        return

    # 1) 虚拟试卷
    [paper] = rest_upsert("papers", [{
        "source_paper_id": KQ_SOURCE_ID,
        "title": PAPER_TITLE,
        "region": "国考",
        "category": "kqfx",
        "total_questions": len(questions),
        "is_free": True,
        "status": "published",
        "source": "kqfx",
    }], "source_paper_id")
    pid = paper["id"]
    print("试卷 id:", pid)

    if args.reset:
        rest_delete("questions", f"paper_id=eq.{pid}")
        rest_delete("materials", f"paper_id=eq.{pid}")
        print("已清空旧题目/材料")

    # 2) 材料
    mat_rows = [{"paper_id": pid, **m} for m in materials.values()]
    mat_res = rest_upsert("materials", mat_rows, "paper_id,source_material_id")
    smid_to_id = {m["source_material_id"]: m["id"] for m in mat_res}
    print("材料 upsert:", len(mat_res))

    # 3) 题目
    q_rows = []
    for q in questions:
        q_rows.append({
            "paper_id": pid,
            "question_no": q["question_no"],
            "question_type": 1,
            "source_question_id": q["source_question_id"],
            "stem": q["stem"],
            "options": q["options"],
            "correct_options": q["correct_options"],
            "analysis": q["analysis"],
            "correct_rate": q["correct_rate"],
            "is_objective": True,
            "material_id": smid_to_id.get(q["source_material_id"]),
        })
    q_res = rest_upsert("questions", q_rows, "paper_id,question_no")
    print("题目 upsert:", len(q_res))
    print("完成。")


if __name__ == "__main__":
    main()
