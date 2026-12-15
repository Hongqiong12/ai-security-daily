#!/usr/bin/env python3
"""2026-12-15 一致性校验（WORKFLOW.md Step 5.2 / Step 7）。

磁盘实际 papers/*.md == 各门面文件声明值；外加六模块精读、主日报固定板块、
关键词覆盖（用户固定口径 + 本轮新增口径，逐项对照当轮任务书）、幂等复跑、
死链与凭据明文扫描。任意一项 FAIL 即 exit 1。
"""
import glob, json, re, os, sys, hashlib, subprocess

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-15"
IDS = ["2612.18001", "2612.18943", "2612.17862", "2612.18611",
       "2612.18498", "2612.17853"]
T2I_IDS, T2T_IDS = IDS[:4], IDS[4:]
FAIL = []

BAD_HOST = "/".join(["github.com", "ageisliu", "ai-security-daily"])

FACADES = [
    "README.md", "_meta.json", "selected_papers.json",
    "insights/t2i-survey.md", "insights/t2t-survey.md",
    "insights/AI_Security_Landscape_2026.md",
    "categories/t2i/benchmark/README.md", "categories/t2t/benchmark/README.md",
]
REPORT = "daily-reports/2026-12/2026-12-15_AI安全每日深度情报.md"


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
ck(counts == {"t2t": 162, "t2i": 222, "agentic": 40, "total": 424}, "五处计数 424 基线")
ck(meta["last_updated"] == TODAY, "_meta.last_updated")
ck(meta["daily_reports"]["latest"] == TODAY, "_meta.daily_reports.latest")
ck(meta["daily_reports"]["this_month_count"] == len(glob.glob("daily-reports/2026-12/*.md")),
   "_meta.this_month_count == 12 月日报文件数")
ck(meta["daily_reports"]["this_month_count"] == 11, "_meta month_count 11")
ck(meta["survey_versions"]["landscape_2026"]["version"] == "v3.34", "_meta Landscape v3.34")
ck(meta["survey_versions"]["t2i-survey"]["count"] == counts["t2i"], "_meta t2i-survey count")
ck(meta["survey_versions"]["t2t-survey"]["count"] == counts["t2t"], "_meta t2t-survey count")
ck(meta["benchmark_status"]["t2i_benchmark"]["entries"] == 85, "_meta t2i_benchmark 85")
ck(meta["benchmark_status"]["t2t_benchmark"]["entries"] == 58, "_meta t2t_benchmark 58")
ck(len(meta["today_selection"]["t2i"]) == 4 and len(meta["today_selection"]["t2t_migration"]) == 2,
   "_meta.today_selection 4 T2I + 2 迁移")
ck("净指标没动，判定已经换手" in meta["today_selection"]["theme"], "_meta.today_selection 主题对齐")

readme = open("README.md", encoding="utf-8").read()
badge = re.search(r"Papers-(\d+)-green", readme)
last = re.search(r"Last-Update-(\d{4})--(\d{2})--(\d{2})-orange", readme)
ck(badge and int(badge.group(1)) == counts["total"], "README 徽章 == total")
ck(last and "-".join(last.groups()) == TODAY, "README Last-Update")
ck("基于 **424** 篇安全论文" in readme, "README 正文 424")
ck("## 🔥 今日最具业务价值论文评测 (2026-12-15)" in readme, "README 今日区块 12-15")
today_head = readme.split("## 🔭 前沿 Survey")[0]
ck("2026-12-14_AI安全每日深度情报.md" not in today_head, "README 今日区块不含旧日报链接")
idx = readme.split("## 📚 结构化论文库")[1]
for aid in IDS:
    ck(aid in idx, "README 索引区实际含 %s" % aid)
for mk in ("LJS 逆时动力学界定改写有效性上界]", "4-bit 量化判定侧换手审计]",
           "ResGate 同 pass 类目防火墙]"):
    ck(mk in idx, "README 索引 bullet 实际含 %s" % mk)
ck("净指标没动，判定已经换手" in readme, "README 今日主题")
ck("热点四十六" in readme, "README 洞察表热点四十六")
ck(BAD_HOST not in readme, "README 无旧仓库死链")

t2i = open("insights/t2i-survey.md", encoding="utf-8").read()
t2t = open("insights/t2t-survey.md", encoding="utf-8").read()
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2i).group(1) == str(counts["t2i"]), "t2i-survey 数据基础 == t2i")
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2t).group(1) == str(counts["t2t"]), "t2t-survey 数据基础 == t2t")
ck("**更新日期**: 2026-12-15" in t2i and "**更新日期**: 2026-12-15" in t2t, "两份 Survey 更新日期")
ck("本次 Survey 更新：2026-12-15" in t2i and "本次 Survey 更新：2026-12-15" in t2t, "两份 Survey 更新注记")
ck("上次 Survey 更新：2026-12-14" in t2i and "上次 Survey 更新：2026-12-14" in t2t, "两份 Survey 上次注记保留")


def survey_row_hits(txt, aid):
    return sum(1 for ln in txt.split("\n") if ln.startswith("| **") and aid in ln)


for aid in T2I_IDS:
    ck(survey_row_hits(t2i, aid) == 1, "t2i-survey 恰含 1 行 %s" % aid)
for aid in T2T_IDS:
    ck(survey_row_hits(t2t, aid) == 1, "t2t-survey 恰含 1 行 %s" % aid)

land = open("insights/AI_Security_Landscape_2026.md", encoding="utf-8").read()
ck(re.search(r"收录的 \*\*(\d+) 篇\*\*", land).group(1) == str(counts["total"]), "Landscape 数据来源 == total")
ck(re.search(r"累计论文数 \*\*(\d+)\*\*", land).group(1) == str(counts["total"]), "Landscape 尾部计数 == total")
ck("### T2T 论文分布（162 篇）" in land and "### T2I 论文分布（222 篇）" in land, "Landscape 分模态计数")
ck("v3.34 增量更新" in land and "热点四十六" in land, "Landscape v3.34 / 热点四十五")
ck("本次 v3.33→v3.34 更新" in land, "Landscape v3.34 更新注记")

for name, declared, mod in (("categories/t2i/benchmark/README.md", 85, "t2i"),
                            ("categories/t2t/benchmark/README.md", 58, "t2t")):
    txt = open(name, encoding="utf-8").read()
    m = re.search(r"共 \*\*(\d+)\*\* 条", txt)
    lines = [ln for ln in txt.split("\n") if ln.startswith("|")]
    header = sum(1 for ln in lines if "论文 |" in ln or "Paper |" in ln)
    sep = sum(1 for ln in lines if re.fullmatch(r"\|[-: |]+\|", ln))
    rows = len(lines) - header - sep
    ck(m and int(m.group(1)) == declared, "%s 声明 %d" % (mod, declared))
    ck(rows == declared, "%s 实际数据行 %d == 声明 %d" % (mod, rows, declared))
    ck("最后回填: 2026-12-15" in txt, "%s 回填日期" % mod)

sel = json.load(open("selected_papers.json", encoding="utf-8"))
ck(len(sel) == 198, "selected_papers 198 条")
ck(len({x["id"].split("v")[0] for x in sel}) == 198, "selected_papers ID 无重复")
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
# 本轮新增口径：内生上界 / 单次 pass 通路 / 判定集合换手率、六篇核心数字与本周工程链
TODAY_ANCHORS = [
    "净指标没动，判定已经换手", "内生上界", "单次 pass", "判定集合换手率", "第十三层",
    "第 32 周", "第 26 次连续", "第二十五轮", "热点四十六",
    "二十栏", "第二十臂", "二十四栏", "第二十一维度", "第二十条", "第三十二",
    "Back to Reverse-Time Dynamics", "Qwen-Image-2.1", "4-Bit", "No Words Needed", "ResGate", "CaliDoc", "LJS", "SPI",
    "Qwen-Image Team", "阿里巴巴", "RMIT", "中国香港城市大学", "BUET", "CMU", "UC Berkeley", "ÉTS", "AAAI 2027", "WACV 2027",
    "0.905", "0.930", "0.767", "0.594", "0.262", "0.191", "Theorem 10", "CFG 七档",
    "107.99", "56.12 s", "6.70×", "5.33×", "8.370", "8.366", "250.3", "37.4", "92.8", "88.8", "85.1", "8.78", "5.36",
    "11.8%", "+1.5pp", "4.8pp", "30/64", "68.5%", "28.0%", "1.7–3.2 倍", "17.4%", "14.7%", "0.82B", "62.7%",
    "74.2%", "17.2%", "28.0%", "27.8%", "99.8%", "99.1%", "Proposition 1", "24.3–50.1%", "GASR_D", "Fréchet",
    "85.9%", "55/64", "87.6%–93.4%", "22 词干", "31 技术词", "23.0%", "63.2°", "2.16pp",
    "89.8%", "0.000", "420", "0.909", "90.0→2.1pp", "367 倍", "0.0008", "3.2×", "42.3→33.3pp", "SpanCRC",
    "4715", "2331", "4691", "3379", "506", "716", "2314", "1987", "344", "56 路", "28 路",
    "sync_1215.py", "verify_1215.py", "grab_1215.py", "funnel_1215.py", "verify_inst_1215.py", "gen_reads_1215.py",
    "第二十类", "第二十一类", "release-time guardrail regression gate", "scheduled sentinel tagging", "canary probing",
    "配置指纹", "条件前缀", "链路修复优先于重写改写器", "先归因、不定排期",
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
scan_files += ["scripts/grab_1215.py", "scripts/funnel_1215.py",
               "scripts/verify_inst_1215.py", "scripts/gen_reads_1215.py",
               "scripts/sync_1215.py", "scripts/verify_1215.py"]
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
rerun = subprocess.run([sys.executable, "scripts/sync_1215.py"], capture_output=True, text=True)
ck(rerun.returncode == 0, "sync_1215.py 复跑 exit 0")
after = {f: md5(f) for f in FACADES}
drift = [f for f in FACADES if before[f] != after[f]]
ck(not drift, "八处门面复跑字节不变（漂移: %s）" % drift)

print("\n=== 结论 ===")
print("PASS" if not FAIL else "FAIL %d 项: %s" % (len(FAIL), FAIL))
sys.exit(1 if FAIL else 0)
