#!/usr/bin/env python3
"""2026-12-17 十分类全批扫描（网页端主通道，串行 listing + 低并发 abs）。

第十一条检索纪律：并发打 export.arxiv.org 会限掉整个 IP，arxiv.org 网页端是独立限流池。
  step1 listing：十分类 /list/<cat>/recent?show=2000 串行抓 ID+标题+公告日期
  step2 abstracts：仅对宽口径初筛命中的未收录候选抓 /abs/<id> 补摘要（低并发 4）
                   并以 /tmp/full_1216.json 的摘要为缓存，已抓过的 ID 直接复用，零重复请求
  step3 合并去重输出 /tmp/full_1216.json（funnel_1215.py 直接消费）

本轮背景：窗口 12-10→12-17，相对上一轮（12-09→12-16）新增 12-16 公告批次。
按「零命中不得判为供给为零」纪律，不做第三遍同义词硬凑，改在同批次里逐篇判读
（含 12-16 WATCH 兑现：One Model Two Verdicts / Safety-Task Accuracy Diverge /
 Safety Tax Squeeze / Human Approvals / MTP Acceptance-Curve Audit / A Calibrated Canary /
 Accuracy Is Not a Threshold / ScopeGuard）。

用法: python3 scripts/grab_1217.py listing
      python3 scripts/grab_1217.py abstracts
"""
import re, json, html as H, os, sys, glob, time, subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

CATS = ["cs.CV", "cs.LG", "cs.CL", "cs.AI", "cs.CR",
        "cs.MM", "cs.RO", "cs.HC", "cs.SE", "eess.IV"]
WIN_FROM, WIN_TO = "2026-12-10", "2026-12-17"
POOL = "/tmp/pool_1217.json"
PREV = "/tmp/full_1216.json"
FINAL = "/tmp/full_1217.json"

MON = {"Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04", "May": "05", "Jun": "06",
       "Jul": "07", "Aug": "08", "Sep": "09", "Oct": "10", "Nov": "11", "Dec": "12"}
ITEM = re.compile(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", re.S)
H3 = re.compile(r"<h3>(.*?)</h3>", re.S)


def curl(url, timeout=90):
    for a in range(4):
        r = subprocess.run(["curl", "-sL", "--max-time", str(timeout),
                            "-A", "Mozilla/5.0", url], capture_output=True, text=True)
        if r.returncode == 0 and len(r.stdout) > 2000:
            return r.stdout
        time.sleep(5 + 5 * a)
    return ""


def clean(s):
    s = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s))).strip()
    return re.sub(r"^(?:Title|Abstract):\s*", "", s).strip()


def date_of(h3):
    m = re.search(r"(\d{1,2}) ([A-Za-z]{3}) (\d{4})", h3)
    if not m:
        return None
    return "%s-%s-%02d" % (m.group(3), MON.get(m.group(2), "00"), int(m.group(1)))


def parse_listing(txt, cat):
    heads = [(m.start(), date_of(m.group(1))) for m in H3.finditer(txt)]
    heads = [(p, d) for p, d in heads if d]
    out = []
    for m in ITEM.finditer(txt):
        pos = m.start()
        cur = None
        for p, d in heads:
            if p < pos:
                cur = d
            else:
                break
        if cur is None or not (WIN_FROM <= cur <= WIN_TO):
            continue
        aid = re.search(r"/abs/(\d{4}\.\d{4,5})", m.group(1))
        if not aid:
            continue
        tm = re.search(r"list-title[^>]*>(.*?)</div>", m.group(2), re.S)
        am = re.search(r"list-authors[^>]*>(.*?)</div>", m.group(2), re.S)
        cm = re.search(r"list-comments[^>]*>(.*?)</div>", m.group(2), re.S)
        out.append({"id": aid.group(1), "title": clean(tm.group(1)) if tm else "",
                    "authors": clean(am.group(1)) if am else "",
                    "comments": clean(cm.group(1)) if cm else "",
                    "published": cur, "cats": [cat], "abstract": ""})
    return out


def step_listing():
    allp = {}
    for cat in CATS:
        url = "https://arxiv.org/list/%s/recent?skip=0&show=2000" % cat
        txt = curl(url)
        items = parse_listing(txt, cat)
        print("%s: raw_html=%d items_in_window=%d" % (cat, len(txt), len(items)), flush=True)
        for p in items:
            key = p["id"].split("v")[0]
            if key in allp:
                allp[key]["cats"] = sorted(set(allp[key]["cats"] + p["cats"]))
            else:
                allp[key] = p
        time.sleep(2.0)
    papers = list(allp.values())
    json.dump(papers, open(POOL, "w"), ensure_ascii=False)
    print("=== POOL %d ===" % len(papers), flush=True)
    print("DATES", dict(sorted(Counter(p["published"] for p in papers).items())), flush=True)
    print("CATS", dict(Counter(c for p in papers for c in p["cats"]).most_common(14)), flush=True)
    have = {os.path.basename(f).split("_")[0] for f in glob.glob("categories/*/papers/*.md")}
    fresh = [p for p in papers if p["id"].split("v")[0] not in have]
    print("NOT-collected:", len(fresh), flush=True)
    print("FRESH DATES", dict(sorted(Counter(p["published"] for p in fresh).items())), flush=True)


WIDE = re.compile(
    r"(safety|safe|harm|risk|guard|moderation|moderate|NSFW|toxic|refus|"
    r"align|jailbreak|adversarial|attack|defen|policy|privacy|watermark|provenance|"
    r"rewrite|rephras|sanitiz|paraphras|prompt|instruction|"
    r"text-to-image|image generation|image editing|image edit|diffusion|generat|"
    r"benchmark|evaluation|eval|dataset|audit|annotat|label|"
    r"calibrat|conformal|threshold|operating point|coverage|confidence|uncertaint|"
    r"reward|preference|optimiz|reinforcement|GRPO|"
    r"consisten|fidelity|preserv|regression|drift|robust|"
    r"reweight|resampl|imbalanc|hard negative|active learning|distill|"
    r"ordinal|hierarch|taxonom|granular|multi-class|"
    r"multilingual|cross-lingual|code-switch|translation|"
    r"video|temporal|trace|telemetry|observab|canary|shadow|"
    r"concept eras|unlearn|erase|forget|ablat|"
    r"edit|instruction-based|unified|"
    r"disclosure|lookahead|resampl|steering|guidance|latent|denois|"
    r"user perception|false refusal|over-refusal|helpfulness|"
    r"retriev|lexicon|top-k|fallback|timeout|degrad|"
    r"quantiz|fp8|fp4|serving|latency|TTFT|speculativ)", re.I)


def step_abstracts():
    papers = json.load(open(POOL))
    have = {os.path.basename(f).split("_")[0] for f in glob.glob("categories/*/papers/*.md")}

    cache = {}
    if os.path.exists(PREV):
        for q in json.load(open(PREV)):
            if q.get("abstract"):
                cache[q["id"].split("v")[0]] = q
        print("CACHE from 12-16: %d ids with abstract" % len(cache), flush=True)

    cand = [p for p in papers if p["id"].split("v")[0] not in have
            and WIDE.search(p["title"] or "")]
    todo, reused = [], 0
    for p in papers:
        key = p["id"].split("v")[0]
        q = cache.get(key)
        if q and q.get("abstract"):
            p["abstract"] = q["abstract"]
            if not p.get("comments") and q.get("comments"):
                p["comments"] = q["comments"]
            reused += 1
    for p in cand:
        if not p.get("abstract"):
            todo.append(p)
    print("CAND by title: %d | cached-backfill: %d | TODO fetch: %d"
          % (len(cand), reused, len(todo)), flush=True)

    def one(p):
        txt = curl("https://arxiv.org/abs/%s" % p["id"], timeout=60)
        m = re.search(r'<blockquote class="abstract[^>]*>(.*?)</blockquote>', txt, re.S)
        if m:
            p["abstract"] = clean(m.group(1))
        cm = re.search(r'<td class="tablecell comments[^>]*>(.*?)</td>', txt, re.S)
        if cm and not p.get("comments"):
            p["comments"] = clean(cm.group(1))
        return p

    done = 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(one, p): p for p in todo}
        for f in as_completed(futs):
            try:
                f.result()
            except Exception as e:
                print("abs err", e, flush=True)
            done += 1
            if done % 100 == 0:
                print("  abs done %d/%d" % (done, len(todo)), flush=True)

    json.dump(papers, open(FINAL, "w"), ensure_ascii=False)
    withabs = sum(1 for p in papers if p.get("abstract"))
    print("=== FINAL POOL %d | with abstract %d | cand %d ===" % (len(papers), withabs, len(cand)), flush=True)
    print("DATES", dict(sorted(Counter(p["published"] for p in papers).items())), flush=True)


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "listing"
    if step == "listing":
        step_listing()
    else:
        step_abstracts()
