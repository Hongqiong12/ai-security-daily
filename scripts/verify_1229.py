#!/usr/bin/env python3
"""2026-12-27 一致性校验（WORKFLOW.md Step 5.2 / Step 7）。

磁盘实际 papers/*.md == 各门面文件声明值；外加六模块精读、主日报固定板块、
关键词覆盖（用户固定口径 + 本轮新增口径）、幂等复跑、死链与凭据明文扫描。
任意一项 FAIL 即 exit 1。
"""
import glob, json, re, os, sys, hashlib, subprocess

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-29"
IDS = ["2612.32299", "2612.37181", "2612.33333",
       "2612.34588", "2612.31920", "2612.40172"]
T2I_IDS, T2T_IDS = IDS[:5], IDS[5:]
FAIL = []
BAD_HOST = "/".join(["github.com", "ageisliu", "ai-security-daily"])

FACADES = [
    "README.md", "_meta.json", "selected_papers.json",
    "insights/t2i-survey.md", "insights/t2t-survey.md",
    "insights/AI_Security_Landscape_2026.md",
    "categories/t2i/benchmark/README.md", "categories/t2t/benchmark/README.md",
]
REPORT = "daily-reports/2026-12/2026-12-29_AI安全每日深度情报.md"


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
ck(counts == {"t2t": 175, "t2i": 281, "agentic": 40, "total": 496}, "五处计数 496 基线")
ck(meta["last_updated"] == TODAY, "_meta.last_updated")
ck(meta["daily_reports"]["latest"] == TODAY, "_meta.daily_reports.latest")
ck(meta["daily_reports"]["this_month_count"] == len(glob.glob("daily-reports/2026-12/*.md")),
   "_meta.this_month_count == 12 月日报文件数")
ck(meta["daily_reports"]["this_month_count"] == 23, "_meta month_count 23")
ck(meta["survey_versions"]["landscape_2026"]["version"] == "v3.46", "_meta Landscape v3.46")
ck(meta["survey_versions"]["t2i-survey"]["count"] == counts["t2i"], "_meta t2i-survey count")
ck(meta["survey_versions"]["t2t-survey"]["count"] == counts["t2t"], "_meta t2t-survey count")
ck(meta["benchmark_status"]["t2i_benchmark"]["entries"] == 122, "_meta t2i_benchmark 122")
ck(meta["benchmark_status"]["t2t_benchmark"]["entries"] == 71, "_meta t2t_benchmark 71")
ck(len(meta["today_selection"]["t2i"]) == 5 and len(meta["today_selection"]["t2t_migration"]) == 1,
   "_meta.today_selection 5 T2I + 1 迁移")
ck("归档分数台账、服务侧逐格作用域与分层尾统计" in meta["today_selection"]["theme"],
   "_meta.today_selection 主题对齐")
ck(len(meta["daily_reports"]["missing_dates"]) == 12, "_meta missing_dates 保留 12 天")

readme = open("README.md", encoding="utf-8").read()
badge = re.search(r"Papers-(\d+)-green", readme)
last = re.search(r"Last-Update-(\d{4})--(\d{2})--(\d{2})-orange", readme)
ck(badge and int(badge.group(1)) == counts["total"], "README 徽章 == total")
ck(last and "-".join(last.groups()) == TODAY, "README Last-Update")
ck("基于 **496** 篇安全论文" in readme, "README 正文 496")
ck("## 🔥 今日最具业务价值论文评测 (2026-12-29)" in readme, "README 今日区块")
ck("2026-12-29_AI安全每日深度情报.md" in readme, "README 今日报告链接")
ck("版本换了监控还认不认得旧分数、一份 Prompt 走生成还是编辑哪一格" in readme, "README 今日主题")
ck("热点五十八" in readme, "README 洞察表热点五十八")
ck(BAD_HOST not in readme, "README 无旧仓库死链")
idx = readme.split("## 📚 结构化论文库")[1]
for aid in IDS:
    ck(aid in idx, "README 索引区实际含 %s" % aid)
for mk in ("| **版本迁移回归门禁 / 端上策略生效定时打标 / threshold staleness** |",
           "| **统一生成-编辑双通路 / serving 配置指纹 / 组合层生效指标** |"):
    ck(mk in readme, "README 今日价值表实际含 %s" % mk)

t2i = open("insights/t2i-survey.md", encoding="utf-8").read()
t2t = open("insights/t2t-survey.md", encoding="utf-8").read()
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2i).group(1) == str(counts["t2i"]), "t2i-survey 数据基础 == t2i")
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2t).group(1) == str(counts["t2t"]), "t2t-survey 数据基础 == t2t")
ck("**更新日期**: 2026-12-29" in t2i and "**更新日期**: 2026-12-29" in t2t, "两份 Survey 更新日期")
ck("本次 Survey 更新：2026-12-29" in t2i and "本次 Survey 更新：2026-12-29" in t2t,
   "两份 Survey 本轮注记")
ck("本次 Survey 更新：2026-12-27" in t2i and "本次 Survey 更新：2026-12-27" in t2t, "两份 Survey 上一轮注记保留")


def survey_row_hits(txt, aid):
    return sum(1 for ln in txt.split("\n") if ln.startswith("| **") and aid in ln)


for aid in T2I_IDS:
    ck(survey_row_hits(t2i, aid) == 1, "t2i-survey 恰含 1 行 %s" % aid)
for aid in T2T_IDS:
    ck(survey_row_hits(t2t, aid) == 1, "t2t-survey 恰含 1 行 %s" % aid)

land = open("insights/AI_Security_Landscape_2026.md", encoding="utf-8").read()
ck(re.search(r"收录的 \*\*(\d+) 篇\*\*", land).group(1) == str(counts["total"]), "Landscape 数据来源 == total")
ck(re.search(r"累计论文数 \*\*(\d+)\*\*", land).group(1) == str(counts["total"]), "Landscape 尾部计数 == total")
ck("### T2T 论文分布（175 篇）" in land and "### T2I 论文分布（281 篇）" in land, "Landscape 分模态计数")
ck("v3.46 增量更新" in land and "热点五十八" in land, "Landscape v3.46 / 热点五十八")
ck("本次 v3.45→v3.46 更新" in land, "Landscape v3.46 更新注记")

for name, declared, mod in (("categories/t2i/benchmark/README.md", 122, "t2i"),
                            ("categories/t2t/benchmark/README.md", 71, "t2t")):
    txt = open(name, encoding="utf-8").read()
    m = re.search(r"共 \*\*(\d+)\*\* 条", txt)
    lines = [ln for ln in txt.split("\n") if ln.startswith("|")]
    header = sum(1 for ln in lines if "论文 |" in ln or "Paper |" in ln)
    sep = sum(1 for ln in lines if re.fullmatch(r"\|[-: |]+\|", ln))
    rows = len(lines) - header - sep
    ck(m and int(m.group(1)) == declared, "%s 声明 %d" % (mod, declared))
    ck(rows == declared, "%s 实际数据行 %d == 声明 %d" % (mod, rows, declared))
    ck("最后回填: 2026-12-29" in txt, "%s 回填日期" % mod)

sel = json.load(open("selected_papers.json", encoding="utf-8"))
ck(len(sel) == 270, "selected_papers 270 条")
ck(len({x["id"].split("v")[0] for x in sel}) == 270, "selected_papers ID 无重复")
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
    "第二十五层", "归档分数台账", "服务侧逐格作用域", "分层尾统计", "判定侧", "执行侧",
    "第 38 次连续", "第 42 周", "第三十七轮", "三十二栏", "第三十二臂", "三十六栏", "第三十三维度", "第三十二条",
    "第四十四", "第四十四、第四十五类污染",
    "Rosace", "DriftRect", "LCCE", "ArcPort", "Breaking Ties for Free", "Standard Evaluation Metrics",
    "39 次更新", "20/39", "0.858", "0.809", "0.870", "0.633", "0.013", "−4.7pp", "9.9%", "0.051", "0.342",
    "800", "200", "0.016", "0.847", "0.848", "0.809", "95% CI", "leave-one-benchmark-out",
    "56.2 点", "5.7×", "0.33 s", "3.7 s", "34%", "11.6→79.2", "1.1→82.4", "0.48→83.4", "1.1–3.0×",
    "29–57%", "85–93%", "31–39 点", "H100", "Qwen-Image", "Qwen2.5-VL-7B", "event",
    "38.51%", "38.66%", "37.50%", "37.64%", "+0.14", "2.46%", "3.02%", "514", "6.95%", "3.19%", ".24402", ".24853",
    "14.375%", "2.500%", "25.89", "25.10", "1.000", "27.43", "0.982", "0.926", "8 s", "260 min", "160 条", "100 位艺术家",
    "StyleGAN2", "Tail 0.01", "α_K=0.71", "0.71", "0.76", "121 格", "0.125", "0.169", "0.30", "0.99", "0.75", "0.48",
    "6,400", "58.4%", "78.1%", "386/400", "10/9", "+3.2", "+4.0", "87.6%", "0.640", "0.643", "0.05", "Holm",
    "3809", "1872", "3786", "2710", "933", "1868", "2206", "56 路", "28 路",
    "v3.46", "496", "281", "175", "270", "122", "71", "23", "83.3%",
    "Purdue", "Microsoft Azure Research", "MBZUAI", "Yonsei", "Demokritos", "Piraeus", "ICLR 2027",
    "SANA-1.6B", "Gemma-3-12B", "DINOv2", "InceptionV3", "Llama-3-8B", "DDPM", "LDM",
    "热点五十八", "恢复窗口", "执行环境状态一致性", "构成恒定子集", "密封 gold",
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
scan_files += ["scripts/grab_1229.py", "scripts/funnel_1229.py", "scripts/verify_inst_1229.py",
               "scripts/gen_reads_1229.py", "scripts/mkreport_1229.py", "scripts/sync_1229.py", "scripts/verify_1229.py"]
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
rerun = subprocess.run([sys.executable, "scripts/sync_1229.py"], capture_output=True, text=True)
ck(rerun.returncode == 0, "sync_1229.py 复跑 exit 0")
after = {f: md5(f) for f in FACADES}
drift = [f for f in FACADES if before[f] != after[f]]
ck(not drift, "八处门面复跑字节不变（漂移: %s）" % drift)

print("\n=== 结论 ===")
print("PASS" if not FAIL else "FAIL %d 项: %s" % (len(FAIL), FAIL))
sys.exit(1 if FAIL else 0)
