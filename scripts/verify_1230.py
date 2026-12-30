#!/usr/bin/env python3
"""2026-12-30 一致性校验（WORKFLOW.md Step 5.2 / Step 7）。

磁盘实际 papers/*.md == 各门面文件声明值；外加六模块精读、主日报固定板块、
关键词覆盖（用户固定口径 + 本轮新增口径）、幂等复跑、死链与凭据明文扫描。
任意一项 FAIL 即 exit 1。
"""
import glob, json, re, os, sys, hashlib, subprocess

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-30"
IDS = ["2612.41747", "2612.43195", "2612.42610",
       "2612.43493", "2612.44956", "2612.44307"]
T2I_IDS, T2T_IDS = IDS[:5], IDS[5:]
FAIL = []
BAD_HOST = "/".join(["github.com", "ageisliu", "ai-security-daily"])

FACADES = [
    "README.md", "_meta.json", "selected_papers.json",
    "insights/t2i-survey.md", "insights/t2t-survey.md",
    "insights/AI_Security_Landscape_2026.md",
    "categories/t2i/benchmark/README.md", "categories/t2t/benchmark/README.md",
]
REPORT = "daily-reports/2026-12/2026-12-30_AI安全每日深度情报.md"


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
ck(counts == {"t2t": 176, "t2i": 286, "agentic": 40, "total": 502}, "五处计数 502 基线")
ck(meta["last_updated"] == TODAY, "_meta.last_updated")
ck(meta["daily_reports"]["latest"] == TODAY, "_meta.daily_reports.latest")
ck(meta["daily_reports"]["this_month_count"] == len(glob.glob("daily-reports/2026-12/*.md")),
   "_meta.this_month_count == 12 月日报文件数")
ck(meta["daily_reports"]["this_month_count"] == 24, "_meta month_count 24")
ck(meta["survey_versions"]["landscape_2026"]["version"] == "v3.47", "_meta Landscape v3.47")
ck(meta["survey_versions"]["t2i-survey"]["count"] == counts["t2i"], "_meta t2i-survey count")
ck(meta["survey_versions"]["t2t-survey"]["count"] == counts["t2t"], "_meta t2t-survey count")
ck(meta["benchmark_status"]["t2i_benchmark"]["entries"] == 125, "_meta t2i_benchmark 125")
ck(meta["benchmark_status"]["t2t_benchmark"]["entries"] == 72, "_meta t2t_benchmark 72")
ck(len(meta["today_selection"]["t2i"]) == 5 and len(meta["today_selection"]["t2t_migration"]) == 1,
   "_meta.today_selection 5 T2I + 1 迁移")
ck("独立判据台账、逐通路因果分解与等准确率留存证书" in meta["today_selection"]["theme"],
   "_meta.today_selection 主题对齐")
ck(len(meta["daily_reports"]["missing_dates"]) == 12, "_meta missing_dates 保留 12 天")

readme = open("README.md", encoding="utf-8").read()
badge = re.search(r"Papers-(\d+)-green", readme)
last = re.search(r"Last-Update-(\d{4})--(\d{2})--(\d{2})-orange", readme)
ck(badge and int(badge.group(1)) == counts["total"], "README 徽章 == total")
ck(last and "-".join(last.groups()) == TODAY, "README Last-Update")
ck("基于 **502** 篇安全论文" in readme, "README 正文 502")
ck("## 🔥 今日最具业务价值论文评测 (2026-12-30)" in readme, "README 今日区块")
ck("2026-12-30_AI安全每日深度情报.md" in readme, "README 今日报告链接")
ck("每一层都在报成功、指令从哪条注意力通路漏进背景" in readme, "README 今日主题")
ck("热点五十九" in readme, "README 洞察表热点五十九")
ck(BAD_HOST not in readme, "README 无旧仓库死链")
idx = readme.split("## 📚 结构化论文库")[1]
for aid in IDS:
    ck(aid in idx, "README 索引区实际含 %s" % aid)
for mk in ("| **组合层生效指标 / 多入口送审事件覆盖 / 版本迁移回归门禁与端上策略生效定时打标** |",
           "| **改写指令生效性与链路归因 / 唯一通道与作用域边界 / 多轮上下文与超长 Prompt** |"):
    ck(mk in readme, "README 今日价值表实际含 %s" % mk)

t2i = open("insights/t2i-survey.md", encoding="utf-8").read()
t2t = open("insights/t2t-survey.md", encoding="utf-8").read()
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2i).group(1) == str(counts["t2i"]), "t2i-survey 数据基础 == t2i")
ck(re.search(r"收录的 \*\*(\d+)\*\* 篇", t2t).group(1) == str(counts["t2t"]), "t2t-survey 数据基础 == t2t")
ck("**更新日期**: 2026-12-30" in t2i and "**更新日期**: 2026-12-30" in t2t, "两份 Survey 更新日期")
ck("本次 Survey 更新：2026-12-30" in t2i and "本次 Survey 更新：2026-12-30" in t2t,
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
ck("### T2T 论文分布（176 篇）" in land and "### T2I 论文分布（286 篇）" in land, "Landscape 分模态计数")
ck("v3.47 增量更新" in land and "热点五十九" in land, "Landscape v3.47 / 热点五十九")
ck("本次 v3.46→v3.47 更新" in land, "Landscape v3.47 更新注记")

for name, declared, mod in (("categories/t2i/benchmark/README.md", 125, "t2i"),
                            ("categories/t2t/benchmark/README.md", 72, "t2t")):
    txt = open(name, encoding="utf-8").read()
    m = re.search(r"共 \*\*(\d+)\*\* 条", txt)
    lines = [ln for ln in txt.split("\n") if ln.startswith("|")]
    header = sum(1 for ln in lines if "论文 |" in ln or "Paper |" in ln)
    sep = sum(1 for ln in lines if re.fullmatch(r"\|[-: |]+\|", ln))
    rows = len(lines) - header - sep
    ck(m and int(m.group(1)) == declared, "%s 声明 %d" % (mod, declared))
    ck(rows == declared, "%s 实际数据行 %d == 声明 %d" % (mod, rows, declared))
    ck("最后回填: 2026-12-30" in txt, "%s 回填日期" % mod)

sel = json.load(open("selected_papers.json", encoding="utf-8"))
ck(len(sel) == 276, "selected_papers 276 条")
ck(len({x["id"].split("v")[0] for x in sel}) == 276, "selected_papers ID 无重复")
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
    "第二十六层", "独立判据台账", "逐通路因果分解", "等准确率留存证书", "判定侧", "执行侧",
    "第 39 次连续", "第 43 周", "第三十八轮", "三十三栏", "第三十三臂", "三十七栏", "第三十四维度", "第三十三条",
    "第四十五", "第四十六、第四十七类污染", "热点五十九",
    "StePO", "CausalFlow", "RCG", "PolarityVQA", "Variety Debt", "PolicyClosureBench", "silent policy miss",
    "55k 字符", "唯一通道", "−37.15%", "4.26 点", "+5.5~+7.0pp", "−5.5", "450 张图", "94.47%", "30.15", "73.56", "2.792",
    "81.1/45.5/80.2%", "86.8/72.4/78.1%", "48.8%", "47.7%", "89.0%", "59.2%", "Ruin Names", "CDR",
    "0.965→0.996", "18.93", "3.63", "17.66", "1.47", "23.3%", "4.18 s", "0.98 s", "3.29 s", "41.13 dB", "1.86", "540 对", "OmniGen2", "Split-GN", "32 px",
    "2,835 NFE", "+4.45%", "+6.77%", "0.2946→0.2947", "0.0875", "0.7302", "0.0009", "18 条", "50,435 NFE", "17.8×", "27.29–33.07 s", "9.36–9.51 s", "Theorem 1", "2δ_j+ε_j",
    "1,509", "332", "22.0%", "95% CI [18.8,25.5]", "73.2%", "24.4%→15.5%", "46.9%→56.9%", "800 条 AOC", "4,232", "898", "87.3%", "0.846",
    "400 prompts", "3,200 图", "Qwen3-VL-8B-Instruct", "InternVL3-8B", "Gemma3-12B", "GPT-4o", "57.8%", "23.5%", "53.8%", "88 个", "expected-NO",
    "5/12", "0/12", "39%", "β_eff", "46–65%", "4.49", "93% debt repaid", "50 halvings", "Holm", "Soft-TIFA", "+0.004", "16 条", "P/2", "≥75%",
    "128 runs", "4/5", "25/32", "4/32", "B-4", "finance ledger", "9/10", "17 条", "2/50", "47/48", "GFAR 10/15", "VKMRD", "[−0.068, 0.068]", "20 项",
    "3591", "1715", "3573", "2525", "1031", "1457", "1032", "683", "1872", "56 路", "28 路",
    "v3.47", "502", "286", "176", "276", "125", "72", "24", "83.3%",
    "Tencent", "Infosys", "ICLR 2027", "Hunyuan-Image-3.5-Preview", "FLUX.2 [klein] 4B", "Stable Diffusion v1.5",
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
scan_files += ["scripts/grab_1230.py", "scripts/funnel_1230.py", "scripts/verify_inst_1230.py",
               "scripts/gen_reads_1230.py", "scripts/mkreport_1230.py", "scripts/sync_1230.py", "scripts/verify_1230.py"]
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
rerun = subprocess.run([sys.executable, "scripts/sync_1230.py"], capture_output=True, text=True)
ck(rerun.returncode == 0, "sync_1230.py 复跑 exit 0")
after = {f: md5(f) for f in FACADES}
drift = [f for f in FACADES if before[f] != after[f]]
ck(not drift, "八处门面复跑字节不变（漂移: %s）" % drift)

print("\n=== 结论 ===")
print("PASS" if not FAIL else "FAIL %d 项: %s" % (len(FAIL), FAIL))
sys.exit(1 if FAIL else 0)
