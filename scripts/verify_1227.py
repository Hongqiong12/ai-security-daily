#!/usr/bin/env python3
"""2026-12-27 一致性校验（WORKFLOW.md Step 5.2 / Step 7）。

磁盘实际 papers/*.md == 各门面文件声明值；外加六模块精读、主日报固定板块、
关键词覆盖（用户固定口径 + 本轮新增口径）、幂等复跑、死链与凭据明文扫描。
任意一项 FAIL 即 exit 1。
"""
import glob, json, re, os, sys, hashlib, subprocess

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-27"
IDS = ["2612.41004", "2612.41416", "2612.40975",
       "2612.40825", "2612.40312", "2612.41238"]
T2I_IDS, T2T_IDS = IDS[:5], IDS[5:]
FAIL = []
BAD_HOST = "/".join(["github.com", "ageisliu", "ai-security-daily"])

FACADES = [
    "README.md", "_meta.json", "selected_papers.json",
    "insights/t2i-survey.md", "insights/t2t-survey.md",
    "insights/AI_Security_Landscape_2026.md",
    "categories/t2i/benchmark/README.md", "categories/t2t/benchmark/README.md",
]
REPORT = "daily-reports/2026-12/2026-12-27_AI安全每日深度情报.md"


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
ck(counts == {"t2t": 174, "t2i": 276, "agentic": 40, "total": 490}, "五处计数 490 基线")
ck(meta["last_updated"] == TODAY, "_meta.last_updated")
ck(meta["daily_reports"]["latest"] == TODAY, "_meta.daily_reports.latest")
ck(meta["daily_reports"]["this_month_count"] == len(glob.glob("daily-reports/2026-12/*.md")),
   "_meta.this_month_count == 12 月日报文件数")
ck(meta["daily_reports"]["this_month_count"] == 22, "_meta month_count 22")
ck(meta["survey_versions"]["landscape_2026"]["version"] == "v3.45", "_meta Landscape v3.45")
ck(meta["survey_versions"]["t2i-survey"]["count"] == counts["t2i"], "_meta t2i-survey count")
ck(meta["survey_versions"]["t2t-survey"]["count"] == counts["t2t"], "_meta t2t-survey count")
ck(meta["benchmark_status"]["t2i_benchmark"]["entries"] == 119, "_meta t2i_benchmark 119")
ck(meta["benchmark_status"]["t2t_benchmark"]["entries"] == 70, "_meta t2t_benchmark 70")
ck(len(meta["today_selection"]["t2i"]) == 5 and len(meta["today_selection"]["t2t_migration"]) == 1,
   "_meta.today_selection 5 T2I + 1 迁移")
ck("留存集合证书、指令代数不变量与分量分解" in meta["today_selection"]["theme"],
   "_meta.today_selection 主题对齐")
ck(len(meta["daily_reports"]["missing_dates"]) == 12, "_meta missing_dates 保留 12 天")

readme = open("README.md", encoding="utf-8").read()
badge = re.search(r"Papers-(\d+)-green", readme)
last = re.search(r"Last-Update-(\d{4})--(\d{2})--(\d{2})-orange", readme)
ck(badge and int(badge.group(1)) == counts["total"], "README 徽章 == total")
ck(last and "-".join(last.groups()) == TODAY, "README Last-Update")
ck("基于 **490** 篇安全论文" in readme, "README 正文 490")
ck("## 🔥 今日最具业务价值论文评测 (2026-12-27)" in readme, "README 今日区块")
ck("2026-12-27_AI安全每日深度情报.md" in readme, "README 今日报告链接")
ck("留下的那批凭什么算安全、指令凭什么算生效、跨语言差距凭哪一维归因" in readme, "README 今日主题")
ck("热点五十七" in readme, "README 洞察表热点五十七")
ck(BAD_HOST not in readme, "README 无旧仓库死链")
idx = readme.split("## 📚 结构化论文库")[1]
for aid in IDS:
    ck(aid in idx, "README 索引区实际含 %s" % aid)
for mk in ("| **输出侧图审 / conformal 风险可控 operating point / 压测口径** |",
           "| **跨语言/中英混合 / per-language 校准体检 / 分量分解** |"):
    ck(mk in readme, "README 今日价值表实际含 %s" % mk)

t2i = open("insights/t2i-survey.md", encoding="utf-8").read()
t2t = open("insights/t2t-survey.md", encoding="utf-8").read()
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2i).group(1) == str(counts["t2i"]), "t2i-survey 数据基础 == t2i")
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2t).group(1) == str(counts["t2t"]), "t2t-survey 数据基础 == t2t")
ck("**更新日期**: 2026-12-27" in t2i and "**更新日期**: 2026-12-27" in t2t, "两份 Survey 更新日期")
ck("本次 Survey 更新：2026-12-27" in t2i and "本次 Survey 更新：2026-12-27" in t2t,
   "两份 Survey 本轮注记")
ck("本次 Survey 更新：2026-12-25" in t2i and "本次 Survey 更新：2026-12-25" in t2t, "两份 Survey 上一轮注记保留")


def survey_row_hits(txt, aid):
    return sum(1 for ln in txt.split("\n") if ln.startswith("| **") and aid in ln)


for aid in T2I_IDS:
    ck(survey_row_hits(t2i, aid) == 1, "t2i-survey 恰含 1 行 %s" % aid)
for aid in T2T_IDS:
    ck(survey_row_hits(t2t, aid) == 1, "t2t-survey 恰含 1 行 %s" % aid)

land = open("insights/AI_Security_Landscape_2026.md", encoding="utf-8").read()
ck(re.search(r"收录的 \*\*(\d+) 篇\*\*", land).group(1) == str(counts["total"]), "Landscape 数据来源 == total")
ck(re.search(r"累计论文数 \*\*(\d+)\*\*", land).group(1) == str(counts["total"]), "Landscape 尾部计数 == total")
ck("### T2T 论文分布（174 篇）" in land and "### T2I 论文分布（276 篇）" in land, "Landscape 分模态计数")
ck("v3.45 增量更新" in land and "热点五十七" in land, "Landscape v3.45 / 热点五十七")
ck("本次 v3.44→v3.45 更新" in land, "Landscape v3.45 更新注记")

for name, declared, mod in (("categories/t2i/benchmark/README.md", 119, "t2i"),
                            ("categories/t2t/benchmark/README.md", 70, "t2t")):
    txt = open(name, encoding="utf-8").read()
    m = re.search(r"共 \*\*(\d+)\*\* 条", txt)
    lines = [ln for ln in txt.split("\n") if ln.startswith("|")]
    header = sum(1 for ln in lines if "论文 |" in ln or "Paper |" in ln)
    sep = sum(1 for ln in lines if re.fullmatch(r"\|[-: |]+\|", ln))
    rows = len(lines) - header - sep
    ck(m and int(m.group(1)) == declared, "%s 声明 %d" % (mod, declared))
    ck(rows == declared, "%s 实际数据行 %d == 声明 %d" % (mod, rows, declared))
    ck("最后回填: 2026-12-27" in txt, "%s 回填日期" % mod)

sel = json.load(open("selected_papers.json", encoding="utf-8"))
ck(len(sel) == 264, "selected_papers 264 条")
ck(len({x["id"].split("v")[0] for x in sel}) == 264, "selected_papers ID 无重复")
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
    ck(len(glob.glob("categories/t2i/papers/%s_*.md" % aid)) == 1, "T2I 归档 %s" % aid)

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
    "第二十四层", "留存集合证书", "指令代数不变量", "分量分解", "bad-among-kept",
    "第 37 次连续", "第 41 周", "第三十六轮", "三十一栏", "第三十一臂", "三十五栏", "第三十二维度", "第三十一条",
    "第四十三", "第四十二、第四十三类污染",
    "Efficient Filtering", "VideoGEAR", "DRAFT", "TVSA", "CS-IF",
    "Clopper–Pearson", "learn-then-test", "conformal risk control", "CRC", "LTT",
    "98.1–99.5%", "−61.76%", "−31.99%", "−30.17%", "24.81–49.75%", "49.75%", "39.90%",
    "0.9509", "13.11–27.29%", "57.7–60.7%", "2,000 tuning", "5,000 calibration", "13,000 test",
    "1,080", "1,440", "36 格", "六条代数不变量", "94%", "0.713", "0.252", "6.4%", "10.8%", "44%",
    "0.65", "0.29", "Holm", "+0.118", "+0.049", "0.451", "0.485", "Gemini Omni 1.2 Flash",
    "956M", "400k", "2,300 万", "64.46", "62.66", "40.89", "61.47", "0.06 s", "+10.83", "58.09%",
    "80.5%", "66.9%", "78.1%", "97.0%", "66.4%", "84.57", "81.87", "2,212", "10.8%", "28.9%",
    "65.6%", "23.8%", "Position", "512 prompts",
    "89.58%", "41.67%", "4.17%", "8.59–35.05%", "0.34–1.37%", "91.79–92.90%", "12.33–12.67%", "98.67%",
    "76.08%", "61.58%", "64.08%", "1.00–2.20pp", "16 条", "6.00–6.17", "balanced KL", "LoRA", "MMStar",
    "651", "5,859", "230/240", "205/240", "0/240", "158/240", "153/240", "−2.1pp", "−7.9", "+3.3",
    "5 点", "108", "179/240", "195/240", "4/8", "−0.006", "2,000 次", "1% selective-error",
    "not evidence of equivalence", "adds correct answers without losing one", "88.3%", "81.2%",
    "5,977", "英文 twin", "24–56pp", "42.8pp", "20.4pp", "49%", "82%", "21%", "5,476",
    "27.9%", "52.1%", "+24.2", "+12.1", "44.8%", "90.6%", "+45.7", "+8.8", "≤23%", "90–93%",
    "17.3", "64.6%", "46.0", "48.6", "31.1", "39.0%", "q<0.001",
    "4559", "2206", "4530", "438", "644", "300", "1910", "2321", "56 路", "28 路",
    "v3.45", "490", "276", "174", "264", "119", "70", "22", "83.3%",
    "Amazon", "Together AI", "NVIDIA", "ReflectionAI", "上海人工智能实验室", "Bar-Ilan",
    "FLUX.1-dev", "FLUX.1-schnell", "SDXL Turbo", "SDXL Base", "Qwen3-VL", "LLaVA-OV2", "InternVL3.5",
    "LTX-2.5", "Qwen3-8B", "Llama-3.1-8B", "Qwen3.5-9B",
    "热点五十七", "恢复窗口", "执行环境状态一致性", "构成恒定子集",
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
scan_files = FACADES + [REPORT] + papers_today
scan_files += ["scripts/grab_1227.py", "scripts/funnel_1227.py", "scripts/verify_inst_1227.py",
               "scripts/gen_reads_1227.py", "scripts/mkreport_1227.py", "scripts/sync_1227.py", "scripts/verify_1227.py"]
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
rerun = subprocess.run([sys.executable, "scripts/sync_1227.py"], capture_output=True, text=True)
ck(rerun.returncode == 0, "sync_1227.py 复跑 exit 0")
after = {f: md5(f) for f in FACADES}
drift = [f for f in FACADES if before[f] != after[f]]
ck(not drift, "八处门面复跑字节不变（漂移: %s）" % drift)

print("\n=== 结论 ===")
print("PASS" if not FAIL else "FAIL %d 项: %s" % (len(FAIL), FAIL))
sys.exit(1 if FAIL else 0)
