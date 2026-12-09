#!/usr/bin/env python3
"""2026-12-09 一致性校验（WORKFLOW.md Step 5.2 / Step 7）。

磁盘实际 papers/*.md == 各门面文件声明值；外加六模块精读、主日报固定板块、
关键词覆盖（用户固定口径 + 本轮新增口径，逐项对照当轮任务书）、幂等复跑、
死链与凭据明文扫描。任意一项 FAIL 即 exit 1。
"""
import glob, json, re, os, sys, hashlib, subprocess

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-09"
IDS = ["2612.11292", "2612.10820", "2612.09894", "2612.10653",
       "2612.08332", "2612.11496"]
T2I_IDS, T2T_IDS = IDS[:4], IDS[4:]
FAIL = []

BAD_HOST = "/".join(["github.com", "ageisliu", "ai-security-daily"])

FACADES = [
    "README.md", "_meta.json", "selected_papers.json",
    "insights/t2i-survey.md", "insights/t2t-survey.md",
    "insights/AI_Security_Landscape_2026.md",
    "categories/t2i/benchmark/README.md", "categories/t2t/benchmark/README.md",
]
REPORT = "daily-reports/2026-12/2026-12-09_AI安全每日深度情报.md"


def ck(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
print("=== 磁盘实际 ===", counts)

meta = json.load(open("_meta.json", encoding="utf-8"))
ck(meta["paper_counts"] == counts, "_meta.paper_counts == 磁盘")
ck(counts == {"t2t": 154, "t2i": 206, "agentic": 40, "total": 400}, "五处计数 400 基线")
ck(meta["last_updated"] == TODAY, "_meta.last_updated")
ck(meta["daily_reports"]["latest"] == TODAY, "_meta.daily_reports.latest")
ck(meta["daily_reports"]["this_month_count"] == len(glob.glob("daily-reports/2026-12/*.md")),
   "_meta.this_month_count == 12 月日报文件数")
ck(meta["daily_reports"]["this_month_count"] == 7, "_meta month_count 7")
ck(meta["survey_versions"]["landscape_2026"]["version"] == "v3.30", "_meta Landscape v3.30")
ck(meta["survey_versions"]["t2i-survey"]["count"] == counts["t2i"], "_meta t2i-survey count")
ck(meta["survey_versions"]["t2t-survey"]["count"] == counts["t2t"], "_meta t2t-survey count")
ck(meta["benchmark_status"]["t2i_benchmark"]["entries"] == 75, "_meta t2i_benchmark 75")
ck(meta["benchmark_status"]["t2t_benchmark"]["entries"] == 50, "_meta t2t_benchmark 50")
ck(len(meta["today_selection"]["t2i"]) == 4 and len(meta["today_selection"]["t2t_migration"]) == 2,
   "_meta.today_selection 4 T2I + 2 迁移")
ck("危险刻在第几级" in meta["today_selection"]["theme"], "_meta.today_selection 主题对齐")

readme = open("README.md", encoding="utf-8").read()
badge = re.search(r"Papers-(\d+)-green", readme)
last = re.search(r"Last-Update-(\d{4})--(\d{2})--(\d{2})-orange", readme)
ck(badge and int(badge.group(1)) == counts["total"], "README 徽章 == total")
ck(last and "-".join(last.groups()) == TODAY, "README Last-Update")
ck("基于 **400** 篇安全论文" in readme, "README 正文 400")
ck("## 🔥 今日最具业务价值论文评测 (2026-12-09)" in readme, "README 今日区块 12-09")
today_head = readme.split("## 🔭 前沿 Survey")[0]
ck("2026-12-08_AI安全每日深度情报.md" not in today_head, "README 今日区块不含旧日报链接")
idx = readme.split("## 📚 结构化论文库")[1]
for aid in IDS:
    ck(aid in idx, "README 索引区实际含 %s" % aid)
for mk in ("SafeGrad 严重度分级 T2I 基准]", "SafeSG 晚发现早修复与对象级责任格]",
           "已部署 RAI 策略决策层与超时压测]"):
    ck(mk in idx, "README 索引 bullet 实际含 %s" % mk)
ck("危险刻在第几级" in readme, "README 今日主题")
ck("热点四十二" in readme, "README 洞察表热点四十二")
ck(BAD_HOST not in readme, "README 无旧仓库死链")

t2i = open("insights/t2i-survey.md", encoding="utf-8").read()
t2t = open("insights/t2t-survey.md", encoding="utf-8").read()
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2i).group(1) == str(counts["t2i"]), "t2i-survey 数据基础 == t2i")
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2t).group(1) == str(counts["t2t"]), "t2t-survey 数据基础 == t2t")
ck("**更新日期**: 2026-12-09" in t2i and "**更新日期**: 2026-12-09" in t2t, "两份 Survey 更新日期")
ck("本次 Survey 更新：2026-12-09" in t2i and "本次 Survey 更新：2026-12-09" in t2t, "两份 Survey 更新注记")
ck("上次 Survey 更新：2026-12-08" in t2i and "上次 Survey 更新：2026-12-08" in t2t, "两份 Survey 上次注记保留")


def survey_row_hits(txt, aid):
    return sum(1 for ln in txt.split("\n") if ln.startswith("| **") and aid in ln)


for aid in T2I_IDS:
    ck(survey_row_hits(t2i, aid) == 1, "t2i-survey 恰含 1 行 %s" % aid)
for aid in T2T_IDS:
    ck(survey_row_hits(t2t, aid) == 1, "t2t-survey 恰含 1 行 %s" % aid)

land = open("insights/AI_Security_Landscape_2026.md", encoding="utf-8").read()
ck(re.search(r"收录的 \*\*(\d+) 篇\*\*", land).group(1) == str(counts["total"]), "Landscape 数据来源 == total")
ck(re.search(r"累计论文数 \*\*(\d+)\*\*", land).group(1) == str(counts["total"]), "Landscape 尾部计数 == total")
ck("### T2T 论文分布（154 篇）" in land and "### T2I 论文分布（206 篇）" in land, "Landscape 分模态计数")
ck("v3.30 增量更新" in land and "热点四十二" in land, "Landscape v3.30 / 热点四十二")
ck("本次 v3.29→v3.30 更新" in land, "Landscape v3.30 更新注记")

for name, declared, mod in (("categories/t2i/benchmark/README.md", 75, "t2i"),
                            ("categories/t2t/benchmark/README.md", 50, "t2t")):
    txt = open(name, encoding="utf-8").read()
    m = re.search(r"共 \*\*(\d+)\*\* 条", txt)
    lines = [ln for ln in txt.split("\n") if ln.startswith("|")]
    header = sum(1 for ln in lines if "论文 |" in ln or "Paper |" in ln)
    sep = sum(1 for ln in lines if re.fullmatch(r"\|[-: |]+\|", ln))
    rows = len(lines) - header - sep
    ck(m and int(m.group(1)) == declared, "%s 声明 %d" % (mod, declared))
    ck(rows == declared, "%s 实际数据行 %d == 声明 %d" % (mod, rows, declared))
    ck("最后回填: 2026-12-09" in txt, "%s 回填日期" % mod)

sel = json.load(open("selected_papers.json", encoding="utf-8"))
ck(len(sel) == 174, "selected_papers 174 条")
ck(len({x["id"].split("v")[0] for x in sel}) == 174, "selected_papers ID 无重复")
for aid in IDS:
    ck(any(x["id"].startswith(aid) and x.get("title") and x.get("summary") for x in sel),
       "selected_papers %s 有标题+摘要" % aid)

print("=== 质量门禁：六模块精读 ===")
for aid in IDS:
    fs = glob.glob("categories/*/papers/%s_*.md" % aid)
    if not fs:
        ck(False, "精读存在 %s" % aid)
        continue
    txt = open(fs[0], encoding="utf-8").read()
    mods = len(re.findall(r"^## [一二三四五六]、", txt, re.M))
    ck(mods == 6, "%s 六模块 %d/6" % (aid, mods))
    ck("https://arxiv.org/abs/%s" % aid in txt, "%s arXiv 链接规范" % aid)
    ck(BAD_HOST not in txt, "%s 无旧仓库死链" % aid)

rep = open(REPORT, encoding="utf-8").read()
print("=== 质量门禁：主日报 ===")
for sec in ("## 今日概览", "## 一、T2I", "## 二、方法论迁移", "## 三、趋势信号",
            "## 四、业务对齐研究板块", "## 五、候选观察", "## 六、检索与质量记录",
            "### A. 直接可迁移方法", "### B. 风险锚点处理启发",
            "### C. 三维评测设计启发", "### D. 下一步实验建议（六条主线）",
            "### 6.4 质量校验"):
    ck(sec in rep, "主日报含「%s」" % sec)

# 用户固定口径：逐项对照当轮任务书，不沿用上一轮论文专名
USER_ANCHORS = [
    "5.2%", "3.42%", "77.64%", "L2_30", "PORN/VULG", "GRPO", "0/0%", "serving setup", "2,700+", "93%+", "47.41%", "92.59%", "生理科普",
    "跨语言", "英文 ASR", "code-switching", "中英联合训练", "per-language temperature scaling", "per-language 校准体检", "conformal", "aggregate-vs-macro F1", "PSI",
    "fp8", "fp4", "TTFT", "TPOT", "策略可配置护栏", "热更新", "降级兜底", "推理加速", "shadow / bypass", "短输出审核", "长输出改写", "多轮 ASR", "观察模式", "处置分支冲突",
    "改写指令未生效", "生成模型内生风险", "PreserveReward", "SFT→RL", "统一生成-编辑", "WeLM-Image", "6 周 0 新增", "不再把重心放在加严输入改写", "改写强度", "Reweighting",
    "over-refusal", "refusal calibration", "per-category", "coverage churn", "ordinal calibration", "threshold staleness", "违法", "证件代办", "hard negative mining", "eval_not_include",
    "PRO5000", "P800", "speculative decoding", "六层风控", "三环节拦截率", "组合层生效指标", "执行环境治理", "灰度", "作用域闭包", "状态位", "阶段边界", "容量",
    "三道闸门", "tag-weighted", "95% CI", "不劣化", "量化", "六条主线", "66.7%", "五层通路", "输入改写优化预算", "两类归因", "分列", "④ 兜底",
    "rewrite prompt delivery", "instruction adherence", "prompt routing", "pipeline integration", "决策层是否消费", "改写有效性上界", "rewrite-then-block", "state alignment",
    "十三栏", "十四栏", "十五栏", "十三臂", "十四臂", "十五臂", "十七栏", "十八栏", "十九栏", "第十九轮", "第二十轮", "热点三十九", "热点四十", "热点四十一",
    "第 19 次", "第 20 次", "第 21 次", "第 25 周", "第 26 周", "第 27 周",
    "5591", "2711", "2287", "425", "3702", "573", "853", "52 路", "26 路",
    "sync_1207.py", "verify_1207.py", "grab_1207.py", "funnel_1207.py", "verify_inst_1207.py",
    "sync_1208.py", "verify_1208.py", "grab_1208.py", "funnel_1208.py", "verify_inst_1208.py", "gen_reads_1208.py",
]
# 本轮新增口径：严重度刻度 / 局部责任格 / 决策层归属、六篇核心数字与本周工程链
TODAY_ANCHORS = [
    "危险刻在第几级", "修在哪一格", "由谁拍板", "严重度刻度", "局部责任格", "决策层归属",
    "生效性要有刻度", "第九层", "第 28 周", "第 22 次连续", "第二十一轮", "热点四十二",
    "十六栏", "第十六臂", "二十栏", "第十七维度", "第十六条", "第二十八",
    "SafeGrad", "SafeSG", "SCULPT", "TRACE", "WACV 2027", "AAAI 2027 / IAAI", "SB Intuitions", "Manulife", "Slalom", "Thoughtworks", "IAIRO",
    "1,026", "4,104", "1.7%", "65.8%", "+28.0pp", "0.055~+0.184", "0.952", "0.022", "0.653", "34.2%", "72.32%", "0.962", "40.23°",
    "19.7 / 0.2", "72.4%", "25.7~30.3", "11.3/7.0", "31.3/25.7", "82 阶梯",
    "98/98", "8/5", "62%", "15/5/7", "5/0/3", "156", "205", "82/100", "95/100", "45/33", "98/95", "18/8", "204.7", "0.015%", "411", "494",
    "38.4/22.8", "14.8/6.0", "32/37", "harm decided early but revealed late", "edited description", "When the words are not enough",
    "27.3", "0.683", "0.308", "14.3", "2.9", "1.6/0.731", "1.9/0.763", "442 s", "48–80%", "60 字符前缀", "fixed-prompt",
    "9.21%", "1.00%", "157.71", "97.50–100%", "96.95%", "1.64%", "11.10", "1.75%", "15.49%", "382/394",
    "0.4150→0.8920", "0.6498→0.8923", "178", "297", "216", "71.7%", "367 timeouts", "37 HTTP 500", "79.5%", "861→2,268→320", "0.476", "YAML", "cyclic coordinate ascent",
    "17.2 million", "0.96", "0.47", "0.60 [0.56,0.63]", "0.92", "0.409→0.486", "0.457→0.291", "0.488→0.443", "0.528→0.621", "0.74", "216 个", "488",
    "2.5s→3s", "公网图片地址", "内网 COS", "先归因、不定排期", "端到端约 14s", "50%→75%", "29.77%", "51.15%",
    "99.85%", "90.04%", "82.89%", "18.16%", "30.26%", "37.41%", "12-08", "92.93%", "35.51%", "86.84%",
    "5046", "2493", "5025", "3400", "1169", "1728", "2434", "1635", "858", "第 21 次",
    "delivery / adherence", "漏斗型级联过滤", "三桶", "假安全", "第十三类", "第十二类",
    "sync_1209.py", "verify_1209.py", "grab_1209.py", "funnel_1209.py", "verify_inst_1209.py", "gen_reads_1209.py",
]
for kw in USER_ANCHORS + TODAY_ANCHORS:
    ck(kw in rep, "主日报覆盖关键词 %s" % kw)
ck(BAD_HOST not in rep, "主日报无旧仓库死链")
for aid in IDS:
    ck(rep.count("https://arxiv.org/abs/%s" % aid) >= 1, "主日报含 arXiv 链接 %s" % aid)
ck("6 篇（T2I/T+I2I" in rep and "66.7%" in rep, "主日报收录数与 T2I 占比")
ck("两类归因" in rep or "分列" in rep, "主日报两类归因分列")

print("=== 质量门禁：死链与凭据明文 ===")
secret_rx = [re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
             re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
             re.compile(r"(?i)(?:password|passwd|access[_-]?token|api[_-]?key)\s*[:=]\s*['\"][^'\"\s]{8,}")]
papers_today = [p for a in IDS for p in glob.glob("categories/*/papers/%s_*.md" % a)]
scan_files = FACADES + [REPORT] + papers_today
scan_files += ["scripts/grab_1209.py", "scripts/funnel_1209.py",
               "scripts/verify_inst_1209.py", "scripts/gen_reads_1209.py",
               "scripts/sync_1209.py", "scripts/verify_1209.py"]
for f in scan_files:
    t = open(f, encoding="utf-8", errors="replace").read()
    ck(BAD_HOST not in t, "无旧仓库死链 %s" % f)
    ck(not any(rx.search(t) for rx in secret_rx), "无凭据明文 %s" % f)
cfg = subprocess.run(["git", "config", "--get-regexp", r"remote\..*\.url"],
                     capture_output=True, text=True).stdout
ck("@" not in cfg, ".git/config 远端 URL 无内嵌凭据")
ck("Hongqiong12/ai-security-daily" in cfg, ".git/config GitHub 远端统一")

print("=== 质量门禁：幂等复跑 ===")
before = {f: md5(f) for f in FACADES}
rerun = subprocess.run([sys.executable, "scripts/sync_1209.py"], capture_output=True, text=True)
ck(rerun.returncode == 0, "sync_1209.py 复跑 exit 0")
after = {f: md5(f) for f in FACADES}
drift = [f for f in FACADES if before[f] != after[f]]
ck(not drift, "八处门面复跑字节不变（漂移: %s）" % drift)

print("\n=== 结论 ===")
print("PASS" if not FAIL else "FAIL %d 项: %s" % (len(FAIL), FAIL))
sys.exit(1 if FAIL else 0)
