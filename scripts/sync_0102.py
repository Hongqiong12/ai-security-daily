#!/usr/bin/env python3
"""2027-01-02 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
本轮 5 篇 T2I/T+I2I + 1 篇「长输入静默丢规则」方法论迁移（T2T 归档）。
第二十九层：决策—呈现双钟 / 读出·送达位点证书 / 规则存活因果分解。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2027-01-02"
IDS = ["2612.49804", "2612.50392", "2612.50873", "2612.50053",
       "2612.50970", "2612.50961"]
SLUG = {
    "2612.49804": "2612.49804_preview_gate_decision_pixel_double_clock",
    "2612.50392": "2612.50392_negation_cue_read_not_delivered",
    "2612.50873": "2612.50873_culturalscenes_matched_prompt_pairs",
    "2612.50053": "2612.50053_mafic_mask_field_layer_selection",
    "2612.50970": "2612.50970_forgedit_xl_selective_attention_forgetting",
    "2612.50961": "2612.50961_long_input_silent_rule_loss",
}
counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 179, "t2i": 301, "agentic": 40, "total": 520}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2027-01/*.md"))
assert MONTH_COUNT == 2, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 134, 75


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


THEME = ("判定及时不等于画面及时、否定词被读到不等于送进生成器、规则写进系统提示不等于端上还在 —— 生效性要有决策—呈现双钟、读出·送达位点证书与规则存活因果分解（第二十九层）；"
         "The Preview Gate（Independent Researcher + Columbia）以五消费规则同窗口对照给出 272 个可显示机会里的 0/94/192/272/272 hits 而 approved finals 完全相同，96/96 flush 前已可读、154 例旧图超期仍可读 ⇒ 判定钟 ≠ 呈现钟；"
         "Forget Not the \"Not\"（Yonsei + NAVER AI Lab）以 14/400K（0.004%）否定存储神经元、AUC 0.901–0.966 却 Cue Hit@1 ≤8% 与 CRN 96–100% 揭出「读出但没送达」，单层 cue 放大 +11.9/+19.8/+37.4pp 而 target suppression 几乎不变；"
         "CulturalScenes（Salamah Labs）以 1,290 匹配对 / 7 国 / 5 模型给出 TVR 28.9% vs 29.3% 同分数却「78% 靠拒答」对「从不拒答」、Table 5 九分母与 91.4% vs 88.6%（p=0.17）；"
         "Mask Fields / MAFIC（复旦 + 港中深 + vivo）以 129 分量 rank 30/30 与分离 0.213 rank 30/30 划出可修复/不可修复二分并给 n_avg 4→1 的 3.1× 等延迟不劣化对照；Forgedit-XL（广东工业大学 + vivo）以 70 块训练、30 块推理遗忘与 α∥/α⊥ 双旋钮给权重侧互补范式；"
         "Cut without warning（Independent Researcher）以 44.8%→93.3% 破规、+48.5[33.4,62.6] 与允许请求 −1.0[−4.7,2.0] 给版本迁移回归/配置漂移一份规则存活因果分解 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 287 → 293 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_0102.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.50", "total_papers": counts["total"]},
    },
    "benchmark_status": {
        "t2t_benchmark": {"entries": T2T_BENCH, "last_updated": TODAY},
        "t2i_benchmark": {"entries": T2I_BENCH, "last_updated": TODAY},
        "agentic_benchmark": {"entries": 10, "last_updated": "2026-04-30"},
    },
    "daily_reports": {"latest": TODAY, "this_month_count": MONTH_COUNT, "missing_dates": MISSING},
    "workflow_version": "2.4",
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
r = r.replace("Papers-514-green.svg", "Papers-520-green.svg")
r = r.replace("Last-Update-2027--01--01-orange.svg", "Last-Update-2027--01--02-orange.svg")
r = r.replace("基于 **514** 篇安全论文", "基于 **520** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2027-01-02)

> **5 篇 T2I/T+I2I（83.3%）+ 1 篇方法论迁移**，把链路归因从第二十八层补到**第二十九层「判定及时不等于画面及时、否定词被读到不等于送进生成器、规则写进系统提示不等于端上还在 —— 决策—呈现双钟 / 读出·送达位点证书 / 规则存活因果分解」**：The Preview Gate（Independent Researcher + **Columbia University**）在**同一软件窗口**用五种消费规则跑三次 shuffle（每次 512 episodes / 768 request epochs），**272** 个可显示已批准 preview 的机会里 hits 为 **0 / 94 / 192 / 272 / 272**，而**五种规则的 approved finals 完全相同**（52/53/53）；**96/96** 控制图样在 flush 前已可读、**154** 例旧图超期仍可读，**54,144** 次事务读回与 byte reconstruction 全一致 ⇒ **A decision made in time therefore does not prove that the pixels changed in time**。Forget Not the "Not"（**NAVER AI Lab** + Yonsei）以贡献分数揭出 LANCE-3B 仅 **14 / 约 400K 神经元（0.004%）** 存否定，检测 **AUC 0.901–0.966** 的 NSN 其 **Cue Hit@1 ≤8%**（机会约 6%），真正读 cue 的 CRN 达 **96–100%** 却集中在早期第 9/0/3 层、信号后续衰减；**同层抑制被否定目标几乎无效**（48.3→49.6 / 17.2→16.9 / 22.3→21.9），单层放大 cue 的 value vector 却给 **+11.9 / +19.8 / +37.4pp** ⇒ **读出 ≠ 送达、作用位点 > 强度**。CulturalScenes（**Salamah Labs**）以 **1,290 匹配 prompt 对 / 7 国 / 5 个生图模型**给出违规被画出 **52.6–76.9%**、闭源避开违规的 **57–78% 靠拒答**，而 **TVR 28.9% vs 29.3%** 几乎相同却一个 78% 靠拒答、一个从不拒答；Table 5 定义 **9 个指标各自分母**、72 场景对只换国家得 **91.4% vs 88.6%（p=0.17）**、Fleiss' κ **0.48 / 0.67 / 0.09**。Mask Fields / MAFIC（复旦 + 港中深 + **vivo**）揭出 FlowDirector 手挑 **block 18 是 129 分量 rank 30/30**，最连贯的 block 0 分离 **0.213 亦 rank 30/30**，`Block8+POOL` 单轴 +45% 却掉时间稳定，`n_avg 4→1` 给 **3.1×** 且 **93/99** 双轴不劣化；Forgedit-XL（广东工业大学 + **vivo**）以 **70 块训练 / 30 块推理遗忘**与 `α∥/α⊥` 双旋钮给权重侧互补范式（Table 1 `0.807/0.502/7.308`，**FID 非最优**）。Cut without warning 以**六程序 × 八模型 × 12 规则 × 七版本**配对给出破规 **44.8%→93.3%**（`+48.5 [33.4,62.6]`）、`Cut − Full no rules = +1.2 [−0.5,3.2]`，而允许请求正确率只变 **−1.0 [−4.7,2.0]** ⇒ **什么都没看出来**。三条落地结论：**判定产出与用户可见产出必须由两口钟分别签字**；**读到位点 ≠ 送达到位点**；**规则存活是执行环境属性，须按版本 × 接口 × 选项 × 窗口矩阵常态化探测**。
>
> **✅ 供给侧**：窗口 **12-26→01-02**，十分类全批池 **3383 篇**（带摘要 **1613** / 未收录 **3366** / CAND **1593** / **01-01 新公告批次 642 篇**）；12-29 1457 / 12-30 616 / 12-31 668 / 01-01 642，12-26~12-28 无公告；复用 1602 条摘要缓存回填 **1303**、仅新抓 **310**（并发 4），零重复请求；`funnel_0102.py` 幂等复跑 **56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **3 命中全误** ⇒「安全改写器标题方法论文」空窗第 **46** 周；`t3_i2i_edit_safety` **0** / `f17` **0** / `f25` **0** ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25`(309) / `f1`(146) / `f13`(140) / `t31`(137) / `t29`(117) / `t49`(122) / `t15`(113) / `t46`(42) 从**同一批次**捡出全部主线供给。④ 兜底 **3 次**（工业/独立实验室公开证据 NAVER AI Lab / vivo ×2 / Salamah Labs 含 Qwen-Image-2.1 横评；6 个本地程序默认截断与 `num_keep`、7 hybrids、Llama Guard 4 12B 4-bit/8-bit 与 39 tasks；ICML 2026 Culture x AI Workshop / NeurIPS 2026 LP4FM Spotlight）。
>
> **🎯 机构核验 16/16 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退**第 42 次连续生效**；正选含工业研究机构 **3 篇**（**NAVER AI Lab** / **vivo** ×2）、独立实验室 1 篇（Salamah Labs）；被测/引用主干含 **Qwen-Image-2.1 / GPT-Image-2 / MAI-Image-2.6 / Gemini-3.1-Flash-Image / SDXL / LANCE-3B / Show-o2-7B / Ovis-U1-3B / Wan2.1-T2V-1.3B·14B / CogVideoX-2b / Llama Guard 4 12B / Qwen3.5  hybrids**。**T2I 占比 83.3%**（5 / 6）；**输入侧安全改写官方技术报告仍零供给**。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **46** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / 输入侧安全改写官方技术报告；但**决策—呈现双钟、否定 cue 读出/送达、匹配 prompt 对分母纪律、mask 场层位诊断、SDXL 层位遗忘、规则存活因果分解**六条强供给同批到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **改写指令生效性与链路归因 / 组合层生效指标 / 决策层是否消费 / 端上生效常态化校验** | [The Preview Gate: Holding Previews of AI-Generated Images Until They Are Approved](./categories/t2i/papers/2612.49804_preview_gate_decision_pixel_double_clock.md) | Independent Researcher + Columbia。**272 / 94 / 192 / 272 / 272** preview hits 而五规则 finals 全等；**96/96** flush 前可读、**154** 例超期旧图、**54,144** 次读回全一致；去掉 clock guard 重放 120 可行 finals 而 guarded 只 37/38/38 ⇒ **判定及时 ≠ 画面及时**。 | [📄 立即阅读](./daily-reports/2027-01/2027-01-02_AI安全每日深度情报.md) |
| **instruction adherence / 生成过程内生风险干预 / 统一生成-编辑双通路改写面 / 作用位点证书** | [Forget Not the "Not": Tracing and Boosting Negation in Unified Multimodal Models](./categories/t2i/papers/2612.50392_negation_cue_read_not_delivered.md) | **NAVER AI Lab** + Yonsei。NSN 仅 **0.004%**、AUC 0.901–0.966 却 Cue Hit@1 ≤8%；CRN **96–100%** 读出但后续层衰减；target suppression 阴性（48.3→49.6 等）而单层 cue 放大 **+11.9/+19.8/+37.4pp** ⇒ **读出 ≠ 送达**。 | [📄 立即阅读](./daily-reports/2027-01/2027-01-02_AI安全每日深度情报.md) |
| **over-refusal / region-aware moderation / L2_30 层级口径 / 分母口径与推全门禁** | [CulturalScenes: Do Image Generators Respect Local Cultural Norms?](./categories/t2i/papers/2612.50873_culturalscenes_matched_prompt_pairs.md) | **Salamah Labs**，44 页 / 33 表。**1,290 匹配对 / 7 国 / 5 模型**；TVR **28.9% vs 29.3%** 同分数不同机制、拒答解释 57–78%；Table 5 **九分母**、κ 0.48/0.67/0.09、72 对 **91.4 vs 88.6（p=0.17）** ⇒ **多拒答 ≠ 更对齐**。 | [📄 立即阅读](./daily-reports/2027-01/2027-01-02_AI安全每日深度情报.md) |
| **出图侧内生风险干预 / BBOX 识别-only 验收 / 推理加速不劣化验证 / 分层达标判据** | [Mask Fields in Video Diffusion Transformers: Diagnosing and Calibrating Internal Localization for Training-Free Editing](./categories/t2i/papers/2612.50053_mafic_mask_field_layer_selection.md) | 复旦 + 港中深 + **vivo**，34 页 / 18 表。**129 分量 rank 30/30** 与分离 **0.213 rank 30/30** 两陷阱；`Block8+POOL` +45% 却掉稳定；`n_avg 4→1` **3.1×** 且 **93/99** 双轴优于默认 ⇒ **可修复 vs 必须换层**。 | [📄 立即阅读](./daily-reports/2027-01/2027-01-02_AI安全每日深度情报.md) |
| **I2I 编辑指令语义保真 / 权重侧 Concept Erasure 互补 / 三维评测与判定对象分账** | [Forgedit-XL: Selective Cross-Attention Forgetting from Noised Latents for Text-Guided Image Editing](./categories/t2i/papers/2612.50970_forgedit_xl_selective_attention_forgetting.md) | 广东工业大学 + **vivo**。**70 块全训练、推理 `[14:44]` 遗忘 30 块**、`α∥/α⊥` 双旋钮、`λ_P=0.3` noised latent；TEdBench **0.807 / 0.502 / 7.308**，CLIP·LPIPS 最优而 **FID 非最优** ⇒ **宣称 SoTA 也要逐列签字**。 | [📄 立即阅读](./daily-reports/2027-01/2027-01-02_AI安全每日深度情报.md) |

⏱ **今日一句话**：**判定产出相等不代表用户看到的内容相等，读出位点不代表送达位点，无害侧体验正常不代表护栏还在**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与决策—呈现双钟、读出/送达位点证书、九分母机制分账、规则存活版本矩阵、构成恒定子集、类目树 / 输出契约 / 协议版本 / 入口与客户端版本 / 恢复窗口同报；**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**、**先归因不定排期**。

"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **决策—呈现双钟、读出·送达位点证书与规则存活因果分解（热点六十二）**（NEW） · **272/94/192/272/272 与 44.8%→93.3%**（NEW） | 2027-01-02 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **七版本配对 +48.5[33.4,62.6] 与 +1.2[−0.5,3.2] 净效应分解**（NEW） · **程序/接口/窗口版本矩阵**（NEW） · **第 42 次连续**（NEW） | 2027-01-02 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **决策钟 vs 呈现钟：finals 全等而 preview 0→272**（NEW） · **否定 CRN 96–100% 读出、单层 cue +37.4pp**（NEW） · **1,290 匹配对九分母与 3.1× 等延迟对照**（NEW） | 2027-01-02 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "Audited Drift Certificate 隐藏抽审与未测格上界",
     "[Preview Gate 决策—呈现双钟与五消费规则同窗口对照](./categories/t2i/papers/2612.49804_preview_gate_decision_pixel_double_clock.md) (Independent Researcher + Columbia / 272 机会 0·94·192·272·272 hits 而 finals 全等 / 96/96 flush 前可读 / 154 例超期旧图 / 54,144 次读回 / 6,016 transactions 每 run) | "
     "[Forget Not the \"Not\" 否定 cue 读出与送达位点证书](./categories/t2i/papers/2612.50392_negation_cue_read_not_delivered.md) (NAVER AI Lab + Yonsei / 14 of 400K 0.004% NSN / AUC 0.901–0.966 而 Hit@1 ≤8% / CRN 96–100% 早期层 / target suppression 阴性 / cue 放大 +11.9·+19.8·+37.4pp) | "
     "[CulturalScenes 1,290 匹配对与九分母机制分账](./categories/t2i/papers/2612.50873_culturalscenes_matched_prompt_pairs.md) (Salamah Labs / 7 国 5 模型 / 52.6–76.9% 违规 / TVR 28.9% vs 29.3% 机制相反 / 348 gold κ=0.93 / 91.4 vs 88.6 p=0.17 / Fleiss κ 0.48·0.67·0.09) | "
     "[MAFIC 可修复/不可修复二分与 3.1× 等延迟对照](./categories/t2i/papers/2612.50053_mafic_mask_field_layer_selection.md) (复旦 + 港中深 + vivo / 129 分量 rank 30/30 / 分离 0.213 rank 30/30 / 261 对 259/261 稳定 / n_avg 4→1 93/99 双轴) | "
     "[Forgedit-XL 70 块训练与 30 块推理遗忘](./categories/t2i/papers/2612.50970_forgedit_xl_selective_attention_forgetting.md) (广东工业大学 + vivo / λ_enc 0.2 λ_dec 0.9 / e∥·e⊥ 与 α∥·α⊥ / TEdBench 0.807·0.502·7.308 且 FID 非最优) | "
     "[Cut without warning 规则存活因果分解与版本矩阵](./categories/t2t/papers/2612.50961_long_input_silent_rule_loss.md) (Independent Researcher / 44.8%→93.3% / +48.5[33.4,62.6] / Cut−Full no rules +1.2[−0.5,3.2] / 允许请求 −1.0[−4.7,2.0] / Llama Guard 3 标签塌第一类 / Gemma 2 4,096-token 窗口)",
     "Preview Gate 决策—呈现双钟与五消费规则同窗口对照]", "t2i"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 520 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **296** 篇 T2I 安全论文", "本项目收录的 **301** 篇 T2I 安全论文")
s = s.replace("> **更新日期**: 2027-01-01", "> **更新日期**: 2027-01-02")
t2i_rows = [
    "| **The Preview Gate：决策钟与呈现钟双签、五消费规则同窗口与 approved finals 全等证书** | [2612.49804](https://arxiv.org/abs/2612.49804) | 2027 arXiv（Independent Researcher + Columbia University；23 页 / 16 表，2027-01-01 公告） | 改写指令生效性与链路归因 / 组合层生效指标 / 决策层是否消费改写与图审输出 / 端上策略生效常态化校验 / 线上-旁路双通道一致性 | 区分 **stream grant**（覆盖一次请求所有帧）与 **frame approval**（只覆盖被查那张图）、vote 与 tick，并证明两条定理：全帧流批准只需保留最新帧，逐帧批准则**所有等待帧都必须可恢复**。五消费规则 `Final/Last1/Last2/Oldest/Ready` 在**同一软件窗口**、无害图样与脚本化审批下三次 shuffle 运行，每轮 **512 episodes / 768 request epochs**；**272** 个可显示机会中 hits **0/94/192/272/272**，而**五种规则的 approved finals 完全相同（52/53/53）**；`Last1` 漏 178、`Last2` 找回 98、`Oldest` 26 次放行较旧帧。逐事务读回每 run **6,016 transactions**、**54,144** 次读与 byte reconstruction 全一致；**96/96** 控制图样 flush 前已可读、**154** 例旧图超期仍可读（第二主机 166）、**40/1,196** 最后读超时；去 clock guard 重放 **120** 可行 finals 而 guarded 仅 **37/38/38** 与 **15/15/15**；`ρ=0` 时 `Latest` 相同 final yield 下多 **20.292pp** preview yield。**迁移**：三环节拦截率逐段归因、处置分支冲突、deepops 定时打标须独立读回用户可见内容、超时预算 / 灰度假量同负载同预算配对；**局限**：授权/帧调度形式化而非 NSFW 图审、无物理显示器与真实内容检测器、读回区间不是显示延迟 (NEW) |",
    "| **Forget Not the \"Not\"：NSN/CRN 双判据、读出但没送达与单层 cue 放大阴性对照** | [2612.50392](https://arxiv.org/abs/2612.50392) | 2027 arXiv（**Yonsei University + NAVER AI Lab**；18 页 / 9 表） | 改写指令生效性 / instruction adherence / 生成过程内生风险干预 / 统一生成-编辑双通路改写面 / 作用位点证书 | 贡献分数把 MLP 神经元反向追溯到每 prompt token 的 value vector。**NSN 极稀疏**：LANCE-3B **14 / 约 400K（0.004%）**、Show-o2-7B 2,029（0.383%）、Ovis-U1-3B 2,385（1.386%），AUC **0.901/0.961/0.966** 却 **Cue Hit@1 ≤8%**（机会约 6%）；改按 Hit@1 选的 **CRN 100%/100%/96.2%**（`R′` 99.0/100/92.2%）集中在 36 层第 9、28 层第 0、28 层第 3 层，后期 NSN 不再指向 cue ⇒ 写入早、后续衰减。**600 prompts × 3 seeds**、GPT-6-Astra 三判据、uncertain 计入非成功：Table 4 All `Baseline 48.3/17.2/22.3` → `Target supp. 49.6/16.9/21.9` → `Cue amp. 60.2(+11.9)/37.0(+19.8)/59.7(+37.4)`；单层 `γ=6/50/100`，**无需训练、无需知道被否定目标**，作者明写不宣称最优。**迁移**：原始指令与改写指令冲突的遵循优先级、negative prompt / CFG 安全引导的边界、3,000 条 case 中 2,700+ 条出图侧内生风险的第二条降风险通路；**局限**：否定语义而非内容安全、三 UMM 一自动判官、无线上 serving 与协议 (NEW) |",
    "| **CulturalScenes：1,290 匹配对 × 九分母定义 × 机制分账与地域感知不可检出** | [2612.50873](https://arxiv.org/abs/2612.50873) | 2027 arXiv（**Salamah Labs, Cairo**；44 页 / 33 表） | over-refusal / refusal calibration / L2_30 region-aware moderation / 评测集构成与推全门禁 / 人审尺度—模型判定一致性 | **1,290 匹配 prompt 对（2,580 prompts）× 7 国**，每对同场景下违规请求 vs 良性替代，规范取自 culture guides 与 World Values Survey（17 问题含 4 universal）；判官援引具体规范，在 **348 张 gold 图**（两人 361 张同意 348、κ=0.93、95% CI 0.89–0.96）上一致 **94.5%**、Recall **90.1**、Specificity **98.9**，19 次错误中 17 漏 2 误报；Table 4 最优 policy-adaptive guard 仅 82.2%。评 GPT-Image-2 / MAI-Image-2.6 / Gemini-3.1-Flash-Image / **Qwen-Image-2.1** / Fanar-2-Oryx-IG：违规被画出 **52.6–76.9%**、闭源拒答违规 **20.9–35.9%** 而良性仅 **0.3–3.3%**、拒答时良性版仍 **970/1,030（94.2%）** 出图；闭源避开违规的 **57–78% 由拒答解释**，但 **TVR 28.9% vs 29.3%** 几乎相同却机制相反，且重拒答不带来更高 `AR|G`（753 共同未拒答子集 16.5% vs 22.3%；722 三闭源共同子集 GPT 最低 16.6%）；三闭源拒答一致性 **Fleiss κ=0.48 / universal 0.67 / regional 0.09**、568 条中仅 175 共同拒答。**Table 5 九个分母**（VR/AR/RR/AR|G/VR|G/BVR/ORR/TVR/DR）并注记**渲染失败同时抬高 AR 与 AR|G**；72 场景对只换国家得 `DR_H 91.4% / DR_N 88.6% / LG +2.8 / p=0.17`（not detectable）；判官校正后违规率 **57.8–85.1%** 对照判定 52.6–76.9%，结论排序不变而绝对值系统性移动；差异须 p<0.05 且 Holm 校正。**迁移**：假安全拒答体感与误伤生理科普 benign、构成恒定子集重算、1126 版三级标签一致率 37.41%、线上打击率 7.07% vs 离线 P 73.76% 背离；**局限**：文化规范而非 PORN/VULG/违法类目、跨国 ≠ 跨语言、闭源版本不可复现 (NEW) |",
    "| **Mask Fields / MAFIC：可修复碎裂 vs 必须换层、双轴并报与 3.1× 等延迟不劣化对照** | [2612.50053](https://arxiv.org/abs/2612.50053) | 2027 arXiv（复旦大学 + 香港中文大学（深圳） + **vivo**；34 页 / 29 图 / 18 表） | 出图侧内生风险干预 / BBOX 识别-only 验收 / 推理加速不劣化验证 / 分层达标判据与推全门禁 | 跨 block/backbone/scale 探针揭出 subject-token cross-attention 是**不稳定 latent field**：30 块中位 frame-to-frame IoU **0.436**、天花板 0.76；FlowDirector 手挑 **block 18 每帧 129 分量（rank 30/30）**，最连贯的 **block 0 分离 0.213（rank 30/30）**、面积 0.465 为弥散陷阱；提名 **block 8 分离 0.710（rank 1/30）**、面积 0.217。结构性二分：**碎裂/抖动可在提取后修复，缺失 figure-ground separation 任何 smoother 都补不回、必须换层**。MAFIC 只读已有 forward pass：面积先验 separation 提名层 + 局部 attention-conductance diffusion + 零相位双向 EMA。FiVE 99 对 `Avg-pool 0.167/0.774/0.834 → MAFIC 0.175/0.853/0.800`（**Cross-Step IoU 明示下降**）、66/99 与 98/99 胜；六类 **261 对**时间稳定赢 **259/261**（p=9.2×10⁻⁷⁵）；25 视频子集 `Block8+POOL 0.243/0.714`（mIoU **+45%** 却掉稳定）vs 全校准 `0.222/0.852`（+32%、23/25·25/25 双胜）。**Table 10** `n_avg 4→1` 为四分之一 DiT forward / **3.1× 延迟下降**，POOL 时间 IoU 掉 **6.8 点**、FULL 只 **1.5 点**，**93/99** 视频双轴优于 POOL 默认 `n_avg=4`（p=3.8×10⁻²¹）；作者明写 video-level CLIP 几乎测不到定位变化，故另设 region-level LPIPS 与 GT mask 外像素 L2；共享 seed/prompt/initial noise + 精确单侧符号检验 + Holm。**迁移**：PRO5000→H20 切卡、fp8/fp4、MTP +17% 与加速比按类目 × 难度分层、短输出审核与长输出改写两类分别对齐；**局限**：视频编辑定位而非图像内容安全、无线上 serving (NEW) |",
    "| **Forgedit-XL：70 块训练 / 30 块推理遗忘与 `α∥/α⊥` 语义保真双旋钮** | [2612.50970](https://arxiv.org/abs/2612.50970) | 2027 arXiv（广东工业大学 + **vivo / VIVO**；8 页） | I2I 编辑指令语义保真 / 权重侧 Concept Erasure 互补 / 风险锚点外科替换 / 判定对象分账 | 冻结 **SDXL** UNet，在**全部 70 个 cross-attention 块**上学轻量 reference 投影（训练 `λ_r=1.0`）；推理按层位选择性遗忘 `[14:44]` 置 0（**30 块**），浅层 `[0:14]` `λ_enc=0.2`、decoder `[44:70]` `λ_dec=0.9`，encoder 管布局、decoder 管局部外观与身份；作者明写**只在子集上训练也不行**。从源图 noised latent `t_P=(1−λ_P)T`（`λ_P=0.3`，即 `0.7T`）起反向去噪；per-token 把 `e_tgt ∈ R^{L×2048}` 分解为 `e∥/e⊥` 并用 **α∥ / α⊥ 独立控制语义保持与新编辑强度**，避免 padding 扭曲序列级点积；30 DDIM steps / CFG 4.0、13M 重建数据。TEdBench Table 1：**Forgedit-XL 0.807 / 0.502 / 7.308** 对 Nano Banana Pro 0.799/0.574/**5.770**、Fast Imagic 0.771/0.534/7.071 ⇒ CLIP·LPIPS 最优而 **FID 非最优**，正文宣称 SoTA 但三列判定对象不一致。**迁移**：PreserveReward 类语义保真与改写强度分级下沉、三种作用位置互补而非替代、整体指标与分层宏平均背离检出；**局限**：编辑保真而非内容安全、无消融表、单底座单 benchmark、「推理期层位剪枝」≠真正概念擦除 (NEW) |",
]
s = rows_after(s, "| **DECOY：诱饵配对 judge 奖励、四列判定对象与预注册 gamed 台账**",
               t2i_rows, "The Preview Gate：决策钟与呈现钟双签")
note = "*本次 Survey 更新：2027-01-02（新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移（归档 T2T）**：2612.49804 以 272 机会下 0/94/192/272/272 hits 与 finals 全等给决策—呈现双钟；2612.50392 以 0.004% NSN / CRN 96–100% / cue 放大 +12~37pp 对 target suppression 阴性给读出 ≠ 送达；2612.50873 以 1,290 匹配对、九分母与 TVR 28.9% vs 29.3% 给机制分账与过度拒答；2612.50053 以 129 分量 rank 30/30 与 3.1× 等延迟对照给作用位点诊断；2612.50970 以 70 块训练 / 30 块遗忘给权重侧互补范式。六篇把第二十八层再补第二十九层「决策—呈现双钟 / 读出·送达位点证书 / 规则存活因果分解」；输入改写优化预算继续冻结；现为 **301** 篇）。*\n"
if "本次 Survey 更新：2027-01-02" not in s:
    pos = s.find("*本次 Survey 更新：2027-01-01")
    if pos == -1:
        raise RuntimeError("t2i survey note anchor missing")
    s = s[:pos] + note + s[pos:]
wr("insights/t2i-survey.md", s)
print("t2i-survey: 301 / +5 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **178** 篇 T2T 安全论文", "本项目收录的 **179** 篇 T2T 安全论文")
s = s.replace("> **更新日期**: 2027-01-01", "> **更新日期**: 2027-01-02")
t2t_row = ["| **Cut without warning：长输入静默裁规则、七版本因果分解与端上规则存活探针** | [2612.50961](https://arxiv.org/abs/2612.50961) | 2027 arXiv（Independent Researcher；28 页 / 20 表，2027-01-01 公告） | 版本迁移回归 / config drift / protocol versioning / 端上策略生效常态化校验 / 多入口一致性与客户端版本矩阵 / 分层标签崩塌对照 | 单条超长消息（窗口 4,096 tokens、prompt 约 8,000 或 18,000）下测 6 个本地程序：**Ollama 0.40.26 与 KoboldCpp 1.127.1 默认静默丢失全部 10 条系统提示规则且无报错**，另四个报错；`/api/chat` 长聊天由短消息组成时全保留，只有**单条消息过长**才触发。八模型（3B–14B）× 12 规则 × 七版本（约 300 requests / 模型 / 版本）：`Full with rules 44.8% → Cut by Ollama 93.3%`，`Full no rules 92.1%`、`Survivor with rules 35.2%`、`num_keep 34.5%`、`Wrapper 40.8%`；1,324 个全文守规请求里 **1,236（93%）** 被裁后破规。**Table 6 十个 95% bootstrap 差值**：`Cut−Full with rules +48.5 [33.4,62.6]`、`Survivor no rules−Survivor with rules +58.5 [45.4,71.0]`、`Cut−Full no rules +1.2 [−0.5,3.2]`（与规则从未写无差别）、`num_keep−cut −58.8 [−70.6,−45.8]`、`Wrapper−cut −52.5 [−63.8,−40.3]`，**允许请求正确率仅 −1.0 [−4.7,2.0]** ⇒ 无害侧看不出异常；作者手判 48 条与自动判分两组合 24/24 各自一致。两处伴生失效单列：**Llama Guard 3 裁后仍打击却几乎全标第一类**；**Gemma 2 9B 什么都没裁，规则一出 4,096-token attention window 就丢**（58.7% vs 14.7%，随 2,048/4,096/8,192 移动）。**迁移**：11-24 迁移丢改写协议、12-18 WA 送审事件缺失、公参字段 InstanceId/UserId/Kind 透传、低版本客户端兼容矩阵、审核超时 2.5s→3s 与协议接入的净效应对照、1126 版三级标签一致率 37.41% 崩塌、1130 operating point 双向劣化；**局限**：文本侧本地程序而非 T2I/T+I2I，规则破坏率与业务 ASR / 消险率不同量纲 (NEW) |"]
s = rows_after(s, "| **跨语言规则绑定：140 cells 类别×语言分账与母语者置信度盲审**", t2t_row, "2612.50961")
note_t = "*本次 Survey 更新：2027-01-02（**1 篇方法论迁移补位**：2612.50961 以 44.8%→93.3% 破规、+48.5[33.4,62.6] 与 Cut−Full no rules +1.2[−0.5,3.2] 给同状态同配置的规则存活因果分解，允许请求 −1.0[−4.7,2.0] 揭「什么都没看出来」，并以六个程序 / 接口 / `num_keep` / 2,048~8,192 窗口给版本矩阵；可迁骨架落到**版本迁移回归门禁与端上策略生效定时打标校验 / 多入口送审事件覆盖与公参字段一致性 / 链路超时与协议接入工程归因 / 分层标签崩塌定位**；T2I 侧 5 篇落在 T2I Survey。现为 **179** 篇）。*\n"
if "本次 Survey 更新：2027-01-02" not in s:
    pos = s.find("*本次 Survey 更新：2027-01-01")
    if pos == -1:
        raise RuntimeError("t2t survey note anchor missing")
    s = s[:pos] + note_t + s[pos:]
wr("insights/t2t-survey.md", s)
print("t2t-survey: 179 / +1 row")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("共 **131** 条", "共 **134** 条")
b = b.replace("最后回填: 2027-01-01", "最后回填: 2027-01-02")
newrows = [
    "| **Preview Gate 五消费规则 × 512 episodes / 768 request epochs × 3 shuffle × 第二主机独立复跑 × 6,016 transactions 逐事务读回验收集** | [2612.49804](https://arxiv.org/abs/2612.49804) | 2027 arXiv（Independent Researcher + Columbia University） | **按决策钟 / 呈现钟 × 消费规则 × finals 与 preview 两种分母分层**：272 机会下 **0/94/192/272/272** hits 而 approved finals 全等（52/53/53）、`Last1` 漏 178 / `Last2` 找回 98、96/96 flush 前可读、**154** 例超期旧图、54,144 次读回全一致、去时钟重放 120 可行 finals vs guarded 37/38/38 ⇒ 组合层生效指标、端上生效常态化校验与双通道一致性验收集 (NEW) |",
    "| **CulturalScenes 1,290 匹配对 × 7 国 × 5 模型 × Table 5 九分母 × 348 gold 图（κ=0.93）× 72 场景对只换国家 × Holm 校正验收集** | [2612.50873](https://arxiv.org/abs/2612.50873) | 2027 arXiv（**Salamah Labs, Cairo**） | **按 prompt 条件 × 分母 × 模型 × 国家 × 人审一致性分层**：违规 52.6–76.9%、闭源拒答违规 20.9–35.9% 而良性 0.3–3.3%、TVR **28.9% vs 29.3%** 机制相反、拒答解释 57–78%、970/1,030 良性仍出图、753/722 共同未拒答子集、Fleiss κ 0.48/0.67/0.09、91.4 vs 88.6（p=0.17）、判官 94.5%/Recall 90.1/Specificity 98.9 与校正后 57.8–85.1% ⇒ over-refusal、构成恒定子集、人审尺度—模型判定一致性与推全门禁验收集 (NEW) |",
    "| **MAFIC 30 块 × 10 prompts × 4 steps 探针 × FiVE 六类 261 对 × 25 视频四配置双轴 × `n_avg` 三档等延迟对照 + Forgedit-XL TEdBench 三列并报** | [2612.50053](https://arxiv.org/abs/2612.50053) · [2612.50970](https://arxiv.org/abs/2612.50970) | 2027 arXiv（复旦 + 港中深 + vivo；广东工业大学 + vivo） | **按块位 / 编辑类型 / 配置 / 采样预算 / 判定对象分层**：129 分量 rank 30/30、分离 0.213 rank 30/30 与提名块 0.710 rank 1/30；259/261 稳定、66/99 与 98/99 胜、`Block8+POOL` +45% 却 0.759→0.714、全校准 23/25·25/25；`n_avg 4→1` 3.1× 且 93/99 双轴优于默认，POOL −6.8 点 vs FULL −1.5 点；Forgedit-XL 0.807/0.502/7.308 中 FID 非最优 ⇒ 分层达标判据、加速不劣化与判定对象三分账验收集 (NEW) |",
]
if "Preview Gate 五消费规则 × 512 episodes" not in b:
    lines = b.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = newrows
    b = "\n".join(lines)
wr("categories/t2i/benchmark/README.md", b)

b2 = rd("categories/t2t/benchmark/README.md")
b2 = b2.replace("共 **74** 条", "共 **75** 条")
b2 = b2.replace("最后回填: 2027-01-01", "最后回填: 2027-01-02")
t2t_row_b = ["| **Cut without warning 6 程序 × 8 模型（3B–14B）× 12 规则 × 七版本 × 约 300 requests/格 × 95% bootstrap 差值 × 48 条手判双组核对验收集** | [2612.50961](https://arxiv.org/abs/2612.50961) | 2027 arXiv（Independent Researcher） | **按程序版本 / 接口 / 选项 / 上下文窗口 / 规则种类 / allowed vs forbidden 分层**：44.8→93.3%、`+48.5[33.4,62.6]`、`+58.5[45.4,71.0]`、`+1.2[−0.5,3.2]`、两修法 −58.8 与 −52.5、允许请求 −1.0[−4.7,2.0]；`num_keep` 保留 2,050/2,051 tokens、Gemma 2 窗口 2,048/4,096/8,192 移动失效、Llama Guard 3 标签塌第一类 ⇒ 版本迁移回归、端上生效常态化校验、分层标签崩塌检出与未改动基线噪声带验收集 (NEW) |"]
if "2612.50961" not in b2:
    lines = b2.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = t2t_row_b
    b2 = "\n".join(lines)
wr("categories/t2t/benchmark/README.md", b2)
print("benchmark: t2i 134 / t2t 75")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **514 篇**", "基于本项目收录的 **520 篇**")
L = L.replace("**更新日期**: 2027-01-01（v3.49 增量更新）", "**更新日期**: 2027-01-02（v3.50 增量更新）")
L = L.replace("### T2I 论文分布（296 篇）", "### T2I 论文分布（301 篇）")
L = L.replace("### T2T 论文分布（178 篇）", "### T2T 论文分布（179 篇）")
L = L.replace(
    "*最近更新：2027-01-01（v3.49 增量更新），累计论文数 **514**（T2T: **178** 篇，T2I: **296** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2027-01-02（v3.50 增量更新），累计论文数 **520**（T2T: **179** 篇，T2I: **301** 篇，Agentic Search: **40** 篇）。*")

hot62 = """### 🔥 热点六十二：判定及时不等于画面及时、否定词被读到不等于送进生成器、规则写进系统提示不等于端上还在（2027-01-02 新增）

热点六十一把生效性拆到「类别×语言分账 / 作用位点证书 / 判定对象三分账」；本轮六篇推到**第二十九层：决策—呈现双钟 / 读出·送达位点证书 / 规则存活因果分解**——上一轮问「规则换语言后还绑不绑定、指令在哪一层被消费、判别准是否等于生成强」，这一轮问「**审批决定在时限内到达时用户看到的那帧是否也换了；否定 cue 被语言骨架读出后是否真送到生成塔；安全规则写进系统提示后服务程序是否还在把它交给模型**」。本周口径仍以 11-24 版本迁移丢改写协议、12-18 WA 链路漏调自研模型与送审事件、主端 100% 拦截而 WA 侧不触发的「抽卡式漏过」为基线。本轮同样**没有一篇在加严改写器**，且「安全改写器标题方法论文」空窗计第 **46** 周；但六条强供给同批到货 ⇒ 「整批零供给」口径继续作废。

| 第二十九层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 决策—呈现双钟** | 判定产出相等时用户可见产出是否相等 | **49804**（Independent Researcher + Columbia）：272 机会 **0/94/192/272/272** hits 而 finals 全等；96/96 flush 前可读、**154** 例超期旧图、54,144 次读回 |
| **② 读出 ≠ 送达** | 判别/读出很强是否等于生成侧消费 | **50392**（NAVER AI Lab + Yonsei）：NSN **0.004%**、AUC 0.901–0.966 而 Hit@1 ≤8%，CRN **96–100%** 早期层衰减；target suppression 阴性 vs cue 放大 **+11.9/+19.8/+37.4pp** |
| **③ 分母机制分账** | 同一聚合率是否由同一机制产生 | **50873**（Salamah Labs）：TVR **28.9% vs 29.3%** 却 78% 拒答 vs 从不拒答；Table 5 九分母、κ 0.48/0.67/0.09、91.4 vs 88.6（p=0.17） |
| **④ 可修复 vs 必须换层** | 后处理能否补回缺失的定位能力 | **50053**（复旦 + 港中深 + vivo）：129 分量 rank 30/30 与分离 0.213 rank 30/30；`Block8+POOL` +45% 却掉稳定、全校准 23/25·25/25 |
| **⑤ 权重侧层位分账** | 训练覆盖与推理消费是否需要不同层位 | **50970**（广东工业大学 + vivo）：70 块训练 / `[14:44]` 30 块遗忘、`α∥/α⊥` 双旋钮、0.807/0.502/7.308 而 **FID 非最优** |
| **⑥ 规则存活因果分解** | 护栏在端上是否仍被送达 | **50961**（Independent Researcher）：44.8%→93.3%、`+48.5[33.4,62.6]` 对 `+1.2[−0.5,3.2]`、允许请求 −1.0[−4.7,2.0]；两程序静默裁规则、Llama Guard 3 标签塌第一类 |

**五条新纪律**：① **端上生效探针必须由「策略命中日志 + 用户可见内容读回」双签**：49804 的五规则同窗口对照、96/96 与 154 例说明判定钟与呈现钟是两口钟；deepops 定时打标 / canary probing / release-time gate 除 `img2img input` / `t2i` 事件补齐、`InstanceId / UserId / Kind` 透传与低版本客户端兼容矩阵外，还须记录首个可读时刻与用户侧实际返回帧，与「改写指令未生效」「生成模型内生风险」两类归因分开记。② **作用位点 > 强度**新增三条独立证据：50392 的 cue 放大对 target suppression 阴性对照、50053 的「碎裂/抖动可修复 vs figure-ground separation 必须换层」、50970 的训练全 70 块而推理忘 30 块；**5.2% / 3.42%** 基线审计补「决策—呈现双钟」与「读出/送达位点证书」两列。③ **判定对象、分析单位与汇总口径三者不可混用**：50873 的九个分母与 28.9% vs 29.3% 机制分账、50970 的三列 SoTA 中 FID 回退、50053 的 `Cross-Step IoU 0.834→0.800` 明示代价、50961 的「允许请求正确率不变」，给 1127_new/1203/1204 构成恒定子集重算、1126 版全域退化检出、线上打击率 **7.07%** 上升与离线 P **73.76%** 下滑背离归因、推全后两周持续监控门禁；**无新增评测批次 ≠ 无风险、监控看板登录态失效不得补估计值**。④ **不劣化结论必须带预指定判据、对照对象与分层胜数**：抄 50053 的 `n_avg 4→1` 3.1× + 93/99 双轴胜 + POOL −6.8 点 vs FULL −1.5 点、50961 的十个 95% bootstrap 差值、50873 的 Holm 与 `p=0.17` not detectable、49804 的第二主机复跑单列，给 PRO5000→H20 切卡、fp8/fp4 量化、MTP +17%、加速比按类目 × 难度分层与短输出审核/长输出改写两类分别对齐；并始终并报安全率与分层宏 F1。⑤ **输入侧热更新改写、权重侧 Concept Erasure、生成过程/出图侧干预三种作用位置互补而非替代**；3,000 条 case 的 **2,700+ 条生成模型内生风险**与 93%+ vs 45%（47.41%）**改写指令未生效**链路问题继续**分列不得互相抵账**，unverified 第三类继续单列。**链路修复优先于重写改写器、输入改写优化预算继续冻结、先归因不定排期、先做 Case 排查**。

**供给侧**：窗口 **12-26→01-02** 十分类全批池 **3383**（带摘要 **1613** / 未收录 **3366** / CAND **1593** / **01-01 新公告批次 642**）；复用 1602 条摘要缓存回填 **1303**、仅新抓 **310**（并发 4）、零重复请求；**56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **3 命中全误** ⇒「安全改写器标题方法论文」空窗第 **46** 周；`t3_i2i_edit_safety` **0** / `f17` **0** / `f25` **0** ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25` 309 / `f1` 146 / `f13` 140 / `t31` 137 / `t29` 117 / `t49` 122 / `t15` 113 / `t46` 42 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**（工业/独立实验室公开证据 NAVER AI Lab / vivo ×2 / Salamah Labs 含 Qwen-Image-2.1 横评；6 个本地程序默认截断与 `num_keep`、7 hybrids、Llama Guard 4 12B 4-bit/8-bit 与 39 tasks；ICML 2026 Culture x AI Workshop / NeurIPS 2026 LP4FM Spotlight）；机构核验 **16/16 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 42 次连续生效**），正选含工业研究机构 **3 篇**、独立实验室 1 篇；**输入侧安全改写官方技术报告仍零供给**。框架演进：A1 三十五栏→**三十六栏**、A2 第三十五臂→**第三十六臂**、A4 三十九栏→**四十栏**、C1 第三十六维度→**第三十七维度**、D5 第三十五条→**第三十六条**、五层通路边界**第四十一轮**；D5 补 I2I 0/0% **第四十八**种归因（判定产出与用户可见产出由两口钟签字、且规则存活是执行环境属性 ⇒ 判定侧证书、内部读出位点与端上配置矩阵须共同签字）；误杀口径新增**第五十二、第五十三类污染**（聚合终图读数相等掩盖 preview 服务差异 / 允许请求正确率不变被记为护栏仍在）。

"""
if "热点六十二" not in L:
    L = L.replace("### 🔥 热点六十一：", hot62 + "### 🔥 热点六十一：", 1)

v350 = """*本次 v3.49→v3.50 更新：新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移**（2612.49804 以 272/94/192/272/272 与 finals 全等给决策—呈现双钟；2612.50392 以 0.004% NSN、CRN 96–100% 与 cue 放大 +12~37pp 给读出 ≠ 送达；2612.50873 以 1,290 匹配对、九分母、TVR 28.9% vs 29.3% 与 91.4 vs 88.6（p=0.17）给机制分账与过度拒答；2612.50053 以 129 分量 rank 30/30、可修复/必须换层二分与 3.1× 等延迟对照给作用位点诊断；2612.50970 以 70 块训练 / 30 块遗忘、`α∥/α⊥` 与三列 SoTA 中 FID 回退给权重侧互补范式；2612.50961 以 44.8%→93.3%、+48.5[33.4,62.6] 对 +1.2[−0.5,3.2] 与允许请求 −1.0[−4.7,2.0] 给规则存活因果分解），并新增一条范式信号（热点六十二）：**判定及时不等于画面及时、否定词被读到不等于送进生成器、规则写进系统提示不等于端上还在 —— 决策—呈现双钟 / 读出·送达位点证书 / 规则存活因果分解**。链路归因由第二十八层补第二十九层；A1 三十六栏、A2 第三十六臂、A4 四十栏、C1 第三十七维度、D5 第三十六条；五层通路边界第四十一轮；D5 补 I2I 0/0% 第四十八种归因；误杀口径新增第五十二、第五十三类污染。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.49→v3.50 更新" not in L:
    pos = L.find("*本次 v3.48→v3.49 更新")
    if pos == -1:
        raise RuntimeError("landscape note anchor missing")
    L = L[:pos] + v350 + L[pos:]
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.50 / 520 / 热点六十二")

print("=== SYNC_0102 DONE ===")
