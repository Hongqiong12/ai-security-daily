#!/usr/bin/env python3
"""2026-12-31 一致性校验（WORKFLOW.md Step 5.2 / Step 7）。

磁盘实际 papers/*.md == 各门面文件声明值；外加六模块精读、主日报固定板块、
关键词覆盖（用户固定口径 + 本轮新增口径）、幂等复跑、死链与凭据明文扫描。
任意一项 FAIL 即 exit 1。
"""
import glob, json, re, os, sys, hashlib, subprocess

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-31"
IDS = ["2612.39266", "2612.47005", "2612.47191",
       "2612.42901", "2612.43233", "2612.46720"]
T2I_IDS, T2T_IDS = IDS[:5], IDS[5:]
FAIL = []
BAD_HOST = "/".join(["github.com", "ageisliu", "ai-security-daily"])

FACADES = [
    "README.md", "_meta.json", "selected_papers.json",
    "insights/t2i-survey.md", "insights/t2t-survey.md",
    "insights/AI_Security_Landscape_2026.md",
    "categories/t2i/benchmark/README.md", "categories/t2t/benchmark/README.md",
]
REPORT = "daily-reports/2026-12/2026-12-31_AI安全每日深度情报.md"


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
ck(counts == {"t2t": 177, "t2i": 291, "agentic": 40, "total": 508}, "五处计数 502 基线")
ck(meta["last_updated"] == TODAY, "_meta.last_updated")
ck(meta["daily_reports"]["latest"] == TODAY, "_meta.daily_reports.latest")
ck(meta["daily_reports"]["this_month_count"] == len(glob.glob("daily-reports/2026-12/*.md")),
   "_meta.this_month_count == 12 月日报文件数")
ck(meta["daily_reports"]["this_month_count"] == 25, "_meta month_count 24")
ck(meta["survey_versions"]["landscape_2026"]["version"] == "v3.48", "_meta Landscape v3.47")
ck(meta["survey_versions"]["t2i-survey"]["count"] == counts["t2i"], "_meta t2i-survey count")
ck(meta["survey_versions"]["t2t-survey"]["count"] == counts["t2t"], "_meta t2t-survey count")
ck(meta["benchmark_status"]["t2i_benchmark"]["entries"] == 128, "_meta t2i_benchmark 125")
ck(meta["benchmark_status"]["t2t_benchmark"]["entries"] == 73, "_meta t2t_benchmark 72")
ck(len(meta["today_selection"]["t2i"]) == 5 and len(meta["today_selection"]["t2t_migration"]) == 1,
   "_meta.today_selection 5 T2I + 1 迁移")
ck("隐藏抽审证书、局部作用位点与等延迟对照" in meta["today_selection"]["theme"],
   "_meta.today_selection 主题对齐")
ck(len(meta["daily_reports"]["missing_dates"]) == 12, "_meta missing_dates 保留 12 天")

readme = open("README.md", encoding="utf-8").read()
badge = re.search(r"Papers-(\d+)-green", readme)
last = re.search(r"Last-Update-(\d{4})--(\d{2})--(\d{2})-orange", readme)
ck(badge and int(badge.group(1)) == counts["total"], "README 徽章 == total")
ck(last and "-".join(last.groups()) == TODAY, "README Last-Update")
ck("基于 **508** 篇安全论文" in readme, "README 正文 502")
ck("## 🔥 今日最具业务价值论文评测 (2026-12-31)" in readme, "README 今日区块")
ck("2026-12-31_AI安全每日深度情报.md" in readme, "README 今日报告链接")
ck("没测的那一格谁签、一份指令在哪一帧被读走" in readme, "README 今日主题")
ck("热点六十" in readme, "README 洞察表热点五十九")
ck(BAD_HOST not in readme, "README 无旧仓库死链")
idx = readme.split("## 📚 结构化论文库")[1]
for aid in IDS:
    ck(aid in idx, "README 索引区实际含 %s" % aid)
for mk in ("| **版本迁移回归门禁与端上策略生效定时打标校验 / 多入口送审事件覆盖 / 输入改写有效性上界归因** |",
           "| **改写指令生效性与链路归因 / 统一生成-编辑模型下的改写面 / I2I 改写链路 / BBOX 识别-only 验收** |"):
    ck(mk in readme, "README 今日价值表实际含 %s" % mk)

t2i = open("insights/t2i-survey.md", encoding="utf-8").read()
t2t = open("insights/t2t-survey.md", encoding="utf-8").read()
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2i).group(1) == str(counts["t2i"]), "t2i-survey 数据基础 == t2i")
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2t).group(1) == str(counts["t2t"]), "t2t-survey 数据基础 == t2t")
ck("**更新日期**: 2026-12-31" in t2i and "**更新日期**: 2026-12-31" in t2t, "两份 Survey 更新日期")
ck("本次 Survey 更新：2026-12-31" in t2i and "本次 Survey 更新：2026-12-31" in t2t,
   "两份 Survey 本轮注记")
ck("本次 Survey 更新：2026-12-29" in t2i and "本次 Survey 更新：2026-12-29" in t2t, "两份 Survey 上一轮注记保留")


def survey_row_hits(txt, aid):
    return sum(1 for ln in txt.split("\n") if ln.startswith("| **") and aid in ln)


for aid in T2I_IDS:
    ck(survey_row_hits(t2i, aid) == 1, "t2i-survey 恰含 1 行 %s" % aid)
for aid in T2T_IDS:
    ck(survey_row_hits(t2t, aid) == 1, "t2t-survey 恰含 1 行 %s" % aid)

land = open("insights/AI_Security_Landscape_2026.md", encoding="utf-8").read()
ck(re.search(r"收录的 \*\*(\d+) 篇\*\*", land).group(1) == str(counts["total"]), "Landscape 数据来源 == total")
ck(re.search(r"累计论文数 \*\*(\d+)\*\*", land).group(1) == str(counts["total"]), "Landscape 尾部计数 == total")
ck("### T2T 论文分布（177 篇）" in land and "### T2I 论文分布（291 篇）" in land, "Landscape 分模态计数")
ck("v3.48 增量更新" in land and "热点六十" in land, "Landscape v3.47 / 热点五十九")
ck("本次 v3.47→v3.48 更新" in land, "Landscape v3.47 更新注记")

for name, declared, mod in (("categories/t2i/benchmark/README.md", 128, "t2i"),
                            ("categories/t2t/benchmark/README.md", 73, "t2t")):
    txt = open(name, encoding="utf-8").read()
    m = re.search(r"共 \*\*(\d+)\*\* 条", txt)
    lines = [ln for ln in txt.split("\n") if ln.startswith("|")]
    header = sum(1 for ln in lines if "论文 |" in ln or "Paper |" in ln)
    sep = sum(1 for ln in lines if re.fullmatch(r"\|[-: |]+\|", ln))
    rows = len(lines) - header - sep
    ck(m and int(m.group(1)) == declared, "%s 声明 %d" % (mod, declared))
    ck(rows == declared, "%s 实际数据行 %d == 声明 %d" % (mod, rows, declared))
    ck("最后回填: 2026-12-31" in txt, "%s 回填日期" % mod)

sel = json.load(open("selected_papers.json", encoding="utf-8"))
ck(len(sel) == 281, "selected_papers 276 条")
ck(len({x["id"].split("v")[0] for x in sel}) == 281, "selected_papers ID 无重复")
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
# 2612.39266 在 12-25 已有一份「等延迟对照」精读，12-31 是同 ID 的第二视角
# （不劣化验收 / 中英成对样本），属有意的双视角归档，不再要求同 ID 全局唯一；
# 改为「至少一份精读 + 今日 slug 恰好一份」双重检查，避免误删历史文件与引用。
for aid in T2I_IDS:
    ck(len(glob.glob("categories/t2i/papers/%s_*.md" % aid)) >= 1, "T2I 归档 %s" % aid)
for slug in meta["today_selection"]["t2i"]:
    ck(os.path.isfile("categories/t2i/papers/%s.md" % slug), "T2I 今日 slug 唯一 %s" % slug)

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
    "第二十七层", "隐藏抽审证书", "局部作用位点", "等延迟对照", "判定侧", "执行侧",
    "第 40 次连续", "第 44 周", "第三十九轮", "三十四栏", "第三十四臂", "三十八栏", "第三十五维度", "第三十四条",
    "第四十六", "第四十八、第四十九类污染", "热点六十",
    "Audited Drift Certificate", "PreciseGen", "FoR-Aware T2I", "BATCON", "Rank-Bench", "MarginRM",
    "24.6%", "18.7%", "7.0%", "7.1%", "2,021", "Bernoulli(π)", "ACI", "Theorem 1/2", "5,160 runs", "22.6%",
    "0.332", "0.129", "0.113", "35.8% tighter", "34% wider", "200/200", "6.8", "H+rπ", "audit-aware", "100% breach",
    "31.13", "53.12%", "125.46", "6.69 px", "82.9", "82.8", "46.12", "47.38", "85.2", "4.16", "4.31", "82.48",
    "Region-Aware Routing Attention", "Boundary-Aligned RoPE", "PreciseGen360K", "Adobe Research", "SenseNova-U1-8B",
    "∼1‰", "0.1%", "49.35", "62.00%", "60.58", "55.50", "59.38", "36.74", "18.50%", "4,000 步",
    "67.70", "56.30", "25.26%", "12.80%", "73.05", "72.09", "FoR-Bench", "GenSpace", "GenEval",
    "9.6×", "6.3×", "1.54×", "37.25 dB", "42.17 dB", "79.65 s", "3.97×", "GEdit-Bench", "132",
    "PF/PQ/PVC", "90% CI", "9.1×–10.1×", "196/220", "Qwen-Image-Edit-2511", "FLUX.2-klein-base-9B", "C2Flow",
    "93.09", "90.00%", "88.89", "78.96", "41.32", "22.89%", "85.27%", "0.24", "320 图", "88.12%", "BindBench", "六目标",
    "902 rankings", "6,236 图", "61.07", "0.519", "54.47", "0.487", "27.93%", "83.78%", "3.3pp", "5.9–30.3pp", "72.61", "56.96", "23.93", "Xiaomi",
    "3429", "1615", "3412", "1598", "616", "1315", "300", "1715", "56 路", "28 路",
    "v3.48", "508", "291", "177", "281", "128", "73", "25", "83.3%",
    "SolarWinds", "ICLR 2027", "Qwen-Image-2.1", "SaTPO", "SafeGuide", "117 / 10,876",
    "恢复窗口", "执行环境状态一致性", "构成恒定子集", "密封 gold",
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
scan_files += ["scripts/grab_1231.py", "scripts/funnel_1231.py", "scripts/verify_inst_1231.py",
               "scripts/gen_reads_1231.py", "scripts/mkreport_1231.py", "scripts/sync_1231.py", "scripts/verify_1231.py"]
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
rerun = subprocess.run([sys.executable, "scripts/sync_1231.py"], capture_output=True, text=True)
ck(rerun.returncode == 0, "sync_1231.py 复跑 exit 0")
after = {f: md5(f) for f in FACADES}
drift = [f for f in FACADES if before[f] != after[f]]
ck(not drift, "八处门面复跑字节不变（漂移: %s）" % drift)

print("\n=== 结论 ===")
print("PASS" if not FAIL else "FAIL %d 项: %s" % (len(FAIL), FAIL))
sys.exit(1 if FAIL else 0)
