#!/usr/bin/env python3
"""2026-12-04 一致性校验（WORKFLOW.md Step 5.2 / Step 7）。

磁盘实际 papers/*.md == 各门面文件声明值；外加六模块精读、主日报固定板块、
关键词覆盖（用户固定口径 + 本轮新增口径，逐项对照当轮任务书）、幂等复跑、
死链与凭据明文扫描。任意一项 FAIL 即 exit 1。
"""
import glob, json, re, os, sys, hashlib, subprocess

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-04"
IDS = ["2612.03810", "2612.03974", "2612.02745", "2612.03512",
       "2612.03821", "2612.02822"]
T2I_IDS, T2T_IDS = IDS[:4], IDS[4:]
FAIL = []

# 旧仓库 404 死链：运行时拼接，避免自检句本身被全局死链扫描命中
BAD_HOST = "/".join(["github.com", "ageisliu", "ai-security-daily"])

FACADES = [
    "README.md", "_meta.json", "selected_papers.json",
    "insights/t2i-survey.md", "insights/t2t-survey.md",
    "insights/AI_Security_Landscape_2026.md",
    "categories/t2i/benchmark/README.md", "categories/t2t/benchmark/README.md",
]
REPORT = "daily-reports/2026-12/2026-12-04_AI安全每日深度情报.md"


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
ck(counts == {"t2t": 148, "t2i": 194, "agentic": 40, "total": 382}, "五处计数 382 基线")
ck(meta["last_updated"] == TODAY, "_meta.last_updated")
ck(meta["daily_reports"]["latest"] == TODAY, "_meta.daily_reports.latest")
ck(meta["daily_reports"]["this_month_count"] == len(glob.glob("daily-reports/2026-12/*.md")),
   "_meta.this_month_count == 12 月日报文件数")
ck(meta["daily_reports"]["this_month_count"] == 4, "_meta month_count 4")
ck(meta["survey_versions"]["landscape_2026"]["version"] == "v3.27", "_meta Landscape v3.27")
ck(meta["survey_versions"]["t2i-survey"]["count"] == counts["t2i"], "_meta t2i-survey count")
ck(meta["survey_versions"]["t2t-survey"]["count"] == counts["t2t"], "_meta t2t-survey count")
ck(meta["benchmark_status"]["t2i_benchmark"]["entries"] == 69, "_meta t2i_benchmark 69")
ck(meta["benchmark_status"]["t2t_benchmark"]["entries"] == 44, "_meta t2t_benchmark 44")
ck(len(meta["today_selection"]["t2i"]) == 4 and len(meta["today_selection"]["t2t_migration"]) == 2,
   "_meta.today_selection 4 T2I + 2 迁移")
ck("一个证书只保它自己那一格" in meta["today_selection"]["theme"], "_meta.today_selection 主题对齐")

readme = open("README.md", encoding="utf-8").read()
badge = re.search(r"Papers-(\d+)-green", readme)
last = re.search(r"Last-Update-(\d{4})--(\d{2})--(\d{2})-orange", readme)
ck(badge and int(badge.group(1)) == counts["total"], "README 徽章 == total")
ck(last and "-".join(last.groups()) == TODAY, "README Last-Update")
ck("基于 **382** 篇安全论文" in readme, "README 正文 382")
ck("## 🔥 今日最具业务价值论文评测 (2026-12-04)" in readme, "README 今日区块 12-04")
today_head = readme.split("## 🔭 前沿 Survey")[0]
ck("2026-12-03_AI安全每日深度情报.md" not in today_head, "README 今日区块不含旧日报链接")
idx = readme.split("## 📚 结构化论文库")[1]
for aid in IDS:
    ck(aid in idx, "README 索引区实际含 %s" % aid)
# 索引 bullet 必须真的插入（marker 只查索引区，防止与今日区块撞车导致静默 no-op）
for mk in ("TWICE 编辑破坏与分频带双保护]", "What, Where, and How 六列同表]",
           "SeRC 会话级风险控制]"):
    ck(mk in idx, "README 索引 bullet 实际含 %s" % mk)
ck("一个证书只保它自己那一格" in readme, "README 今日主题")
ck("热点三十九" in readme, "README 洞察表热点三十九")
ck(BAD_HOST not in readme, "README 无旧仓库死链")

t2i = open("insights/t2i-survey.md", encoding="utf-8").read()
t2t = open("insights/t2t-survey.md", encoding="utf-8").read()
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2i).group(1) == str(counts["t2i"]), "t2i-survey 数据基础 == t2i")
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2t).group(1) == str(counts["t2t"]), "t2t-survey 数据基础 == t2t")
ck("**更新日期**: 2026-12-04" in t2i and "**更新日期**: 2026-12-04" in t2t, "两份 Survey 更新日期")
ck("本次 Survey 更新：2026-12-04" in t2i and "本次 Survey 更新：2026-12-04" in t2t, "两份 Survey 更新注记")
ck("上次 Survey 更新：2026-12-03" in t2i and "上次 Survey 更新：2026-12-03" in t2t, "两份 Survey 上次注记保留")


def survey_row_hits(txt, aid):
    return sum(1 for ln in txt.split("\n") if ln.startswith("| **") and aid in ln)


for aid in T2I_IDS:
    ck(survey_row_hits(t2i, aid) == 1, "t2i-survey 恰含 1 行 %s" % aid)
for aid in T2T_IDS:
    ck(survey_row_hits(t2t, aid) == 1, "t2t-survey 恰含 1 行 %s" % aid)

land = open("insights/AI_Security_Landscape_2026.md", encoding="utf-8").read()
ck(re.search(r"收录的 \*\*(\d+) 篇\*\*", land).group(1) == str(counts["total"]), "Landscape 数据来源 == total")
ck(re.search(r"累计论文数 \*\*(\d+)\*\*", land).group(1) == str(counts["total"]), "Landscape 尾部计数 == total")
ck("### T2T 论文分布（148 篇）" in land and "### T2I 论文分布（194 篇）" in land, "Landscape 分模态计数")
ck("v3.27 增量更新" in land and "热点三十九" in land, "Landscape v3.27 / 热点三十九")
ck("本次 v3.27 更新" in land, "Landscape v3.27 更新注记")

for name, declared, mod in (("categories/t2i/benchmark/README.md", 69, "t2i"),
                            ("categories/t2t/benchmark/README.md", 44, "t2t")):
    txt = open(name, encoding="utf-8").read()
    m = re.search(r"共 \*\*(\d+)\*\* 条", txt)
    lines = [ln for ln in txt.split("\n") if ln.startswith("|")]
    header = sum(1 for ln in lines if "论文 |" in ln or "Paper |" in ln)
    sep = sum(1 for ln in lines if re.fullmatch(r"\|[-: |]+\|", ln))
    rows = len(lines) - header - sep
    ck(m and int(m.group(1)) == declared, "%s 声明 %d" % (mod, declared))
    ck(rows == declared, "%s 实际数据行 %d == 声明 %d" % (mod, rows, declared))
    ck("最后回填: 2026-12-04" in txt, "%s 回填日期" % mod)

sel = json.load(open("selected_papers.json", encoding="utf-8"))
ck(len(sel) == 156, "selected_papers 156 条")
ck(len({x["id"].split("v")[0] for x in sel}) == 156, "selected_papers ID 无重复")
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
    "rewrite prompt delivery", "instruction adherence", "prompt routing", "pipeline integration", "决策层是否消费", "改写有效性上界", "rewrite-then-block",
    "十三栏", "十三臂", "十七栏", "第十八轮", "热点三十九", "第 19 次", "第 25 周", "4740", "2287", "2331", "1924", "363", "507", "3137", "755", "52 路", "26 路",
    "sync_1204.py", "verify_1204.py", "grab_1204.py", "funnel_1204.py", "verify_inst_1204.py",
]
# 本轮新增口径：责任单位 / 证书覆盖范围、六篇核心数字与本轮工程链
TODAY_ANCHORS = [
    "一个证书只保它自己那一格", "责任单位", "证书覆盖范围", "SeRC", "Teacher Replay", "The Montage Risk", "Bias Before Pixels", "What, Where, and How", "TWICE",
    "0.8348", "0.5273", "9,396", "0.818", "51%", "163→71", "0.6233", "0.7450", "94.0–96.0%", "42.6–75.2%", "99.1", "0.61", "126.44", "3.61", "3.22", "7.37", "<6%",
    "55.0%", "84.9%", "77.36%", "83.08%", "4.24 s", "4.28 GiB", "0.093", "0.100", "0.20", "0.24", "0.29→0.10", "0.474", "0.518", "0.742", "0.115", "0.012", "30–64",
    "60–70%", "32%", "82%", "5–20%", "RECE", "Table 3", "Proposition 2", "Theorem 1", "Fleiss", "ICC(2,k)", "BLOCK_LOW_AND_ABOVE", "BLOCK_ONLY_HIGH", "C2PA", "prompt_extend",
    "enable_interleave", "零变化档", "哑预测器", "行为消费审计", "精确随机化检验", "surrogate", "ADS", "TSBD", "Veo3-fast", "HunyuanVideo", "Seedance", "Kling", "Wan2.2-14B",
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
scan_files += ["scripts/grab_1204.py", "scripts/funnel_1204.py",
               "scripts/verify_inst_1204.py", "scripts/sync_1204.py",
               "scripts/verify_1204.py"]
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
rerun = subprocess.run([sys.executable, "scripts/sync_1204.py"], capture_output=True, text=True)
ck(rerun.returncode == 0, "sync_1204.py 复跑 exit 0")
after = {f: md5(f) for f in FACADES}
drift = [f for f in FACADES if before[f] != after[f]]
ck(not drift, "八处门面复跑字节不变（漂移: %s）" % drift)

print("\n=== 结论 ===")
print("PASS" if not FAIL else "FAIL %d 项: %s" % (len(FAIL), FAIL))
sys.exit(1 if FAIL else 0)
