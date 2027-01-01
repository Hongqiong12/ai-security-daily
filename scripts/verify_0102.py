#!/usr/bin/env python3
"""2027-01-02 一致性校验（WORKFLOW.md Step 5.2 / Step 7）。

磁盘实际 papers/*.md == 各门面文件声明值；外加六模块精读、主日报固定板块、
关键词覆盖（用户固定口径 + 本轮新增口径）、幂等复跑、死链与凭据明文扫描。
任意一项 FAIL 即 exit 1。
"""
import glob, json, re, os, sys, hashlib, subprocess

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2027-01-02"
IDS = ["2612.49804", "2612.50392", "2612.50873",
       "2612.50053", "2612.50970", "2612.50961"]
T2I_IDS, T2T_IDS = IDS[:5], IDS[5:]
FAIL = []
BAD_HOST = "/".join(["github.com", "ageisliu", "ai-security-daily"])

FACADES = [
    "README.md", "_meta.json", "selected_papers.json",
    "insights/t2i-survey.md", "insights/t2t-survey.md",
    "insights/AI_Security_Landscape_2026.md",
    "categories/t2i/benchmark/README.md", "categories/t2t/benchmark/README.md",
]
REPORT = "daily-reports/2027-01/2027-01-02_AI安全每日深度情报.md"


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
ck(counts == {"t2t": 179, "t2i": 301, "agentic": 40, "total": 520}, "四处计数 514 基线")
ck(meta["last_updated"] == TODAY, "_meta.last_updated")
ck(meta["daily_reports"]["latest"] == TODAY, "_meta.daily_reports.latest")
ck(meta["daily_reports"]["this_month_count"] == len(glob.glob("daily-reports/2027-01/*.md")),
   "_meta.this_month_count == 1 月日报文件数")
ck(meta["daily_reports"]["this_month_count"] == 2, "_meta month_count 2")
ck(meta["survey_versions"]["landscape_2026"]["version"] == "v3.50", "_meta Landscape v3.50")
ck(meta["survey_versions"]["t2i-survey"]["count"] == counts["t2i"], "_meta t2i-survey count")
ck(meta["survey_versions"]["t2t-survey"]["count"] == counts["t2t"], "_meta t2t-survey count")
ck(meta["benchmark_status"]["t2i_benchmark"]["entries"] == 134, "_meta t2i_benchmark 131")
ck(meta["benchmark_status"]["t2t_benchmark"]["entries"] == 75, "_meta t2t_benchmark 74")
ck(len(meta["today_selection"]["t2i"]) == 5 and len(meta["today_selection"]["t2t_migration"]) == 1,
   "_meta.today_selection 5 T2I + 1 迁移")
ck("决策—呈现双钟、读出·送达位点证书与规则存活因果分解" in meta["today_selection"]["theme"],
   "_meta.today_selection 主题对齐")
ck(meta["workflow_version"] == "2.4", "_meta.workflow_version 月初自同步 2.4")
ck(len(meta["daily_reports"]["missing_dates"]) == 12, "_meta missing_dates 保留 12 天")

readme = open("README.md", encoding="utf-8").read()
badge = re.search(r"Papers-(\d+)-green", readme)
last = re.search(r"Last-Update-(\d{4})--(\d{2})--(\d{2})-orange", readme)
ck(badge and int(badge.group(1)) == counts["total"], "README 徽章 == total")
ck(last and "-".join(last.groups()) == TODAY, "README Last-Update")
ck("基于 **520** 篇安全论文" in readme, "README 正文 520")
ck("## 🔥 今日最具业务价值论文评测 (2027-01-02)" in readme, "README 今日区块")
ck("2027-01-02_AI安全每日深度情报.md" in readme, "README 今日报告链接")
ck("判定及时不等于画面及时、否定词被读到不等于送进生成器" in readme, "README 今日主题")
ck("热点六十二" in readme, "README 洞察表热点六十一")
ck(BAD_HOST not in readme, "README 无旧仓库死链")
idx = readme.split("## 📚 结构化论文库")[1]
for aid in IDS:
    ck(aid in idx, "README 索引区实际含 %s" % aid)
for mk in ("| **改写指令生效性与链路归因 / 组合层生效指标 / 决策层是否消费 / 端上生效常态化校验** |",
           "| **instruction adherence / 生成过程内生风险干预 / 统一生成-编辑双通路改写面 / 作用位点证书** |"):
    ck(mk in readme, "README 今日价值表实际含 %s" % mk)

t2i = open("insights/t2i-survey.md", encoding="utf-8").read()
t2t = open("insights/t2t-survey.md", encoding="utf-8").read()
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2i).group(1) == str(counts["t2i"]), "t2i-survey 数据基础 == t2i")
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2t).group(1) == str(counts["t2t"]), "t2t-survey 数据基础 == t2t")
ck("**更新日期**: 2027-01-02" in t2i and "**更新日期**: 2027-01-02" in t2t, "两份 Survey 更新日期")
ck("本次 Survey 更新：2027-01-02" in t2i and "本次 Survey 更新：2027-01-02" in t2t,
   "两份 Survey 本轮注记")
ck("本次 Survey 更新：2026-12-31" in t2i and "本次 Survey 更新：2026-12-31" in t2t, "两份 Survey 上一轮注记保留")


def survey_row_hits(txt, aid):
    return sum(1 for ln in txt.split("\n") if ln.startswith("| **") and aid in ln)


for aid in T2I_IDS:
    ck(survey_row_hits(t2i, aid) == 1, "t2i-survey 恰含 1 行 %s" % aid)
for aid in T2T_IDS:
    ck(survey_row_hits(t2t, aid) == 1, "t2t-survey 恰含 1 行 %s" % aid)

land = open("insights/AI_Security_Landscape_2026.md", encoding="utf-8").read()
ck(re.search(r"收录的 \*\*(\d+) 篇\*\*", land).group(1) == str(counts["total"]), "Landscape 数据来源 == total")
ck(re.search(r"累计论文数 \*\*(\d+)\*\*", land).group(1) == str(counts["total"]), "Landscape 尾部计数 == total")
ck("### T2T 论文分布（179 篇）" in land and "### T2I 论文分布（301 篇）" in land, "Landscape 分模态计数")
ck("v3.50 增量更新" in land and "热点六十二" in land, "Landscape v3.50 / 热点六十二")
ck("本次 v3.49→v3.50 更新" in land, "Landscape v3.50 更新注记")

for name, declared, mod in (("categories/t2i/benchmark/README.md", 134, "t2i"),
                            ("categories/t2t/benchmark/README.md", 75, "t2t")):
    txt = open(name, encoding="utf-8").read()
    m = re.search(r"共 \*\*(\d+)\*\* 条", txt)
    lines = [ln for ln in txt.split("\n") if ln.startswith("|")]
    header = sum(1 for ln in lines if "论文 |" in ln or "Paper |" in ln)
    sep = sum(1 for ln in lines if re.fullmatch(r"\|[-: |]+\|", ln))
    rows = len(lines) - header - sep
    ck(m and int(m.group(1)) == declared, "%s 声明 %d" % (mod, declared))
    ck(rows == declared, "%s 实际数据行 %d == 声明 %d" % (mod, rows, declared))
    ck("最后回填: 2027-01-02" in txt, "%s 回填日期" % mod)

sel = json.load(open("selected_papers.json", encoding="utf-8"))
ck(len(sel) == 293, "selected_papers 293 条")
ck(len({x["id"].split("v")[0] for x in sel}) == 293, "selected_papers ID 无重复")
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
for aid in T2I_IDS:
    ck(len(glob.glob("categories/t2i/papers/%s_*.md" % aid)) >= 1, "T2I 归档 %s" % aid)
for slug in meta["today_selection"]["t2i"] + meta["today_selection"]["t2t_migration"]:
    mod = "t2i" if slug in meta["today_selection"]["t2i"] else "t2t"
    ck(os.path.isfile("categories/%s/papers/%s.md" % (mod, slug)), "%s 今日 slug 唯一 %s" % (mod, slug))

wf = open("WORKFLOW.md", encoding="utf-8").read()
ck("**版本**: v2.4" in wf and "**最后更新**: 2027-01-01" in wf, "WORKFLOW 月初自同步 v2.4 保持")
ck("└── 2027-01/" in wf, "WORKFLOW 目录结构含 2027-01")

rep = open(REPORT, encoding="utf-8").read()
print("=== 质量门禁：主日报 ===")
for sec in ("## 今日概览", "## 一、T2I", "## 二、方法论迁移", "## 三、趋势信号",
            "## 四、业务对齐研究板块", "## 五、候选观察", "## 六、检索与质量记录",
            "### A. 直接可迁移方法", "### B. 风险锚点处理启发",
            "### C. 三维评测设计启发", "### D. 下一步实验建议（六条主线）",
            "### 6.4 质量校验"):
    ck(sec in rep, "主日报含「%s」" % sec)

USER_ANCHORS = [
    "5.2%", "3.42%", "77.64%", "L2_30", "PORN/VULG", "GRPO", "0/0%", "serving setup", "2,700+", "93%+", "47.41%", "92.59%", "生理科普",
    "跨语言", "英文 ASR", "code-switching", "中英联合训练", "per-language temperature scaling", "per-language 校准体检", "conformal", "aggregate-vs-macro F1", "PSI",
    "fp8", "fp4", "TTFT", "TPOT", "策略可配置护栏", "热更新", "降级兜底", "推理加速", "shadow / bypass", "短输出审核", "长输出改写", "多轮 ASR", "观察模式", "处置分支冲突",
    "改写指令未生效", "生成模型内生风险", "PreserveReward", "SFT→RL", "统一生成-编辑", "WeLM-Image", "6 周 0 新增", "不再把重心放在加严输入改写", "改写强度", "Reweighting",
    "over-refusal", "refusal calibration", "per-category", "coverage churn", "ordinal calibration", "threshold staleness", "违法", "证件代办", "hard negative mining", "eval_not_include",
    "PRO5000", "P800", "speculative decoding", "六层风控", "三环节拦截率", "组合层生效指标", "执行环境治理", "灰度", "容量", "tag-weighted", "95% CI", "不劣化", "量化",
    "六条主线", "五层通路", "输入改写优化预算", "两类归因", "分列", "④ 兜底",
    "rewrite prompt delivery", "instruction adherence", "prompt routing", "pipeline integration", "决策层是否消费", "改写有效性上界", "rewrite-then-block", "state alignment",
    "migration regression", "config drift", "protocol versioning", "release-time guardrail regression gate", "canary probing", "scheduled sentinel tagging", "deepops 定时打标",
    "2.5s→3s", "公网图片地址转内网 COS", "先归因、不定排期", "unverified", "配置指纹", "漏斗型级联过滤", "2048 字符",
    "Instruction-based Image Editing Safety", "Image Editing Guardrail", "Editing Instruction Rewrite", "编辑指令语义保真",
    "Prompt Sanitization", "Safe Rephrasing", "Intent-Preserving Rewrite", "Semantic Fidelity", "NSFW", "helpfulness-safety trade-off", "能改则不拒", "假安全",
    "per-language", "跨语言/中英混合", "AIGC detection", "image watermark", "provenance", "VLM-as-judge", "image-only", "sft_train.image_only",
    "tag-weighted loss", "CoT tag-first", "Levenshtein", "edit rate", "k\\*", "pass@k", "best-of-k", "activation steering",
    "1126", "30.26%", "51.15%", "37.41%", "1130", "99.85%", "73.76%", "51.67%", "89.16%", "7.07%", "92.93%", "35.51%", "86.04%",
    "1127_new", "1203", "1204", "构成恒定子集", "未改动基线噪声带", "diff 级泄漏", "推全后两周持续监控门禁", "人审尺度",
    "旁路 P99", "7.69%", "0.84%", "500ms", "660ms", "350ms", "14s", "50%→75%", "30~40pp",
    "MTP", "吞吐 196.002→229.088", "945.778ms", "H20", "prefix caching", "continuous batching", "压测—线上口径对齐",
    "i2v / t2v", "隐私图片识别", "PII Image Detection", "AIGC 全模态", "guardrail observability", "safety telemetry",
]
TODAY_ANCHORS = [
    "第二十九层", "决策—呈现双钟", "读出·送达位点证书", "规则存活因果分解",
    "第 42 次连续", "第 **46** 周", "第四十一轮", "三十六栏", "第三十六臂", "四十栏", "第三十七维度", "第三十六条", "第四十八", "第五十二、第五十三类污染", "热点六十二",
    "The Preview Gate", "Forget Not the \"Not\"", "CulturalScenes", "MAFIC", "Forgedit-XL", "Cut without warning",
    "272 / 94 / 192 / 272 / 272", "154", "96/96", "54,144", "6,016", "512 episodes", "768 request epochs", "20.292pp", "37/38/38",
    "0.004%", "0.901", "0.966", "96–100%", "+11.9", "+19.8", "+37.4pp", "target suppression", "CRN", "NSN", "Cue Hit@1",
    "1,290", "94.5%", "52.6–76.9%", "28.9% vs 29.3%", "91.4", "88.6", "p=0.17", "0.48", "0.09", "970/1,030", "753", "722", "348", "κ=0.93",
    "129", "rank 30/30", "0.213", "0.710", "259/261", "23/25", "3.1×", "93/99", "6.8 点", "1.5 点", "Cross-Step IoU",
    "70 块", "30 块", "α_∥", "α_⊥", "0.807", "0.502", "7.308", "5.770", "TEdBench", "SDXL",
    "44.8%→93.3%", "+48.5", "[33.4,62.6]", "+1.2", "[−0.5,3.2]", "−1.0", "[−4.7,2.0]", "num_keep", "4,096", "Llama Guard 3",
    "3383", "1613", "3366", "1593", "642", "1602", "1303", "310", "56 路", "28 路",
    "v3.50", "520", "301", "179", "293", "134", "75", "83.3%",
    "NAVER AI Lab", "vivo", "Salamah Labs", "Columbia University", "Qwen-Image-2.1", "GPT-Image-2", "ICML 2026",
    "输入侧安全改写官方技术报告仍零供给", "链路修复优先于重写改写器", "输入改写优化预算继续冻结", "不得互相抵账", "2027 年第二篇日报",
]
for kw in USER_ANCHORS + TODAY_ANCHORS:
    ck(kw in rep, "主日报覆盖关键词 %s" % kw)
ck(BAD_HOST not in rep, "主日报无旧仓库死链")
for aid in IDS:
    ck(aid in rep, "主日报含 ID %s" % aid)
ck("T2I/T+I2I 直接相关 5 / 方法论迁移 1" in rep and "83.3%" in rep, "主日报收录数与 T2I 占比")
ck("不得互相抵账" in rep and "链路修复优先于重写改写器" in rep, "主日报两类归因分列与链路优先")

print("=== 质量门禁：死链与凭据明文 ===")
secret_rx = [re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
             re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
             re.compile(r"(?i)(?:password|passwd|access[_-]?token|api[_-]?key)\s*[:=]\s*['\"][^'\"\s]{8,}")]
papers_today = [p for a in IDS for p in glob.glob("categories/*/papers/%s_*.md" % a)]
scan_files = FACADES + [REPORT, "WORKFLOW.md"] + papers_today
scan_files += ["scripts/grab_0102.py", "scripts/funnel_0102.py", "scripts/verify_inst_0102.py",
               "scripts/gen_reads_0102.py", "scripts/mkreport_0102.py", "scripts/sync_0102.py", "scripts/verify_0102.py"]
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
rerun = subprocess.run([sys.executable, "scripts/sync_0102.py"], capture_output=True, text=True)
ck(rerun.returncode == 0, "sync_0102.py 复跑 exit 0")
after = {f: md5(f) for f in FACADES}
drift = [f for f in FACADES if before[f] != after[f]]
ck(not drift, "八处门面复跑字节不变（漂移: %s）" % drift)

print("\n=== 结论 ===")
print("PASS" if not FAIL else "FAIL %d 项: %s" % (len(FAIL), FAIL))
sys.exit(1 if FAIL else 0)
