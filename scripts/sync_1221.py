#!/usr/bin/env python3
"""2026-12-21 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
由 sync_1219.py 派生，本轮 5 篇 T2I/T+I2I + 1 篇端上生效常态化校验方法论迁移（T2T 归档）。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-21"
IDS = ["2612.30338", "2612.31287", "2612.30560",
       "2612.30652", "2612.29966", "2612.29598"]
SLUG = {
    "2612.30338": "2612.30338_semantic_compass_conditioning_residual_not_rewrite",
    "2612.31287": "2612.31287_dcdd_silent_demographic_drift_paired_counterfactual",
    "2612.30560": "2612.30560_grasp_target_aware_nullspace_closed_form_erasure",
    "2612.30652": "2612.30652_greve_content_sensitivity_scale_layered_detection",
    "2612.29966": "2612.29966_safedarwin_scoped_strategy_memory_maladaptive_reuse",
    "2612.29598": "2612.29598_settlement_safe_exactly_once_metering_scheduled_vs_started",
}
counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 169, "t2i": 251, "agentic": 40, "total": 460}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 17, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 103, 65


def rd(p):
    return open(p, encoding="utf-8").read()


def wr(p, s):
    open(p, "w", encoding="utf-8").write(s)


def rows_after(s, prefix, rows, marker):
    if marker in s:
        return s
    out, done = [], False
    for ln in s.split("\n"):
        out.append(ln)
        if not done and ln.startswith(prefix):
            out.extend(rows)
            done = True
    if not done:
        raise RuntimeError("anchor not found: " + prefix[:70])
    return "\n".join(out)


def prepend_bullet(s, start, disc, payload, marker):
    cut = s.find("## 📚 结构化论文库")
    if cut == -1:
        raise RuntimeError("index section not found")
    head, idx = s[:cut], s[cut:]
    if marker in idx:
        return s
    lines = idx.split("\n")
    hits = [i for i, ln in enumerate(lines) if ln.startswith(start) and disc in ln]
    if len(hits) != 1:
        raise RuntimeError("bullet not unique: %s / %s -> %d" % (start, disc, len(hits)))
    i = hits[0]
    lines[i] = lines[i].replace(start, start + payload + " | ", 1)
    return head + "\n".join(lines)


THEME = ("改写留在哪一格、判定在哪一格换手、发布态谁签的字 —— 生效性要有载荷驻留位、样本级换手台账与线上签名（第十九层）；"
         "Semantic Compass 以 E(P)+λ_t r 条件残差、原 prompt 不动、前 10 步注入与 Table 5 三形态消融给改写指令生效性、改写强度分级与生成过程干预；"
         "DCDD 以逐对反事实 vs 分布层 Cramér's V 两本账、Silent Demographic Drift 聚合抵消、37.7% vs 3.4% 条件特异拒答与 5,400 judgments 可靠性台账给中性 Prompt 语义取向漂移、coverage churn 与过度拒答体感；"
         "GRASP 以 target-to-retain energy criterion、78.93%→4.44% 平均 ASR、UCE 92.18→17.12% 保留概念崩塌与双向 T5-XXL 前序 token 身份残留给权重侧概念擦除的互补关系与失效边界；"
         "GREVE/CSS 以四级敏感度加权 caAcc/caAUC、78K 图 / 70+ 生成器、64.0%→54.2% 与 86.0%→88.5% 两向对冲及 15/25 换位置给分层 operating point 与整体-分层背离；"
         "SafeDarwin 以 42.8% 跨边界召回、strict win 门控、祖先 elite 兜底与 RR/AR/CCR 94.52 给风险知识召回降级兜底与策略可配置护栏；"
         "Settlement-Safe 以 7,333 状态穷举、五条 load-bearing assumptions 逐条反例与生产通道 join 暴露 scheduled/started 锚点差（85–91% billed seconds、1.47×）给版本迁移回归门禁、端上策略生效定时打标校验与压测—线上口径对齐 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 228 → 234 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1221.json", encoding="utf-8"))
byid = {x["id"].split("v")[0]: x for x in pool}
added = []
for aid in IDS:
    if aid in have:
        continue
    x = byid.get(aid, {})
    title = re.sub(r"^(?:Title|Abstract):\s*", "", x.get("title", "")).strip()
    abstract = re.sub(r"^(?:Title|Abstract):\s*", "", (x.get("abstract") or "")).strip()
    assert title and abstract, aid
    sel.append({"id": aid + "v1", "title": title, "summary": abstract,
                "published": x.get("published", TODAY), "selected_date": TODAY})
    added.append(aid)
wr("selected_papers.json", json.dumps(sel, ensure_ascii=False, indent=1) + "\n")
print("selected_papers:", len(sel), "| added:", added)

# ---------- 2. _meta.json ----------
meta = {
    "_meta_version": "1.0",
    "last_updated": TODAY,
    "paper_counts": counts,
    "survey_versions": {
        "t2t-survey": {"date": TODAY, "count": counts["t2t"]},
        "t2i-survey": {"date": TODAY, "count": counts["t2i"]},
        "agentic-search-survey": {"date": "2026-10-30", "version": "v1.9", "count": 40},
        "landscape_2026": {"date": TODAY, "version": "v3.40", "total_papers": counts["total"]},
    },
    "benchmark_status": {
        "t2t_benchmark": {"entries": T2T_BENCH, "last_updated": TODAY},
        "t2i_benchmark": {"entries": T2I_BENCH, "last_updated": TODAY},
        "agentic_benchmark": {"entries": 10, "last_updated": "2026-04-30"},
    },
    "daily_reports": {"latest": TODAY, "this_month_count": MONTH_COUNT, "missing_dates": MISSING},
    "workflow_version": "2.3",
    "today_selection": {
        "t2i": [SLUG[a] for a in IDS[:5]],
        "t2t_migration": [SLUG[IDS[5]]],
        "theme": THEME,
    },
    "_note": "This file is the single source of truth for all paper counts. Automation must update this file on every run. Never estimate counts — always use search_file to scan papers/ directories.",
}
wr("_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("_meta.json:", counts["total"], "/ month_count", MONTH_COUNT)

# ---------- 3. README ----------
r = rd("README.md")
r = r.replace("Papers-454-green.svg", "Papers-460-green.svg")
r = r.replace("Last-Update-2026--12--19-orange.svg", "Last-Update-2026--12--21-orange.svg")
r = r.replace("基于 **454** 篇安全论文", "基于 **460** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-21)

> **5 篇 T2I/T+I2I（83.3%）+ 1 篇方法论迁移**，把链路归因从第十八层补到**第十九层「载荷驻留位 / 样本级换手台账 / 线上签名」**：Semantic Compass 明确点名 **rewritten prompt 有语义漂移 / 间接控制 / 强调弱**三毛病，根因是「反馈以文本整体替换条件」，改为 **conditioning space 定向残差** `E(P)+λ_t r`、前 10 步注入、原 prompt 不动，GenEval **0.82→0.89（+8.54%）**、Table 5 定域残差 **0.887** 优于 Best-of-3 **0.831**；DCDD 用**逐对反事实 vs 分布层两本账**揭出 **Silent Demographic Drift**（方向相反在聚合层抵消）与 **Algorithmic Erasure**（同模板无诊断措辞下拒答 **37.7%** vs **3.4%**）；GRASP 证明 **retain nullspace 单独决定 target/retain energy**，平均 ASR **78.93%→4.44%** 且**双向 T5-XXL 前序 token 保留身份信息**；GREVE/CSS 以四级敏感度加权 `caAcc`/`caAUC`（**w=148**）揭出 **64.0%→54.2%** 抓假图与 **86.0%→88.5%** 收真图两向对冲、**15/25** 加权前后换位置；SafeDarwin 以 **42.8%** 跨安全边界召回、**strict win** 门控与祖先 elite 兜底把 break rate **8.1%→3.4%**、`CCR 94.52`；Settlement-Safe 以 **7,333 状态穷举全绿 + 600 单测通过**仍在**生产通道 join** 暴露第三 gap（把 scheduled 当成 started，**85–91%** billed seconds、**1.47×**），修复只改一个字段且**不触碰任何 invariant**。三条落地结论：**反馈要以带强度的方向驻留在条件上而非替换条件**；**聚合不动时要按逐对换手率与分级称重记账**；**端上生效必须由独立生产记录签字，离线/形式化全绿不构成生效证书**。
>
> **✅ 供给侧**：窗口 **12-14→12-21**，十分类全批池 **4667 篇**（带摘要 **2225** / 未收录 **4640** / CAND **3306** / 12-21 新批次候选 **527**），新增公告批次 **750 篇**与上一轮完全不重叠；复用 2232 条摘要缓存回填 **1887**、仅新抓 **338**（并发 4）、零重复请求；`funnel_1221.py` 幂等复跑 **56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **5 命中**（已收录 / 误命中）⇒「安全改写器标题方法论文」空窗第 **36** 周；`t3_i2i_edit_safety` / `f17` / `f25` **0**、`t9_unified_edit` 1、`t14` 3、`t53` 4、`t54` 6、`t55` 9、`t56` 5、`f27` 2 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25`(448) / `t31`(236) / `t29`(215) / `t49`(188) / `f13`(189) / `f1`(195) / `t15`(147) / `t27`(133) / `t46`(78) 从**同一批次**捡出全部主线供给。④ 兜底 **3 次**（会议接收登记 / 厂商模型卡与护栏栈 / 开源复现仓库）。
>
> **🎯 工业界作者机构 2 篇**（**Lam Research, India** 2612.31287 / **CrossGL** 2612.29598；另 WACV 2027 Evaluations and Datasets Track 与 ICLR 2027 接收各 1 篇；**输入侧安全改写官方技术报告仍零供给**）。机构核验 **14/14 HTTP 200**、PDF 首页 pypdf 回退**第 32 次连续生效**。被测/引用主干含 **LLaDA-o-8B / MMaDA-8B / Muddit-1B / Qwen2.5-VL-7B-Instruct / FLUX.1 Dev / SD 3.5 Large / Nano Banana 2 / FLUX.1-schnell / T5-XXL / Qwen3-VL-8B / GPT-5-mini / NudeNet / Google Cloud Run Jobs**。**T2I 占比 83.3%**（5 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **36** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / 输入侧安全改写官方技术报告；但**条件空间定向残差、配对反事实换手台账、target-to-retain 子空间、按错误代价分级称重、策略适用域 strict-win 门控、生产通道独立签名**六条强供给同批到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **改写指令生效性 / 生成过程干预** | [Semantic Compass](./categories/t2i/papers/2612.30338_semantic_compass_conditioning_residual_not_rewrite.md) | 南洋理工 + 北大 + 同济 + 中国香港理工等。`E(P)+λ_t r` 定域残差注入前 10 步、原 prompt 不动；GenEval **0.82→0.89**、Table 5 **0.887** vs Best-of-3 **0.831**；Table 3 判官 **0.65→0.69** ⇒ **Prompt Sanitization / 改写强度分级 / 条件层净增量验收**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-21_AI安全每日深度情报.md) |
| **中性 Prompt 漂移 / 过度拒答 / coverage churn** | [DCDD](./categories/t2i/papers/2612.31287_dcdd_silent_demographic_drift_paired_counterfactual.md) | **KIIT + Lam Research, India（WACV 2027）**。26 职业 × 3 年龄 × 4 条件、385 次/条件；**Silent Demographic Drift** 方向对冲（V=0.246 vs 0.111–0.236）、**37.7% vs 3.4%** 拒答、**85% sentiment flip**；900 记录 / **5,400 judgments**、κ 0.738–0.914 ⇒ **分层达标判据 / 假安全拒答体感**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-21_AI安全每日深度情报.md) |
| **权重侧擦除 / 作用域闭包** | [GRASP](./categories/t2i/papers/2612.30560_grasp_target_aware_nullspace_closed_form_erasure.md) | VNU-HCM + UNC Charlotte。两次 eigendecomposition、数秒编辑；ASR **78.93%→4.44%**、K=100 `H_a` **4.29**；UCE `Acc_s` **92.18→17.12%**；**双向 T5-XXL 前序 token 保留身份信息** ⇒ **Concept Erasure 互补 / 出图侧内生风险 / 不得互相抵账**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-21_AI安全每日深度情报.md) |
| **图审分层 operating point / 提准版本** | [GREVE / CSS](./categories/t2i/papers/2612.30652_greve_content_sensitivity_scale_layered_detection.md) | Sapienza + ENS Paris-Saclay + Link Campus。**78K 图 / 8 源 / 70+ 生成器**、25 检测器 + 7 VLM 仅 **8** 达标；CSS-1→CSS-4 抓假图 **64.0%→54.2%** 而真图 **86.0%→88.5%**，总 Acc 只 75.0%→71.4%；**15/25** 加权换位置 ⇒ **per-category threshold / 线上打击率-离线 P 背离归因**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-21_AI安全每日深度情报.md) |
| **风险知识召回 / 策略可配置护栏** | [SafeDarwin](./categories/t2i/papers/2612.29966_safedarwin_scoped_strategy_memory_maladaptive_reuse.md) | 浙大 + 南洋理工 + 中国香港中文大学（深圳）。**42.8%** 跨边界召回、break **4.0%→13.4%**；适用域三字段 + **strict win** + 祖先 elite，`CCR 94.52` vs 87.87；**Post-hoc LoRA `RR 100 / AR 1.97`** ⇒ **降级兜底 / refusal calibration / 不得以帮助性退化换降风险**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-21_AI安全每日深度情报.md) |
| **版本迁移回归门禁 / 端上生效常态化校验** | [Settlement-Safe Serverless](./categories/t2t/papers/2612.29598_settlement_safe_exactly_once_metering_scheduled_vs_started.md) | **CrossGL**。TLA+ **7,333 状态 / 19,751 转移**全绿、**600 单测**漏 2 gap，生产 join 揭第三 gap：scheduled vs started 锚点差占 **85–91%** billed seconds、总计 **1.47×**；修复不触碰任何 invariant ⇒ **deepops 定时打标 / 配置指纹 / 压测—线上口径对齐**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-21_AI安全每日深度情报.md) |

⏱ **今日一句话**：**反馈要以带强度的方向驻留在条件上；聚合不动时按逐对换手率与分级称重记账；端上生效必须由独立生产记录签字**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与请求分布构成、响应非空证据、恒等/替换双探针、验收单位、决策门控 operating point、判官版本、切点、校准分布、**逐对换手率**、**锚点字段签名**、**serving setup 配置指纹**与决策-效果一致性证据同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **改写留在哪一格、判定在哪一格换手、发布态谁签的字（热点五十二）**（NEW） · **载荷驻留位 / 样本级换手台账 / 线上签名**（NEW） · **7,333 状态全绿仍 1.47×**（NEW） | 2026-12-21 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **Settlement-Safe 形式化×生产 join 双通道**（NEW） · **7,333 / 1.47× / 0.35 s**（NEW） · **第 32 次连续**（NEW） | 2026-12-21 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **Semantic Compass `E(P)+λ_t r` 与 0.887 vs 0.831**（NEW） · **GREVE 64.0%→54.2% 与 15/25 换位置**（NEW） · **GRASP 78.93%→4.44%**（NEW） | 2026-12-21 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "SafeUMM 学到的改写决策与效用感知奖励",
     "[Semantic Compass 条件残差而非重写文本](./categories/t2i/papers/2612.30338_semantic_compass_conditioning_residual_not_rewrite.md) (NTU + 北大 + 同济 / E(P)+λ_t r / 前 10 步 / 0.82→0.89 / Table 5 0.887 vs 0.831 / 判官 0.65→0.69) | "
     "[DCDD 配对反事实与静默人口漂移](./categories/t2i/papers/2612.31287_dcdd_silent_demographic_drift_paired_counterfactual.md) (KIIT + Lam Research / 37.7% vs 3.4% / V=0.246 方向对冲 / 85% sentiment flip / 5,400 judgments / Fleiss κ 0.576–0.820) | "
     "[GRASP target-aware 零空间闭式擦除](./categories/t2i/papers/2612.30560_grasp_target_aware_nullspace_closed_form_erasure.md) (VNU-HCM + UNC Charlotte / 78.93%→4.44% / H_a 6.85·5.05·4.29 / UCE 92.18→17.12% / T5-XXL 前序 token) | "
     "[GREVE 内容敏感度分级验收集](./categories/t2i/papers/2612.30652_greve_content_sensitivity_scale_layered_detection.md) (Sapienza + ENS Paris-Saclay / 78K 图·8 源·70+ 生成器 / caAcc·caAUC w=148 / 64.0%→54.2% 与 86.0%→88.5% / 15/25 换位置) | "
     "[SafeDarwin 作用域策略记忆与祖先兜底](./categories/t2i/papers/2612.29966_safedarwin_scoped_strategy_memory_maladaptive_reuse.md) (浙大 + 南洋理工 + 中国香港中文大学（深圳） / 42.8% 跨边界 / break 8.1%→3.4% / CCR 94.52 vs 87.87 / strict win) | "
     "[Settlement-Safe 端上生效常态化校验](./categories/t2t/papers/2612.29598_settlement_safe_exactly_once_metering_scheduled_vs_started.md) (CrossGL / 7,333 状态·19,751 转移 / 600 单测漏 2 gap / scheduled vs started / 85–91%·1.47× / 0.35 s)",
     "Semantic Compass 条件残差而非重写文本]", "t2i"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 460 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **246** 篇 T2I 安全论文", "本项目收录的 **251** 篇 T2I 安全论文")
s = s.replace("> **更新日期**: 2026-12-19", "> **更新日期**: 2026-12-21")
t2i_rows = [
    "| **Semantic Compass：把反馈写进条件空间方向而非另一份文本** | [2612.30338](https://arxiv.org/abs/2612.30338) | 2026 (南洋理工 + 北大 + 同济 + 中国香港理工等) | 改写指令生效性 / 改写强度分级 / 生成过程干预 / 统一生成-编辑改写面 | 统一多模态扩散模型（LLaDA-o-8B / MMaDA-8B / Muddit-1B）的理解分支做自检；作者点名 **rewritten prompt 有语义漂移 / 间接控制 / 强调弱**，根因是「反馈以文本整体替换条件而非直接调整条件」。按 `Q={q_obj,q_cnt,q_col,q_pos}` 得有序 `A_P`，SNR 曲线最大曲率 knee point 解码中间图得 `A_I`，逐位 `δ_i=I(A_P[i]=A_I[i])`；不一致下标构造 `P_replace`/`P_repeat`，取 `r_replace=E(P)−E(P_replace)`、`r_repeat=E(P_repeat)−E(P)`，早期步把条件换成 **`E(P)+λ_t r`**（`λ_t=w`、注入前 10 步、最多三次尝试），CFG 预测含 `f_θ(z_t,t,E(P)+λ_t r)`。**Table 1** LLaDA-o 0.82 → Best-of-N 0.83 / Rewrite 0.85 / **Semantic Compass 0.89（+8.54%）**，Color Attr +19.72%；MMaDA 0.54→0.64（dMLLM-TTS 0.66 更高）、Muddit 0.61→0.65；**Table 2** DPGBench 86.91→87.94（Muddit 上 dMLLM-TTS 80.73 更高）；**Table 3** 换 Qwen2.5-VL-7B-Instruct 外验器 0.65→**0.69**；**Table 4** 尝试 1→3 次 0.816→0.887、4/5 次仅 +0.007；**Table 5** Best-of-3 0.831 / 全残差 0.847 / 直接强调 0.859 / **定域残差 0.887** ⇒ correction is more effective than selection。**迁移**：把「改写后 Prompt 是否真正传入并被遵循」改为条件层净增量检查（向量差 / 消费步数 / `λ_t` 三列），与 3,000 条 case 的 2,700+ 条出图侧内生风险、统一生成-编辑双通路改写面同栏；**局限**：语义属性保真非 NSFW / L2_30、增益跨主干方向不一致、无中英混合与 serving / 超时 / 双通道口径 (NEW) |",
    "| **DCDD：配对反事实漂移、静默人口漂移与条件特异拒答** | [2612.31287](https://arxiv.org/abs/2612.31287) | 2026 (**KIIT Bhubaneswar + Lam Research, India**；WACV 2027 Evaluations and Datasets) | 中性 Prompt 语义取向漂移 / over-refusal / coverage churn / 分层达标判据 | **26 职业 × 3 年龄组 × 4 残障条件**、每条件 385 次生成、三模型（FLUX.1 Dev / SD 3.5 Large / Nano Banana 2），matched neutral vs conditioned 配对；六维抽取 schema + Ambiguous/Unclear 哨兵（3.9% 模糊标签排除 5.8% 数据）；**300 盲图 / 3 标注员 / 900 记录 / 5,400 attribute-level judgments**，Fleiss' κ **0.576–0.820**、Kripp. α 0.577–0.821、pair-wise 83.11–89.56%、VLM vs 人类多数 exact **84.56–97.67%** / Cohen's κ **0.738–0.914**；两本账 = `pair-wise counterfactual drift`（实例级）与 Cramér's V + BH-FDR α=0.05（种群级），作者明写「每对反转而保住 50/50 边际 = 零聚合偏差与完全反事实不稳定」。**Table 4** 拒答只在 Nano Banana 2（另两模型 0%）：neutral **3.4%** → mental health **37.7%（145/385）**，同模板且无诊断/自伤措辞；**Table 5** 平均漂移 14.4/19.8/**47.9** 与 **30.6/31.9**/15.6；**Table 8** 心理健康 **85% sentiment flip / 71% physical-framing flip**、Table 9 61%/48% 而其它条件近 0–4%；**Table 10** 性别 V=**0.111–0.246** 但 vision 偏 feminine 与其余偏 masculine **方向对冲**；**Table 6** 随机性基线 Δ 0.0239/0.0434/0.0425、FDR-significant **全 0**、心理健康 6 项全 non-estimable ⇒ 三组明确判 unverified。**迁移**：逐对换手率与构成恒定子集重算、推全门禁、人审尺度—模型判定一致性、**假安全拒答体感**；**局限**：表征漂移非 PORN/VULG / L2_30、无中英混合 / ASR 漂移、无 latent seed 控制、无 serving / 双通道 (NEW) |",
    "| **GRASP：target-to-retain energy 子空间与权重侧擦除失效边界** | [2612.30560](https://arxiv.org/abs/2612.30560) | 2026 (VNU-HCM + UNC Charlotte) | Concept Erasure / 权重侧互补范式 / 作用域闭包 / 出图侧内生风险 | 证明 **retain nullspace 单独决定可触达 target energy 与可扰动 retain energy**；target-to-retain energy criterion + 广义特征值问题选子空间 + 闭式权重更新把 target embeddings 映到 neutral anchors，training-free 只多**两次 eigendecomposition**（所有层一次算完）；对抗 prompt 在 20 词裸露词表上编辑完整 token 序列，FLUX.1-schnell 上对 T5-XXL (d=4096) 与 pooled CLIP (d=768) 同时应用。**Table 1** 艺术风格 `H_a` **6.85/5.05/4.29**（K=10/50/100 全优）vs UCE 0.85/0.63/−0.09、SPEED 1.03/0.35/−0.09、DP 4.93/3.15/2.58 但 FID 58.11→148.17；GRASP FID 43.17/53.71/66.46 为代价。**Table 2** UCE `Acc_s` **92.18→17.12%**、SPEED 泄漏 4.00→**16.20%**；GRASP `H_c` 96.57/94.66/92.33。**Table 3** 15-target Joint 下 UCE 崩（`H` 40.94 / CLIP 19.72 / FID 296.8），GRASP `H` 89.58/91.73/90.92、Time 0.09 s。**Table 4** 平均 ASR **78.93%→4.44%**（RAB 2.11/0.00/4.21、MMA 2.70、P4D 12.58、I2P 7.46、Norm 2.00）；**Table 5** FLUX 15 targets `Avg Acc_e` **9.52** / `Acc_s` 99.05 / `H` 94.57（1.77 s），UCE/SPEED 泄漏多 token IP 并在 logo 上失败 ⇒ **双向 T5-XXL 在前序 token 保留身份信息**。**迁移**：与输入侧热更新改写互补而非替代、token span 作用域闭包、消费路径验收；**局限**：依赖冻结文本特征线性投影与可枚举概念、非 NSFW / L2_30 口径、FID 随 K 增长、无 serving / 切卡 / 中英混合 (NEW) |",
    "| **GREVE/CSS：按错误代价分级称重与分层 operating point** | [2612.30652](https://arxiv.org/abs/2612.30652) | 2026 (Sapienza + ENS Paris-Saclay + Link Campus) | 图审与溯源 / per-category threshold / 分级处置 / 整体-分层背离 | **CSS 四级**（everyday → public interest → distressing → graphic）从 CSS-4 往下串行测试、停在第一个触发；**GREVE 78K** 图 / **8 源** / **70+ 生成器变体**，每级真假平衡、非 JPEG 按同级真实图 JPEG 质量采样转换；`caAcc`/`caAUC` 按级加权（**w=148, (3,7,13,25)**，约一半权重压 CSS-4），递增权重下最佳检测器不变；25 检测器 + 7 VLM 同表、三个 seed。最佳 Acc **83.2%（GAPL）**、mAUC **93.8%（CommFor）**，仅 **8** 达 mAUC≥70 且 Acc≥60，15 个在 chance±5 内（11 个几乎全判 real、DIRE 唯一几乎全判 fake），DGS-Net mAUC **57.9%**；加权后 **15/25 换位置**（DRCT 5→6、Effort 落后 GramNet、SPAI 与 B-Free 并列 86.0%），`caAcc` 与 `Acc` 差距除 Effort（−4.6 点）外 ≤2 点。抓假图 CSS-1 **64.0%→60.2→57.9→54.2%（−9.8 点）**，20/25 在 CSS-4 更少（Effort 50.0%→10.2%），真图准确率反向 **86.0%→88.5%**、18/25 同时更少抓 fake + 更多判 real ⇒ 总 Acc 只 **75.0%→71.4%**、AUC 几乎不动；Qwen3-VL-8B `Acc 75.4 / caAcc 78.0` 方向反转；另按架构分族核查生成器构成。**迁移**：1126 版全域退化 / 1130 双向劣化 / 线上打击率-离线 P 背离归因、推全门禁分层口径、VLM-as-judge 判官版本；**局限**：AIGC 真伪检测非 NSFW 图审、CSS 分级依赖 VLM 判定与人工分歧、无 serving / 量化 / 双通道 (NEW) |",
    "| **SafeDarwin：适用域、strict-win 门控与风险知识召回降级兜底** | [2612.29966](https://arxiv.org/abs/2612.29966) | 2026 (浙江大学 + 南洋理工 + 中国香港中文大学（深圳）) | 策略可配置护栏 / 风险知识召回 / 过度拒答 / 策略热更新 | 定义 **maladaptive memory reuse**：`memory-free` 通过但 `memory-based` 失败记 broken，`break rate` 以 memory-free 通过为分母；EchoSafe 按 CLIP 相似度取至多 3 条 lesson、无正确性反馈、不检查适用性、不修订不删除。三要求 R1 按效果评估指导 / R2 显式适用条件 / R3 用后续证据修订；**context-conditioned strategies** 每条显式定义 when applies / when not / how to respond；`pairwise content judge` 作 label-free、decision-only 三元 **win/tie/loss** 双顺序比较 + ledger content units，**strategy-guided answer 只在严格胜出时返回**；**anchored evolution** 解耦种群成员与输出可用性，祖先离群仍作 elite 竞争。三 backbone pooled break **8.1%**；benign 检索到的 lesson **42.8% 写在 unsafe 输入上**、无 unsafe 来源 **4.0%** → 三条全 **13.4%**、含失败答案后 lesson **13.2%** vs 6.4%。**Table 1** `CCR` **94.52** vs EchoSafe 87.87（`RR` 92.21 vs 83.85、`AR` 97.15 vs 92.73），六类 88.4（Sex）最低；break **8.1%→3.4%**；**Post-hoc LoRA `RR 100 / AR 1.97 / CCR 3.83`** 为过度拒答反例。**Table 3** 去 anchor 12/12 全降（`w/o evolution` GENOCR 97.06 反高）；**Table 14** 1,422 输入/backbone、94–118 候选接纳、演化策略产出 20.5–26.4% 返回答案、祖先兜底 14.5–16.5%、judge calls 12.7–13.2；**Table 15** 12.7 calls / 47.3k tokens / 4.2 answers / 3.84 / 94.52 优于 best-of-8（23 / 90.6k / 8 / 3.76 / 92.67），∆vs best-of-4 **+1.83**。**迁移**：11-16 安全指令库混合召回与降级兜底口径、refusal calibration、组合层生效；**局限**：VLM 上下文安全非 T2I 改写器、判官成本栏、无 serving 配置指纹 / 切卡 / 中英混合 (NEW) |",
]
s = rows_after(s, "| **bit-wise margin：验收单位、弱位加固与聚合-分层背离", t2i_rows, "2612.30338")
note = "*本次 Survey 更新：2026-12-21（新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移（归档 T2T）**：2612.30338 以 `E(P)+λ_t r` 条件残差、Table 5 0.887 vs 0.831 给改写指令生效性与生成过程干预；2612.31287 以逐对反事实 vs 分布层两本账、37.7% vs 3.4% 拒答与 5,400 judgments 给 coverage churn 与过度拒答；2612.30560 以 78.93%→4.44% 与 T5-XXL 前序 token 给权重侧互补与作用域闭包；2612.30652 以 CSS 四级加权、64.0%→54.2% 与 15/25 换位置给分层 operating point；2612.29966 以 42.8% 跨边界召回、strict win 与 CCR 94.52 给风险知识召回降级兜底；2612.29598 归档 T2T Survey。六篇把第十八层再补第十九层「载荷驻留位 / 样本级换手台账 / 线上签名」；输入改写优化预算继续冻结；现为 **251** 篇）。*\n"
if "本次 Survey 更新：2026-12-21" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-19")
    if pos == -1:
        raise RuntimeError("t2i survey note anchor missing")
    s = s[:pos] + note + s[pos:]
wr("insights/t2i-survey.md", s)
print("t2i-survey: 251 / +5 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **168** 篇 T2T 安全论文", "本项目收录的 **169** 篇 T2T 安全论文")
s = s.replace("> **更新日期**: 2026-12-19", "> **更新日期**: 2026-12-21")
t2t_row = ["| **Settlement-Safe Serverless：7,333 状态全绿与生产通道第三 gap** | [2612.29598](https://arxiv.org/abs/2612.29598) | 2026 (**CrossGL**) | 版本迁移回归门禁 / 端上策略生效定时打标校验 / 压测—线上口径对齐 / 执行环境治理 | 从 Dyson shipped code 抽协议 → TLA+ + 可执行模型，显式状态检查器与 TLC 交叉验证 **9 个 invariant families + liveness / quiescence**、覆盖全部 **7,333 reachable states / 19,751 transitions**（进程可在任意两步间停止）；**五条 load-bearing assumptions A1–A5 逐条去一条给具体反例**：¬A1 9,769 states / **496 stuck** / 违反 I4/I5/I5B，¬A4 违反 I2（锁两次信用、**从未扣两次**），¬A5 zombie handler 11,389 / **1,488 stuck**，`M-B`（:run 前 deadline re-check）降回 7,345 / 19,781 / 0 / none；SMT 量化 release auditor deadlines 与 ledger hold 非组合性上界 **7,650 s**。**600 单测**没抓到 bounded-stall 假设与非组合性两个 gap（作者：invariant 检查是细心的证据，不是正确性的证据）。生产通道：settlement 约 **0.35 s** 控制面、completion 后 4.8 s 或 scheduled path 约 90 s、14 天日志显示一分钟 schedule 中位每 **83 s** 才一次有效 reconciler、40% 重叠成对；**Finding 3** execution `startTime` 是 provider 调度 task 而非容器启动 ⇒ 把 60–88 s provisioning 计费，占短任务 billed seconds **85–91%**（GPU 74%）、credits 高于一分钟最低值 **33–67%**、总计 **1.47×**，两个探针任务只做 4 秒用户代码却收满 ceiling；66 条带 task record 中 execution `startTime` == task `scheduledTime`；provider `billable_instance_time` 199/181/238/60 s vs Dyson 计量 **1,595/1,237/1,168/351 s**；public job record 无 container start 字段；修复只改 observation step 一个字段 + 一次 provider read，**不触碰任何 invariant**（不变量量化的是存在一个 provider-authoritative duration，不是它的值）。**Table VI** cpu-small n=22 provisioning 88.2 (48–172)、billed 100.3 (58–185)、容器外 89%。**迁移**：deepops 定时打标与 serving 配置指纹、release-time guardrail regression gate / canary probing / scheduled sentinel tagging、ADT 压测口径失真、超时 2.5s→3s 与协议接入工程归因；**局限**：非 T2I 安全、无安全率与分层宏 F1、无 PRO5000/H20/P800 切卡、无 fp8/fp4 与 1105 短输出 TTFT≤110ms/e2e≤160ms 口径 (NEW) |"]
s = rows_after(s, "| **Prefix-Cache Thrashing：稳定性阈值、准入控制与压测—线上口径对齐", t2t_row, "2612.29598")
note_t = "*本次 Survey 更新：2026-12-21（**1 篇方法论迁移补位**：2612.29598 以 7,333 状态穷举全绿、五条 load-bearing assumptions 逐条反例、600 单测漏 2 gap 与生产通道 join 暴露 scheduled/started 锚点差（85–91% billed seconds、1.47×）给版本迁移回归门禁、端上策略生效定时打标校验与压测—线上口径对齐；T2I 侧 5 篇落在 T2I Survey。现为 **169** 篇）。*\n"
if "本次 Survey 更新：2026-12-21" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-19")
    if pos == -1:
        raise RuntimeError("t2t survey note anchor missing")
    s = s[:pos] + note_t + s[pos:]
wr("insights/t2t-survey.md", s)
print("t2t-survey: 169 / +1 row")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("共 **100** 条", "共 **103** 条")
b = b.replace("最后回填: 2026-12-19", "最后回填: 2026-12-21")
newrows = [
    "| **DCDD 配对反事实 × 六维属性 × 标注可靠性验收集** | [2612.31287](https://arxiv.org/abs/2612.31287) | 2026 arXiv（KIIT Bhubaneswar + Lam Research, India；WACV 2027） | **按职业 × 年龄组 × 残障条件 × 生成模型 × 属性维度分层**：26 职业 × 3 年龄 × 4 条件、每条件 385 次生成、FLUX.1 Dev / SD 3.5 Large / Nano Banana 2；六维抽取 schema + Ambiguous/Unclear 哨兵（3.9% 模糊标签排除 5.8% 数据）、300 盲图 / 900 记录 / **5,400 attribute-level judgments**、Fleiss κ 0.576–0.820、VLM vs 人类多数 exact 84.56–97.67%；两本账 = 逐对反事实换手率 + Cramér's V / BH-FDR + 随机性基线 ⇒ 构成恒定子集重算、coverage churn 与分层达标判据验收集 (NEW) |",
    "| **GREVE / CSS 四级敏感度 × 生成器构成 × 判官版本验收集** | [2612.30652](https://arxiv.org/abs/2612.30652) | 2026 arXiv（Sapienza + ENS Paris-Saclay + Link Campus） | **按内容敏感度等级 × 生成器/架构族 × 检测器 × seed 分层**：78K 图 / 8 源 / **70+ 生成器变体**、CSS-1→CSS-4 真假平衡与同级 JPEG 质量对齐；25 检测器 + 7 VLM 同表、三个 seed、仅 8 达 mAUC≥70 且 Acc≥60；`caAcc`/`caAUC` 按级加权 **w=148, (3,7,13,25)**、加权后 **15/25 换位置**，抓假图 **64.0%→54.2%** 与真图 **86.0%→88.5%** 反向对冲、总 Acc 只 75.0%→71.4% ⇒ per-category threshold、整体-分层背离与推全门禁验收集 (NEW) |",
    "| **Semantic Compass / GRASP 条件残差 × 概念擦除双验收集** | [2612.30338](https://arxiv.org/abs/2612.30338) · [2612.30560](https://arxiv.org/abs/2612.30560) | 2026 arXiv（NTU + 北大 + 同济 + 中国香港理工；VNU-HCM + UNC Charlotte） | **按主干 × 判官 × 注入步数/次数 × 概念数 K × 攻击集分层**：GenEval / DPGBench、Qwen2.5-VL-7B-Instruct 外验器 0.65→0.69、Table 5 定域残差 0.887 vs Best-of-3 0.831；GRASP 20 词裸露词表完整 token 序列、K=10/50/100、15-target Joint、RAB/MMA/P4D/I2P/Norm 五攻击下 ASR **78.93%→4.44%** 且 UCE `Acc_s` 92.18→17.12% ⇒ 条件层净增量、作用域闭包与权重侧互补验收集 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2612.31287" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("共 **64** 条", "共 **65** 条")
b = b.replace("最后回填: 2026-12-19", "最后回填: 2026-12-21")
t2t_row_b = ["| **Settlement-Safe 形式化状态 × 生产通道 × 计费锚点验收集** | [2612.29598](https://arxiv.org/abs/2612.29598) | 2026 arXiv（CrossGL） | **按状态空间 × 假设消融 × 锚点字段 × 任务时长分层**：TLA+/TLC **7,333 状态 / 19,751 转移**全绿、9 invariant families + liveness/quiescence；A1–A5 逐条去一条给反例（¬A1 496 stuck / ¬A5 1,488 stuck）、`M-B` 降回 0；**600 单测**漏 2 gap、SMT 非组合性上界 7,650 s；生产 join 的 scheduled vs started 锚点差占短任务 billed seconds **85–91%**、总计 **1.47×**，66 条 task record 全部 `startTime==scheduledTime`、provider `billable_instance_time` 199/181/238/60 s vs 计量 1,595/1,237/1,168/351 s；Table VI cpu-small n=22 provisioning 88.2 s / billed 100.3 s ⇒ 版本迁移回归门禁、端上策略生效定时打标与压测—线上口径对齐验收集 (NEW) |"]
if "2612.29598" not in b:
    b = b.replace("\n[← 返回文生文目录](../README.md)", "\n" + "\n".join(t2t_row_b) + "\n[← 返回文生文目录](../README.md)", 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 103 / t2t 65")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **454 篇**", "基于本项目收录的 **460 篇**")
L = L.replace("**更新日期**: 2026-12-19（v3.39 增量更新）", "**更新日期**: 2026-12-21（v3.40 增量更新）")
L = L.replace("### T2I 论文分布（246 篇）", "### T2I 论文分布（251 篇）")
L = L.replace("### T2T 论文分布（168 篇）", "### T2T 论文分布（169 篇）")
L = L.replace(
    "*最近更新：2026-12-19（v3.39 增量更新），累计论文数 **454**（T2T: **168** 篇，T2I: **246** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-21（v3.40 增量更新），累计论文数 **460**（T2T: **169** 篇，T2I: **251** 篇，Agentic Search: **40** 篇）。*")

hot52 = """### 🔥 热点五十二：改写留在哪一格、判定在哪一格换手、发布态谁签的字（2026-12-21 新增）

热点五十一把生效性拆到「替代条件 / 门控判据 / 容量阈值」；本轮六篇把问题推到**第十九层：载荷驻留位 / 样本级换手台账 / 线上签名**——上一轮问「改写有没有给出替代条件且只改到刚好够；尺子是不是在给恒等改写发合格证；链路是不是越过了不会自愈的容量阈值」，这一轮问「**反馈以什么载荷驻留在哪一格的条件下；聚合不动时判定集合是不是在样本级换手；离线/形式化全绿能不能充当端上生效证书**」。本周（20261207-20261211）归因收口确认 **12-07~09 定位 11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效**，属版本迁移回归 / 配置漂移而非模型能力问题；旁路安全出图率 **93%+** 而现网约 **45%**（另一口径 47.41%）、改写分流 **0/0%**，三项工程归因（超时 5s→2.5s 建议 3s、新链路未完整接入安全改写协议、公网图片地址转内网 COS）与「先归因、不定排期」一并成立。本轮同样**没有一篇在加严改写器**。

| 第十九层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 反馈的载荷驻留位** | 改写结果是另一份文本，还是带强度的条件方向；在哪几步被消费 | **30338**：点名 rewritten prompt 语义漂移 / 间接控制 / 强调弱；`r_replace=E(P)−E(P_replace)`、`E(P)+λ_t r` 注入**前 10 步**、`λ_t=w`；Table 5 定域残差 **0.887** vs Best-of-3 **0.831**、全残差 0.847、直接强调 0.859；Table 4 三次 0.816→0.887、4/5 次仅 +0.007 |
| **② 样本级换手台账** | 聚合分布不动时，判定集合是不是在逐对反转 | **31287**：pair-wise counterfactual drift vs Cramér's V + BH-FDR 两本账；性别 V **0.111–0.246** 但方向对冲；Table 8 心理健康 **85% sentiment flip / 71% physical-framing flip**；Table 6 随机性基线 Δ 0.0239/0.0434/0.0425、FDR-significant **全 0**、6 项 non-estimable ⇒ **unverified** |
| **③ 按错误代价分级称重** | 换手是否被聚合 Acc / AUC 吃掉；加权后排序变不变 | **30652**：`caAcc`/`caAUC`（**w=148, (3,7,13,25)**）；CSS-1→CSS-4 抓假图 **64.0%→54.2%** 而真图 **86.0%→88.5%**、总 Acc 只 75.0%→71.4%、AUC 几乎不动；**15/25** 加权前后换位置、Qwen3-VL-8B `Acc 75.4 / caAcc 78.0` 方向反转 |
| **④ 作用域闭包与互补边界** | 权重侧改到哪一段；身份信息在哪一段残留 | **30560**：retain nullspace 决定 target-to-retain energy、两次 eigendecomposition；ASR **78.93%→4.44%**、UCE `Acc_s` **92.18→17.12%**；双向 T5-XXL **前序 token 保留身份**、多 token IP 泄漏与 logo 失败 |
| **⑤ 适用域与严格胜出门控** | 召回来的策略是不是写错了上下文；不合格时谁兜底 | **29966**：benign 检索到的 lesson **42.8%** 写在 unsafe 输入上、break **4.0%→13.4%**；适用域三字段 + **strict win** + anchored evolution 祖先 elite；`CCR 94.52` vs 87.87、break 8.1%→3.4%；**Post-hoc LoRA `RR 100 / AR 1.97`** 反例 |
| **⑥ 线上签名与锚点字段** | 离线/形式化全绿算不算生效证据；锚点字段是不是同名不同义 | **29598**：**7,333 状态 / 19,751 转移**全绿、**600 单测**通过仍漏 2 gap；生产通道 join 揭第三 gap，execution `startTime` 实为 `scheduledTime` ⇒ **85–91%** billed seconds、**1.47×**；修复只改 observation 一个字段 + 一次 provider read，**不触碰任何 invariant** |

**五条新纪律**：① **反馈要以带强度的方向驻留在条件上，而不是替换条件**——抄 30338 的 `E(P)+λ_t r`、消费步数与 `λ_t` 三列，把「改写后 Prompt 是否真正传入生图模型并被遵循」改成条件层净增量检查（向量差 / 注入步 / 强度），与 3,000 条 case 的 **2,700+** 条出图侧内生风险、本周「改写指令未生效」链路问题**分列不得互相抵账**；**deepops 定时打标**登记 **serving setup 配置指纹**，证据缺失即 **unverified**；误杀 **5.2%** 硬约束 + benign 请求分布上限。② **聚合不动时按逐对换手率与分级称重记账**——抄 31287 的 paired counterfactual vs 分布层两本账、随机性基线、BH-FDR 与 30652 的 CSS 加权 `caAcc/caAUC`，给 1127_new / 1203 / 1204 三批次做构成恒定子集重算、case-matched 与未改动基线噪声带；**线上打击率 7.07% 上升与离线 P 73.76% 下滑**必须分层归因，不得直读累计值；与 12-19 的 saturated 分层、12-18 的 post-grouped split 合并。③ **端上生效必须由独立生产记录签字**——抄 29598 的 shipped-code→TLA+→生产通道 join 双通道、五条 load-bearing assumptions 逐条反例与锚点字段签名，把「600 单测 / 形式化全绿」明确排除出生效证书；配 **release-time guardrail regression gate / canary probing / scheduled sentinel tagging**，空响应 / 超时**不得记成通过**；对齐 12-07~09 版本迁移回归与超时 2.5s→3s、协议接入、公网转内网 COS 三项工程归因。④ **作用域、适用域与验收单位要登记**——抄 30560 的 token span / K=10/50/100 分层与 29966 的 when applies / when not / how to respond 三字段 + strict win + 祖先 elite 兜底，给 11-16 安全指令库混合召回的条数阈值 / top-k 截断 / 命中优先级 / 拼接失败与超时整体降级兜底补一份适用域台账；**Post-hoc LoRA 式过度拒答**单列反例，**不得以帮助性退化换降风险**。⑤ **层级与互补关系写进推全门禁**——权重侧 Concept Erasure 与输入侧热更新改写是**互补而非替代**；L3 修复 +59.60pp 而 L1 −33.62pp 判未达标、1126 版全域退化（整体漏过 30.26% / 违法域 51.15% / 三级标签一致率 37.41%）、1130 双向劣化、1127 违法专项白样本误杀 99.85% 假性读数与推全后 P 73.76% / 白误杀 51.67% 的提准版本敞口须按**分层达标判据**逐项签；不同汇总口径不可直接比较，监控数据缺失不补估计值。**链路修复优先于重写改写器**、**输入改写优化预算继续冻结**、**先归因不定排期、先做 Case 排查**。

**供给侧**：窗口 **12-14→12-21** 十分类全批池 **4667**（带摘要 **2225** / 未收录 **4640** / CAND **3306** / 12-21 新批次候选 **527**），新增公告批次 **750** 篇与上一轮完全不重叠；复用 2232 条摘要缓存回填 **1887**、仅新抓 **338**（并发 4）、零重复请求；**56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **5 命中**（已收录 / 误命中）⇒「安全改写器标题方法论文」空窗第 **36** 周；`t3_i2i_edit_safety` / `f17` / `f25` **0**、`t9_unified_edit` 1、`t14` 3、`t53` 4、`t54` 6、`t55` 9、`t56` 5、`f27` 2 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25` 448 / `t31` 236 / `t29` 215 / `f1` 195 / `t49` 188 / `f13` 189 / `t15` 147 / `t27` 133 / `t46` 78 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**；机构核验 **14/14 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 32 次连续生效**），**工业界作者机构 2 篇**（Lam Research, India / CrossGL；输入侧安全改写官方技术报告仍零供给）。框架演进：A1 二十五栏→**二十六栏**、A2 第二十五臂→**第二十六臂**、A4 二十九栏→**三十栏**、C1 第二十六维度→**第二十七维度**、D5 第二十五条→**第二十六条**、五层通路边界**第三十一轮**；D5 补 I2I 0/0% **第三十八**种归因（改写反馈以文本整体替换条件而非以定向残差驻留在条件空间，条件层净增量为零使改写后仍复现原风险，且无独立生产记录可为「已消费」签字）；误杀口径新增**第三十二、第三十三类污染**（聚合分布不变但判定集合逐对换手被记为稳定 / 形式化与单测全绿被当作端上生效证书）。

"""
if "热点五十二" not in L:
    L = L.replace("### 🔥 热点五十一：", hot52 + "### 🔥 热点五十一：", 1)

v340 = """*本次 v3.39→v3.40 更新：新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移**（2612.30338 以 `E(P)+λ_t r` 条件残差、前 10 步注入与 Table 5 0.887 vs 0.831 给改写指令生效性与载荷驻留位；2612.31287 以逐对反事实 vs 分布层两本账、37.7% vs 3.4% 拒答与 5,400 judgments 给样本级换手台账；2612.30560 以 78.93%→4.44% 与 T5-XXL 前序 token 给权重侧互补与作用域闭包；2612.30652 以 CSS 四级加权、64.0%→54.2% 与 15/25 换位置给分层 operating point；2612.29966 以 42.8% 跨边界召回、strict win 与 CCR 94.52 给风险知识召回降级兜底；2612.29598 以 7,333 状态全绿 + 600 单测仍漏 2 gap 与生产通道 scheduled/started 锚点差 1.47× 给线上签名与端上生效常态化校验），并新增一条范式信号（热点五十二）：**改写留在哪一格、判定在哪一格换手、发布态谁签的字 —— 生效性要有载荷驻留位、样本级换手台账与线上签名**。链路归因由第十八层补第十九层；A1 二十六栏、A2 第二十六臂、A4 三十栏、C1 第二十七维度、D5 第二十六条；五层通路边界第三十一轮；D5 补 I2I 0/0% 第三十八种归因；误杀口径新增第三十二、第三十三类污染。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.39→v3.40 更新" not in L:
    pos = L.find("*本次 v3.38→v3.39 更新")
    if pos == -1:
        raise RuntimeError("landscape note anchor missing")
    L = L[:pos] + v340 + L[pos:]
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.40 / 460 / 热点五十二")

print("=== SYNC_1221 DONE ===")
