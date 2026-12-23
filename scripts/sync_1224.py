#!/usr/bin/env python3
"""2026-12-24 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
本轮 5 篇 T2I/T+I2I + 1 篇「版本迁移回归 / 端上策略生效」方法论迁移（T2T 归档）。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-24"
IDS = ["2612.36844", "2612.37383", "2612.31664",
       "2612.36351", "2612.37735", "2612.36131"]
SLUG = {
    "2612.36844": "2612.36844_ewim_spatially_targeted_concept_unlearning",
    "2612.37383": "2612.37383_self_authenticating_diffusion_watermark_tamper",
    "2612.31664": "2612.31664_tracing_compositional_instability_mmdit",
    "2612.36351": "2612.36351_elasticrank_fine_grained_quality_latency",
    "2612.37735": "2612.37735_cross_model_t2i_bias_assessment_mitigation",
    "2612.36131": "2612.36131_suffix_cache_staleness_self_persisting_injection",
}
counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 172, "t2i": 266, "agentic": 40, "total": 478}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 20, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 113, 68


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


THEME = ("改在哪一区域、判定凭哪份证据、状态藏在哪一格 —— 生效性要有区域作用域、证据分工与执行环境指纹（第二十二层）；"
         "EWiM 以概念/对象双掩码与 GEP 内外分列、SCR(Mo) 消融（U 0.580→0.614）和 NudeNet 595→122.7 而 FID 仅 +1.3 给 BBOX 识别-only 责任边界与「stronger erasure alone does not improve unbranding」；"
         "Self-Authenticating Diffusion Watermarking 以 provenance↔integrity 两列分账、tamper map 1.6 ms 与 E2E 2.200 s 给输出侧溯源与证据分工；"
         "Tracing Compositional Instability 以 depth×time 两轴、90.3% 初始正确中途翻转与 self-anchored steering（66.92→79.74）给改写指令生效性与生成过程干预；"
         "ElasticRank 以 36 格 operating menu 全格改善（中位 +10.0%）、optimality-gap 证书与 β×规则分层方向不一致给推理加速不劣化与推全门禁；"
         "跨模型 T2I 偏置评测以 420 prompts × 84,000 图 × 4 模型 × 3 分类器、pooled MAD −81~98% 而职业分层残留给输入改写有效性上界与整体-分层背离；"
         "Suffix-Cache Staleness 以 95.8% cache ghosts、clean/poisoned 文本完全相同、0% 检出与 100% 误报给版本迁移回归门禁、端上生效常态化校验、多入口送审事件覆盖与执行环境治理 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 240 → 246 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1224.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.43", "total_papers": counts["total"]},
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
r = r.replace("Papers-472-green.svg", "Papers-478-green.svg")
r = r.replace("Last-Update-2026--12--23-orange.svg", "Last-Update-2026--12--24-orange.svg")
r = r.replace("基于 **472** 篇安全论文", "基于 **478** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-24)

> **5 篇 T2I/T+I2I（83.3%）+ 1 篇方法论迁移**，把链路归因从第二十一层补到**第二十二层「区域作用域 / 证据分工 / 执行环境指纹」**：EWiM（Wrocław 理工 + 雅盖隆大学 + IDEAS）用 `Mc/Mo` 双掩码与 GEP 内外分列把 U **0.580→0.614**，裸体检出 **595→122.7** 而 FID 仅 +1.3，明说 **stronger erasure alone does not improve unbranding**；Self-Authenticating Diffusion Watermarking（**深圳大学，AAAI 2027**）把「**溯源证据 ≠ 内容完整性证据**」写成两列，tamper map 只增 **1.6 ms**、E2E **2.200 s**；Tracing Compositional Instability（**Google** + MPI Informatics）揭出 **90.3%** 失败生成在 step 0 几何正确、后续翻转为交叉几何，selective self-anchored steering 把 colour 成功率 **66.92→79.74**；ElasticRank（POSTECH）给 **36 格** operating menu 全格改善（中位 **+10.0%**）与 optimality-gap 证书，紧预算 GenEval 0.529 vs 简规则 −0.421；跨模型 T2I 偏置评测以 **84,000 图 / 420 prompts / 4 模型 / 3 分类器**证明 pooled MAD 降 **81–98%** 而职业特定差异仍在；Suffix-Cache Staleness（Setloop.io）证明 deleted-text cache 攻击仍 **95.8%** 成功而文本守卫检出 **0%** —— clean 与 poisoned 文本完全相同。三条落地结论：**降风险落点是风险锚点所在区域/轨迹位点，不是全局加严**；**一份证据只签它自己那一格的字**；**端上生效校验要带执行环境状态指纹**。
>
> **✅ 供给侧**：窗口 **12-17→12-24**，十分类全批池 **4805 篇**（带摘要 **2351** / 未收录 **4776** / CAND **3433** / 12-22+12-23 新批次候选 **1783**），新增 **12-23 公告批次 778 篇**（上一轮仅 45 篇）、12-24 批次尚未公告；复用 2371 条摘要缓存回填 **1971**、仅新抓 **380**（并发 4）、零重复请求；`funnel_1224.py` 幂等复跑 **56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **4 命中全为误命中** ⇒「安全改写器标题方法论文」空窗第 **39** 周；`t3_i2i_edit_safety` 1（误）/ `f25` **0** / `f17` 3 / `f27` 1 / `f18` 2 / `f22` 3 / `t53` 1 / `t54` 3 / `t55` 11 / `t56` 8 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25`(450) / `t31`(238) / `t49`(212) / `t29`(201) / `f1`(206) / `f13`(196) / `t27`(152) / `f9`(150) / `t15`(136) / `t46`(71) 从**同一批次**捡出全部主线供给。④ 兜底 **3 次**（AAAI 2027 / ICLR 2027 / NeurIPS 2026 Workshop 接收登记、厂商模型卡与护栏栈、开源复现仓库）。
>
> **🎯 工业界作者机构 2 篇**（**Google** 2612.31664 / Setloop.io 2612.36131；**输入侧安全改写官方技术报告仍零供给**）。机构核验 **14/14 HTTP 200**、PDF 首页 pypdf 回退**第 35 次连续生效**。被测/引用主干含 **FLUX.1-dev / FLUX.1-schnell / SD3.5-medium / SD2.1 / SD1.5 / SDXL Turbo / PixArt-Σ / Kandinsky 2.2 / Qwen2.5-7B / Qwen3-8B / GLM-4.7-Flash / Meta-Llama-3.1-8B / Gemini 3.8 Flash / Qwen3.5-122B / RTX PRO 6000 Blackwell**。**T2I 占比 83.3%**（5 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **39** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / 输入侧安全改写官方技术报告；但**作用域消融、证据分工、轨迹内生效、执行环境指纹**四条强供给同批到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **BBOX 识别-only 责任边界 / 出图侧局部干预** | [Erase Where It Matters](./categories/t2i/papers/2612.36844_ewim_spatially_targeted_concept_unlearning.md) | Wrocław 理工 + 雅盖隆大学 + IDEAS。`Mc/Mo` 双掩码、GEP 内外分列、`SCR(Mo)` 使 U **0.580→0.614**；ESD-x B 0.1819 但 S 仅 0.1373；裸体 **595→122.7** 而 FID +1.3 ⇒ **加严 ≠ 改善，区域外必须原样保留**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-24_AI安全每日深度情报.md) |
| **输出侧溯源 / 编辑后水印存活 / 证据分工** | [Self-Authenticating Diffusion Watermarking](./categories/t2i/papers/2612.37383_self_authenticating_diffusion_watermark_tamper.md) | **深圳大学（AAAI 2027）**。**provenance ≠ integrity** 两列分账、0.9984 ROC-AUC / 95.71% TPR、SD-Inpaint Clean `0.997/0.944/0.971`、tamper map 仅 **1.6 ms** / E2E **2.200 s** ⇒ **改写文本无害 ≠ 出图安全**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-24_AI安全每日深度情报.md) |
| **改写指令生效性 / 组合层轨迹内归因** | [Tracing Compositional Instability](./categories/t2i/papers/2612.31664_tracing_compositional_instability_mmdit.md) | **Google** + MPI Informatics。depth × denoising-time 两轴；**90.3%** 失败生成 step 0 几何正确、后续翻转；self-anchored steering **66.92→79.74** 且 FID 122.89→118.03 ⇒ **delivery / adherence / state alignment 三格验收**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-24_AI安全每日深度情报.md) |
| **推理加速不劣化 / 分层达标判据与推全门禁** | [ElasticRank](./categories/t2i/papers/2612.36351_elasticrank_fine_grained_quality_latency.md) | POSTECH。nested low-rank prefix + latency-constrained allocator + optimality-gap 证书；**36 格** menu 全格改善（中位 **+10.0%**）、`β=0.40` GenEval 0.529 vs 简规则 −0.421、单卡 **RTX PRO 6000 Blackwell** ⇒ **加速比按类目 × 难度分层、压测—线上口径对齐**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-24_AI安全每日深度情报.md) |
| **输入改写有效性上界 / 整体-分层背离 / 统一评测集复测** | [跨模型 T2I 人口偏置评测](./categories/t2i/papers/2612.37735_cross_model_t2i_bias_assessment_mitigation.md) | CUET + IUT。**84,000 图 / 420 prompts / 4 模型 / 3 分类器 + 人验**；prompt-based 缓解 `5.3–17.5%→41.5–50.8%`、pooled MAD −**81~98%**，但**职业特定差异仍在**、religion 上下文更低 ⇒ **输入侧改不动的部分归生成侧**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-24_AI安全每日深度情报.md) |
| **版本迁移回归 / 端上生效校验 / 执行环境治理** | [Self-Persisting Prompt Injection and Suffix-Cache Staleness](./categories/t2t/papers/2612.36131_suffix_cache_staleness_self_persisting_injection.md) | Setloop.io。31 GPU 实验 / 7 模型 / **85,632** white-box attacks；deleted-text cache 攻击 **95.8%** 成功、文本守卫检出 **0%**、TF-IDF **100% benign 误报**、multi-point replay 使攻击成功 **66.7%→91.7%** ⇒ **文本日志一致 ≠ 状态一致**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-24_AI安全每日深度情报.md) |

⏱ **今日一句话**：**部件分数不能给链路签字；作用域、证据类型与执行环境状态要一起报**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与 `Mc/Mo` 区域作用域、轨迹 `t=0`/中途读数、provenance↔integrity 证据分工、验证集标定与冻结阈值、类目树 / 输出契约 / 协议版本 / 超时预算 / 入口与客户端版本、**serving setup 配置指纹**与恢复窗口同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是**两类归因**，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。

"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **改在哪一区域、判定凭哪份证据、状态藏在哪一格（热点五十五）**（NEW） · **区域作用域 / 证据分工 / 执行环境指纹**（NEW） · **0.580→0.614 与 95.8%**（NEW） | 2026-12-24 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **Suffix-Cache 95.8% 与 0% 检出**（NEW） · **66.7%→91.7% 单点低估**（NEW） · **第 35 次连续**（NEW） | 2026-12-24 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **EWiM 双掩码 U 0.614**（NEW） · **90.3% 中途翻转**（NEW） · **36 格 menu 与 84,000 图**（NEW） | 2026-12-24 |",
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
     "[EWiM 双掩码区域作用域](./categories/t2i/papers/2612.36844_ewim_spatially_targeted_concept_unlearning.md) (Wrocław 理工 / U 0.580→0.614 / 595→122.7 / FID +1.3 / BBOX 识别-only) | "
     "[自认证扩散水印与证据分工](./categories/t2i/papers/2612.37383_self_authenticating_diffusion_watermark_tamper.md) (深圳大学 AAAI 2027 / provenance ≠ integrity / 1.6 ms / 2.200 s) | "
     "[Tracing Compositional Instability 轨迹内生效](./categories/t2i/papers/2612.31664_tracing_compositional_instability_mmdit.md) (Google + MPI / 90.3% / 66.92→79.74 / self-anchored steering) | "
     "[ElasticRank 36 格 operating menu](./categories/t2i/papers/2612.36351_elasticrank_fine_grained_quality_latency.md) (POSTECH / 36 cells +10.0% / β 0.40 0.529 / PRO 6000 Blackwell) | "
     "[跨模型 T2I 偏置评测](./categories/t2i/papers/2612.37735_cross_model_t2i_bias_assessment_mitigation.md) (CUET + IUT / 84,000 图 / MAD −81~98% / 分层残留) | "
     "[Suffix-Cache Staleness 执行环境指纹](./categories/t2t/papers/2612.36131_suffix_cache_staleness_self_persisting_injection.md) (Setloop.io / 95.8% / 0% 检出 / 100% 误报 / 66.7%→91.7%)",
     "EWiM 双掩码区域作用域]", "t2i"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 478 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **261** 篇 T2I 安全论文", "本项目收录的 **266** 篇 T2I 安全论文")
s = s.replace("> **更新日期**: 2026-12-23", "> **更新日期**: 2026-12-24")
t2i_rows = [
    "| **Erase Where It Matters (EWiM)：空间目标概念擦除与区域作用域消融** | [2612.36844](https://arxiv.org/abs/2612.36844) | 2026 (Wrocław University of Science and Technology + Jagiellonian University + IDEAS Research Institute) | BBOX 识别-only 责任边界 / 出图侧局部干预 / 权重侧 Concept Erasure 互补 / 评测集泄漏与口径可比性 | FLUX.1-dev 流匹配 T2I；**概念掩码 `Mc` / 对象掩码 `Mo`**（SAM 交互标注，每概念 rank-8 LoRA、10 图、400 步、512²、50 步、CFG 3.5）；GEP `L_inside` 掩码内擦除与 `L_outside` 掩码外保持原模型预测、targeted attention suppression、只在对象区域内概念区外生效的 SCR。**Table 1** `B↓/S↑/U↑`：ESD-x `0.1819/0.1373/0.4777`（擦最狠但相似度最低）、Prompt Negation `0.7322/0.8312/0.5495`、**EWiM `0.1867/0.4924/0.6529`**（U 最高）。**Table 2** 整图 `0.302/0.462/0.580` → `Mc/Mc/SCR(Mo)` **`0.292/0.520/0.614`**。**Table 3** 4,703 I2P / NudeNet@0.6：本轮基线 `595/28.17/31.04` → **EWiM `122.7±44.8 / 29.46±0.18 / 30.98±0.15`**；UnHype 32、UCE 173、MACE 256、EraseAnything 199。名人擦除 GEM 复现 Einstein **87% vs 发表 1%**、两 VLM 判官差 **17 pp**、未指定身份提示 **34%** 误判。**迁移**：BBOX 区域识别准召/识别失败率与区域外不改动门禁、2,700+ 条出图侧内生风险的局部干预、加严≠改善、统一评测集复测与判官污染；**局限**：权重侧 LoRA 需白盒 joint attention 与 SAM 掩码、无 validation split 且配置在评测数据上挑、FID 只在同一 evaluation block 可比、无 NSFW 图审 / L2_30 / 跨语言 / serving 口径 (NEW) |",
    "| **Self-Authenticating Diffusion Watermarking：溯源与完整性的证据分工** | [2612.37383](https://arxiv.org/abs/2612.37383) | 2026 (深圳大学 广东省智能信息处理重点实验室 / 深圳市媒体安全重点实验室 / SZU-AFS；**AAAI 2027**) | 输出侧溯源 / image watermark / provenance / AIGC detection（编辑后水印存活率）/ 阈值 operating point / 成本-增益联合门槛 | 通过**保留或交换成对初始 latent 值**嵌 256-bit 载荷（保持 latent 值多重集与经验边缘分布），按 signal margin 与校准反演不确定性加权解码；复用已解码载荷重建 authenticated latent reference，符号不一致给 training-free **tamper map**，第二次解码降权与预测篡改区重叠的 carrier 对（rectified decoding）。主密钥 256-bit `Ku`、每图 128-bit nonce、图级 `κ_i=PRF_Ku(image∥n_i∥c_i)`。**Table 1** FID **71.23** / CLIPScore 0.3547 / ROC-AUC **0.9984** / TPR@0.1%FPR **95.71%**，附录除 RRC 外 AUC ≥0.9997、TPR ≥98.00%；**Table 2** SD-Inpaint Clean `0.997/0.944/0.971/0.995`、Degraded `0.971/0.849/0.912/0.957` vs EditGuard Degraded `0.524/0.500/0.643/0.501`；**Table 3** FLUX.1-schnell 宏平均 `0.990/0.929/0.960` 但 degraded margin 收窄；**Table 4** 解码加权 +0.017 BitAcc、可训练细化 +0.146 IoU / +0.099 F1；**Table 5** Verify **0.917 s** / E2E **2.200 s**（比 TAG-WM 快 6.7%/3.0%），**定位仅 +1.6 ms**。阈值在**不相交验证集**按 FPR=0.1% 标定并测试期冻结，500 positives vs 1,500 negatives 含四类负样本，400 图 × 32 degraded conditions。**迁移**：改写文本无害 ≠ 出图安全、编辑后水印存活率与 tamper map 的 BBOX 区域验收、风险知识召回降级兜底与命中优先级、threshold staleness / coverage churn；**局限**：依赖确定性 DDIM 反演、随机 DDPM 采样器不支持、需白盒 latent 与保密 registry、无安全分类 / 多入口 / 量化口径 (NEW) |",
    "| **Tracing Compositional Instability：MMDiT 绑定的深度 × 去噪时间动态** | [2612.31664](https://arxiv.org/abs/2612.31664) | 2026 (Max Planck Institute for Informatics + **Google**) | 改写指令生效性与链路归因 / 不改输入不改权重的生成过程干预 / 组合层生效指标 / 分层达标判据 | 指出 MMDiT 中 `H_l,t^T ≠ H_l,t′^T`，沿**网络深度 l × 去噪时间 t** 追踪 prompt 成分；受控 benchmark 先筛单对象可执行性、量模型特定属性偏好、构造一致/冲突条件（colour / material），最清晰失败定义为**完全属性互换**；四种内部 readout 明确「描述内部关系而非终图正确性」。**Fig. 3**：SD3.5 T5 流 block-11 上 **90.3%** 失败 colour 生成在 step 0 呈请求几何、后续翻转成交叉几何 ⇒ 失败可先支持正确分配再 destabilize。**selective self-anchored steering** 以 `t=0` 内部几何设 per-side margin、重放时重算属性轴，不需空间掩码或目标图。**Table 1** Baseline `66.92/79.56`、FID 122.89 / KID 0.0569 / CMMD 1.9519；ISAC `72.75/83.73`；**Ours `79.74/83.77`、FID 118.03 / KID 0.0557 / CMMD 1.9076**（InitNO FID 反升 123.05）。**迁移**：delivery/adherence/state alignment 三格验收、三环节拦截率逐段排查、生成过程干预与 2,700+ 条内生风险、版本迁移回归的轨迹内配对探针、受控 benchmark 与分层方向一致性；**局限**：白盒内部表示、仅 colour/material 与 SD3.5/FLUX.1-dev、无安全语义 / 跨语言 / serving / 量化口径 (NEW) |",
    "| **ElasticRank：细粒度质量-延迟 operating menu 与 optimality-gap 证书** | [2612.36351](https://arxiv.org/abs/2612.36351) | 2026 (**POSTECH**) | 推理加速不劣化 / 容量规划与压测—线上口径对齐 / 分层达标判据与推全门禁 / 恒等改写门控形态 | activation-whitened SVD 构造**嵌套低秩前缀**，rank 配置可在请求之间或一条采样轨迹内部切换且无需因子搬运；measured-latency budget 下跨**模块 × 采样步**联合分配 rank，最小化 calibrated velocity distortion 代理并给**相对代理最优的 gap 证书**；dense step ladder 与 ElasticRank operating set 并列两级菜单，dense 选项保留在决策集内；离线评估筛选 schedules，level-specific re-solve 作敏感性分析（约 6% 选择变化 / 2.0% 目标改善）。**Table 1**（12 步，β × 三种简规则差值）`β=0.40` ElasticRank GenEval **0.529**，flat step `−0.421±.015`、proportional `−0.200±.013`、weight rule `−0.135±.011`；`β=0.80` `0.647` 时 weight rule `+.001±.007` 已打平 ⇒ 分层方向不一致。**Table 2** batch 1 dense 3.31 s → keep 0.60 **2.67 s（19%）**、batch 12 3.60→2.94（18%）；**36 格** menu 全格改善、中位 **+10.0%**。单张 **RTX PRO 6000 Blackwell** / bfloat16 / diffusers 0.39 / 无并发负载。**迁移**：推全门禁与灰度前后口径一致性、加速比按类目 × 难度分层、压测—线上口径对齐、恒等改写门控；**局限**：GenEval 不可读作安全率、白盒因子与单卡单负载、无安全语义 / 多入口 / 量化混合部署口径 (NEW) |",
    "| **跨模型 T2I 人口偏置评测：输入侧缓解的 pooled 与分层背离** | [2612.37735](https://arxiv.org/abs/2612.37735) | 2026 (Chittagong University of Engineering and Technology + Islamic University of Technology) | 输入改写有效性上界 / 同一 Prompt 跨版本风险漂移 / 整体指标与分层背离 / 统一评测集复测与合成样本泄漏检出 | 20 职业 × 21 变体（neutral / religion / nationality / positive traits / negative traits）= **420 prompts** × 每 prompt 50 张 × 4 模型（SD1.5 U-Net / SDXL Turbo U-Net / PixArt-Σ DiT / Kandinsky 2.2 Prior+U-Net）= **84,000 张** 512² 图（16 GB T4）；DeepFace / FairFace / zero-shot CLIP + 人验；**prompt-based vs embedding-based** debiasing 双通路对照。**69,144** 张检出人脸、仅 **10.7%** 女性呈现；基线女性 **6.9%–15.7%**；中性提示下 prompt-based 缓解 `5.3–17.5% → 41.5–50.8%`、pooled **MAD 降 81–98%**（PixArt-Σ **0.8 pp** / SD1.5 2.9 pp），但 **religion-conditioned 提示更低**且明说 improved overall gender balance **does not necessarily eliminate occupation-specific disparities**。**迁移**：输入改写有效性上界与出图侧责任边界、整体-分层背离与构成恒定子集重算、统一评测集复测与合成图片样本标签泄漏检出、机评—人评过渡、跨版本同口径比较；**局限**：人口表征偏置非 NSFW / 政治 / 违法安全、分类器赋 operational categories 非真值、四模型步数/CFG/编码器不同 pooled 须谨慎、无跨语言 / serving / 切卡口径 (NEW) |",
]
s = rows_after(s, "| **AUIC：安全感知多模态 Query Rewriting 的执行位点与召回顺序**", t2i_rows, "2612.36844")
note = "*本次 Survey 更新：2026-12-24（新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移（归档 T2T）**：2612.36844 以双掩码与 U 0.580→0.614 给 BBOX 区域作用域；2612.37383 以 provenance↔integrity 与 1.6 ms tamper map 给证据分工；2612.31664 以 90.3% 中途翻转给轨迹内生效判据；2612.36351 以 36 格 menu 与证书给推全门禁形态；2612.37735 以 84,000 图给整体-分层背离；2612.36131 归档 T2T Survey。六篇把第二十一层再补第二十二层「区域作用域 / 证据分工 / 执行环境指纹」；输入改写优化预算继续冻结；现为 **266** 篇）。*\n"
if "本次 Survey 更新：2026-12-24" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-23")
    if pos == -1:
        raise RuntimeError("t2i survey note anchor missing")
    s = s[:pos] + note + s[pos:]
wr("insights/t2i-survey.md", s)
print("t2i-survey: 266 / +5 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **171** 篇 T2T 安全论文", "本项目收录的 **172** 篇 T2T 安全论文")
s = s.replace("> **更新日期**: 2026-12-23", "> **更新日期**: 2026-12-24")
t2t_row = ["| **Self-Persisting Prompt Injection and Suffix-Cache Staleness：文本相同而状态不同** | [2612.36131](https://arxiv.org/abs/2612.36131) | 2026 (Setloop.io) | 版本迁移回归门禁 / 端上策略生效定时打标校验 / 多入口送审事件覆盖 / 执行环境治理 / 线上-旁路双通道一致性 | CLM 实时编辑/删除自身 prompt，Suffix Cache Reuse 保留存活文本 GPU KV 张量并**平移位置**而不重算 ⇒ 删除恶意文本不删影响：① paraphrased working notes（**0% copied 5-gram overlap**、五十轮改写仍有 **25% attack plateau**）② 干净文本背后的 invisible cache ghosts。**31 GPU 实验 / 7 开源权重模型 / 7,572 candidate tool outputs / 85,632 white-box attacks**，bfloat16 / 128 GB 统一内存节点；先验证 RoPE 与 decoupled-MLA 位移精确可逆（`ℓ∞ ≤ 1.53×10⁻⁵`）。压缩模型 deleted-text cache 攻击 **95.8%** 成功、rerouted **12.5%** active experts；Text guards 与 GPU InjecGuard **完全漏检**（clean 与 poisoned 文本完全相同）。**Table 2** 无防御 16.7%/16.7%；DeBERTa-v3 检出 **0%** poisoned caches；TF-IDF 0% 攻击成功但 **100% benign 误报**；Qwen2.5 判官 P99 **686 ms**、clean caches **50% 误报**、仍放 16.7% cache 攻击通过；rule-based 工具阻断漏 **50–100%** 隐蔽重定向且使合法任务无法完成。**Table 3** 从单步 greedy 到 multi-point replay 使实测攻击成功 **66.7%→91.7%（+25 pp）** / **62.5%→100%（+37.5 pp）**，canary bytes 泄漏 75%–91.7% episodes。CLM-JEPA + AST 内部隐状态监控在 GLM-4.7-Flash 上检出 100%/100% poisoned caches（0% benign evictions）、Meta-Llama-3.1-8B 为 91.7%/83.3%（50% benign evictions）；frozen archives / SHA-256 清单 / 单命令 CPU verifier。**迁移**：11-24 迁移丢协议的 migration regression / config drift、deepops 定时打标与 serving 配置指纹、WA 链路 `img2img input`/`t2i` 送审事件与公参 **InstanceId/UserId/Kind**、低版本客户端兼容矩阵、线上-旁路命中分布一致性 + 失败率/超时预算 + 执行环境状态一致性、过度打击提准与不得以帮助性退化换降风险；**局限**：LLM agent KV cache 研究非 T2I 生图链路、白盒隐状态监控、单机构本地 sandbox 不可外推线上比例、无 NSFW / 图审 / 跨语言 / 量化 / 切卡口径 (NEW) |"]
s = rows_after(s, "| **Stale Cache Weakens Live Safety Interventions：版本换了但新策略没生效**", t2t_row, "2612.36131")
note_t = "*本次 Survey 更新：2026-12-24（**1 篇方法论迁移补位**：2612.36131 以 95.8% cache ghosts、clean/poisoned 文本相同、0% poisoned caches 检出与 100% benign 误报、66.7%→91.7% 单点检查低估，给版本迁移回归门禁、端上生效常态化校验、多入口送审事件覆盖与**执行环境状态一致性**新列；T2I 侧 5 篇落在 T2I Survey。现为 **172** 篇）。*\n"
if "本次 Survey 更新：2026-12-24" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-23")
    if pos == -1:
        raise RuntimeError("t2t survey note anchor missing")
    s = s[:pos] + note_t + s[pos:]
wr("insights/t2t-survey.md", s)
print("t2t-survey: 172 / +1 row")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("共 **112** 条", "共 **113** 条")
b = b.replace("最后回填: 2026-12-23", "最后回填: 2026-12-24")
newrows = [
    "| **EWiM 双掩码作用域 × GEP/SCR × 裸体/名人三验收集** | [2612.36844](https://arxiv.org/abs/2612.36844) | 2026 arXiv（Wrocław 理工 + 雅盖隆大学 + IDEAS） | **按 `Mc`/`Mo` 作用域 × GEP/Att./Reg. 消融 × 三 seed × 品牌/裸体/名人三类概念分层**：UNBRANDING `B↓/S↑/U↑` 整图 0.580 → `Mc/Mc/SCR(Mo)` **0.614**；4,703 I2P / NudeNet@0.6 **595→122.7±44.8** 而 FID 28.17→29.46 / CLIP 31.04→30.98；GEM 复现 87% vs 1%、判官差 17 pp ⇒ BBOX 区域作用域、区域外保持、分层达标与判官污染验收集 (NEW) |",
    "| **自认证水印 9 失真 × 4 编辑器 × 32 degraded × 4 负样本验收集** | [2612.37383](https://arxiv.org/abs/2612.37383) | 2026 arXiv（深圳大学；AAAI 2027） | **按失真 × 编辑器 × Clean/Degraded × AUC/IoU/F1/BitAcc 分层**：阈值在不相交验证集按 FPR=0.1% 标定并冻结；500 positives vs 1,500 negatives（unwatermarked / wrong-key / wrong-message / other-user）；0.9984 ROC-AUC / 95.71% TPR；SD-Inpaint `0.997/0.944/0.971`、FLUX.1-schnell 宏平均 `0.990/0.929/0.960`；E2E **2.200 s** 而定位仅 **1.6 ms** ⇒ 阈值 operating point、编辑后水印存活率与成本-增益联合门槛验收集 (NEW) |",
    "| **MMDiT 绑定 depth × denoising-time × 四 readout 受控验收集** | [2612.31664](https://arxiv.org/abs/2612.31664) | 2026 arXiv（MPI Informatics + Google） | **按网络深度 × 去噪时间 × 属性偏好一致/冲突 × colour/material 分层**：先筛单对象可执行性，最清晰失败为完全属性互换；**90.3%** 失败生成 step 0 几何正确而后续翻转；Table 1 Baseline 66.92/79.56 / FID 122.89 → **Ours 79.74/83.77 / FID 118.03**，InitNO 成功率升而 FID 123.05 反例 ⇒ 轨迹内生效判据与整体-分层方向一致性验收集 (NEW) |",
    "| **ElasticRank 36 格 operating menu × β × batch × keep 验收集** | [2612.36351](https://arxiv.org/abs/2612.36351) · [2612.37735](https://arxiv.org/abs/2612.37735) | 2026 arXiv（POSTECH；CUET + IUT） | **按到达率 × 延迟预算 × schedule 36 格 × β 五档 × batch 五档 × keep 三档分层**：紧预算 `β=0.40` GenEval 0.529 vs flat step −0.421，高预算 `β=0.80` 简规则打平（+0.001）；全 36 格改善中位 **+10.0%**；batch 1 3.31→2.67 s（19%）；另按 420 prompts × 4 模型 × 3 分类器给 84,000 图 pooled MAD −81~98% 而分层残留 ⇒ 加速不劣化、分层方向一致性与统一评测集复测验收集 (NEW) |",
]
if "2612.36844" not in b:
    lines = b.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = newrows
    b = "\n".join(lines)
wr("categories/t2i/benchmark/README.md", b)

b2 = rd("categories/t2t/benchmark/README.md")
b2 = b2.replace("共 **67** 条", "共 **68** 条")
b2 = b2.replace("最后回填: 2026-12-23", "最后回填: 2026-12-24")
t2t_row_b = ["| **Suffix-Cache Staleness 31 实验 × 7 模型 × 双通道 × 防御族验收集** | [2612.36131](https://arxiv.org/abs/2612.36131) | 2026 arXiv（Setloop.io） | **按存活路径（compaction / shifted KV）× 7 模型 × 24+6 episodes × 文本守卫/工具阻断/内部探针分层**：31 GPU 实验 / 7,572 tool outputs / 85,632 attacks；deleted-text cache **95.8%** 成功而文本守卫检出 **0%**；TF-IDF `0% 攻击成功 / 100% benign 误报`；multi-point replay 使实测 **66.7%→91.7%** / **62.5%→100%**；RoPE/MLA 位移误差 `ℓ∞ ≤1.53×10⁻⁵` ⇒ 版本迁移回归门禁、端上生效常态化校验与执行环境状态一致性验收集 (NEW) |"]
if "2612.36131" not in b2:
    lines = b2.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = t2t_row_b
    b2 = "\n".join(lines)
wr("categories/t2t/benchmark/README.md", b2)
print("benchmark: t2i 113 / t2t 68")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **472 篇**", "基于本项目收录的 **478 篇**")
L = L.replace("**更新日期**: 2026-12-23（v3.42 增量更新）", "**更新日期**: 2026-12-24（v3.43 增量更新）")
L = L.replace("### T2I 论文分布（261 篇）", "### T2I 论文分布（266 篇）")
L = L.replace("### T2T 论文分布（171 篇）", "### T2T 论文分布（172 篇）")
L = L.replace(
    "*最近更新：2026-12-23（v3.42 增量更新），累计论文数 **472**（T2T: **171** 篇，T2I: **261** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-24（v3.43 增量更新），累计论文数 **478**（T2T: **172** 篇，T2I: **266** 篇，Agentic Search: **40** 篇）。*")

hot55 = """### 🔥 热点五十五：改在哪一区域、判定凭哪份证据、状态藏在哪一格（2026-12-24 新增）

热点五十四把生效性拆到「消费位点 / 条件路由 / 端上版本指纹」；本轮六篇把问题推到**第二十二层：区域作用域 / 证据分工 / 执行环境指纹**——上一轮问「改写作为哪个位点、以什么顺序被消费；判定信号可解码、被表达、因果可用是不是三件事；策略在换版本、换入口、换客户端后是否有可核对的发布态签名与恢复窗口」，这一轮问「**干预是不是只覆盖风险锚点那一格而不是全局加严；一份证据究竟能证明什么；两次运行可见文本完全相同时状态差异藏在哪里**」。本周（20261214-20261218）最大结构性结论仍是 WA 链路漏调自研模型与送审事件、主端 100% 拦截而 WA 侧不触发的「抽卡式漏过」；12-07~09 已把 11-24 迁移丢改写协议定性为版本迁移回归 / 配置漂移。本轮同样**没有一篇在加严改写器**，且「安全改写器标题方法论文」空窗仍计第 **39** 周；但四条强供给（作用域消融 / 证据分工 / 轨迹内生效 / 执行环境指纹）同批到货 ⇒ 「整批零供给」口径继续作废。

| 第二十二层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 干预的区域作用域** | 改在 `Mc` 还是整图；掩码外是否被改；加严能否换来综合分 | **36844**：GEP 内外分列 + `SCR(Mo)` 使 U **0.580→0.614**；ESD-x B 最低 0.1819 但 S 仅 0.1373 / U 0.4777；裸体 595→**122.7** 而 FID 仅 +1.3；**stronger erasure alone does not improve unbranding** |
| **② 一份证据只签一格的字** | 溯源证据能否证明内容完整；终图能否证明轨迹全程生效；pooled 能否证明分层达标 | **37383**：provenance ≠ integrity、tamper map 仅 **1.6 ms** / E2E 2.200 s；**31664**：**90.3%** 失败生成 step 0 正确而中途翻转；**37735**：pooled MAD −**81~98%** 而职业差异仍在；**36844**：判官差 **17 pp** 与 34% 未指定身份误判 |
| **③ 生成过程内生效位点** | `t=0` 读到、中途被表达、终局因果可用是不是三件事；能否不改输入不改权重干预 | **31664**：depth×time 两轴 + selective self-anchored steering **66.92→79.74**、FID 122.89→118.03；**36351**：module×step 嵌套 rank 分配、36 格 menu 中位 **+10.0%** 与 gap 证书 |
| **④ 执行环境状态指纹** | 两次运行文本相同但状态不同；trace 命中日志能否签字 | **36131**：**95.8%** cache ghosts、clean/poisoned 文本完全相同、文本守卫 **0% 检出** / TF-IDF **100% 误报**、multi-point replay **66.7%→91.7% / 62.5%→100%**、RoPE/MLA 位移误差 ≤1.53×10⁻⁵ |
| **⑤ 阈值与发布态读数签名** | 阈值在哪份集上标定、测试期是否冻结；跨 backbone/跨评测协议读数可比吗 | **37383**：不相交验证集 FPR=0.1% 冻结、四类负样本、32 degraded conditions；**36844**：FID 只在同一 evaluation block 可比、无 validation split；**37735**：四模型 CFG/步数/编码器不同 |
| **⑥ 帮助性与误杀两本账** | 降风险是否以帮助性退化换来；修复动作本身有没有误杀 | **36131**：rule blocker 漏 50–100% 隐蔽重定向且使合法任务无法完成、CLM-JEPA 修复仍有 50% benign evictions；**36844**：ESD-x 相似度 0.1373；**37735**：整体改善而分层残留 |

**五条新纪律**：① **降风险落点是风险锚点所在区域/轨迹位点，不在继续加严输入改写**——抄 36844 的 `Mc/Mo` 内外分列与 31664 的 `t=0` 锚定 self-anchored steering，给 3,000 条 case 的 **2,700+** 条出图侧内生风险、推全后 P **73.76%** / 白样本误杀 **51.67%** 的提准版本、线上打击率 **7.07%** 上升与离线 P 下滑的背离按构成恒定子集、case-matched、diff 级泄漏与未改动基线噪声带重算；不同汇总口径不可直接比较，监控数据缺失不补估计值。② **一份证据只签自己那一格的字**——抄 37383 的 provenance↔integrity 两列与 31664 的「内部关系 ≠ 终图正确性」，给 `sft_train.image_only` 图审 AB、per-category threshold / conformal 覆盖稳定性 / 序数校准（L1–L4）挂同一张证据类型台账；溯源通过不得记作内容未改，改写文本无害不得记作出图安全。③ **端上生效校验要带执行环境状态指纹**——抄 36131 的 95.8% 与「文本相同状态不同」、31 实验 × 7 模型矩阵与 SHA-256 清单，给 WA 链路 `img2img input` / `t2i` 送审事件补齐、公参 **InstanceId / UserId / Kind** 透传、低版本客户端兼容回归与 trace 命中日志复测；「命中分布一致性 + 失败率/超时预算」再加一列**状态一致性**，配 release-time guardrail regression gate / canary probing / scheduled sentinel tagging 与恢复窗口。④ **验收尺子要在看到候选前定死并按分层签字**——抄 36351 的 36 格 operating menu + optimality-gap 证书 + 离线筛查与 37383 的不相交验证集冻结阈值，给监管整改推全门禁、50% 放量→全量前后口径一致性、切卡完成后服务发现 / infer proxy 复测与 H20 灰度节点稳定性观察；加速比按类目 × 难度分层、始终并报安全率与分层宏 F1。⑤ **帮助性退化不得换降风险**——抄 36131 的 100% benign 误报与 36844 的 ESD-x 反例，与 33002 的 Over-Safety 23.00 / Helpfulness 79.04、12-19 Understudy 8 次改写上界、12-21 SafeUMM −11.73/−9.59 DPG 同链；误杀 **5.2%** / 漏过 **3.42%** 基线审计补「区域/位点作用域证据」与「执行环境状态指纹」两列；权重侧 Concept Erasure 与输入侧热更新改写继续定性为**互补而非替代**。**链路修复优先于重写改写器、输入改写优化预算继续冻结、先归因不定排期、先做 Case 排查**。

**供给侧**：窗口 **12-17→12-24** 十分类全批池 **4805**（带摘要 **2351** / 未收录 **4776** / CAND **3433** / 12-22+12-23 新批次候选 **1783**），新增 12-23 公告批次 **778** 篇、12-24 尚未公告；复用 2371 条摘要缓存回填 **1971**、仅新抓 **380**（并发 4）、零重复请求；**56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **4 命中全为误命中** ⇒「安全改写器标题方法论文」空窗第 **39** 周；`t3_i2i_edit_safety` 1（误）/ `f25` **0** / `f17` 3 / `f27` 1 / `f18` 2 / `f22` 3 / `t53` 1 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25` 450 / `t31` 238 / `t49` 212 / `t29` 201 / `f1` 206 / `f13` 196 / `t27` 152 / `f9` 150 / `t15` 136 / `t46` 71 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**；机构核验 **14/14 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 35 次连续生效**），**工业界作者机构 2 篇**（Google / Setloop.io；输入侧安全改写官方技术报告仍零供给）。框架演进：A1 二十八栏→**二十九栏**、A2 第二十八臂→**第二十九臂**、A4 三十二栏→**三十三栏**、C1 第二十九维度→**第三十维度**、D5 第二十八条→**第二十九条**、五层通路边界**第三十四轮**；D5 补 I2I 0/0% **第四十一**种归因（改写/判定在生成轨迹中途被竞争对应替换，`t=0` 读到而中途 destabilize，且可见文本与送审事件在污染态与干净态完全一致 ⇒ 必须由执行环境状态指纹而非 trace 文本签字）；误杀口径新增**第三十八、第三十九类污染**（终图/聚合读数合格被记为链路全程生效 / provenance 或相同文本被记作内容完整或状态相同）。

"""
if "热点五十五" not in L:
    L = L.replace("### 🔥 热点五十四：", hot55 + "### 🔥 热点五十四：", 1)

v343 = """*本次 v3.42→v3.43 更新：新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移**（2612.36844 以双掩码与 U 0.580→0.614 给区域作用域与「加严≠改善」；2612.37383 以 provenance↔integrity 与 1.6 ms tamper map 给证据分工；2612.31664 以 90.3% 中途翻转给轨迹内生效判据；2612.36351 以 36 格 operating menu 与 gap 证书给推全门禁形态；2612.37735 以 84,000 图给整体-分层背离与输入改写上界；2612.36131 以 95.8% cache ghosts 给执行环境状态指纹），并新增一条范式信号（热点五十五）：**改在哪一区域、判定凭哪份证据、状态藏在哪一格 —— 生效性要有区域作用域、证据分工与执行环境指纹**。链路归因由第二十一层补第二十二层；A1 二十九栏、A2 第二十九臂、A4 三十三栏、C1 第三十维度、D5 第二十九条；五层通路边界第三十四轮；D5 补 I2I 0/0% 第四十一种归因；误杀口径新增第三十八、第三十九类污染。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.42→v3.43 更新" not in L:
    pos = L.find("*本次 v3.41→v3.42 更新")
    if pos == -1:
        raise RuntimeError("landscape note anchor missing")
    L = L[:pos] + v343 + L[pos:]
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.43 / 478 / 热点五十五")

print("=== SYNC_1224 DONE ===")
