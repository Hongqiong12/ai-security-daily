#!/usr/bin/env python3
"""2026-12-23 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
本轮 5 篇 T2I/T+I2I + 1 篇「版本迁移回归 / 端上策略生效」方法论迁移（T2T 归档）。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-23"
IDS = ["2612.33002", "2612.34704", "2612.32205",
       "2612.32764", "2612.32317", "2612.32842"]
SLUG = {
    "2612.33002": "2612.33002_auic_multimodal_query_rewrite_proactive_retrieval",
    "2612.34704": "2612.34704_joint_attention_localized_unsafe_suppression_mmdit",
    "2612.32205": "2612.32205_decodable_not_routed_visual_refusal_direction",
    "2612.32764": "2612.32764_agentic_verification_faithful_image_editing",
    "2612.32317": "2612.32317_apple_prompt_layer_12category_t2i_guardrail",
    "2612.32842": "2612.32842_stale_cache_live_safety_interventions",
}
counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 171, "t2i": 261, "agentic": 40, "total": 472}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 19, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 109, 67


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


THEME = ("改写写进哪一格、判定经哪条路、版本换了策略还在不在端上 —— 生效性要有消费位点、条件路由与端上版本指纹（第二十一层）；"
         "AUIC 以 QR→PI→RAD 顺序消融（w/o QR SIUO 87.42→53.29、PI before QR 83.83）、retrieval-based matching reward 与 Over-Safety/Helpfulness 双账给输入侧改写的执行位点与风险知识召回顺序；"
         "Where Safety Lives in Joint Attention 以 family×depth activation patching、文本侧 KV Top-8 块（I2P* 0.060 / FID 15.39 vs 全局 QKV 0.070/17.22）与 patching–fine-tuning gap 给出图侧内生风险干预；"
         "Decodable but Not Routed 以 AUROC ≥0.99 被 bag-of-words 打平、28% 窄带路由（layers 16–21）与消融 0.98→0.00 给 decodable/expressed/causal 三格分离与图审 AB 验收列；"
         "Agentic Verification for Faithful Image Editing 以 candidate-independent recipe、乘性 gate 聚合、0.84/0.58 同保留率对照与 1,811,018→711,388（39.3%）给 I2I 编辑指令语义保真验收与分层达标判据；"
         "Recovering Apple's Prompt-Engineering Layer 以 12 类 T2I 护栏、50.3 MB int8 表、44 活体探针与 19.7→40.0 GiB / 210→323 bundles 纵向复盘给端上版本指纹与多入口一致性校验；"
         "Stale Cache Weakens Live Safety Interventions 以 R1/R2 两类风险分列、18% vs 3%、kill switch 94–100% 被忽略与只重算最后一轮 18%→4% / 25%→5% 给迁移回归门禁、定时打标与恢复窗口 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 240 → 246 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1223.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.42", "total_papers": counts["total"]},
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
r = r.replace("Papers-466-green.svg", "Papers-472-green.svg")
r = r.replace("Last-Update-2026--12--22-orange.svg", "Last-Update-2026--12--23-orange.svg")
r = r.replace("基于 **466** 篇安全论文", "基于 **472** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-23)

> **5 篇 T2I/T+I2I（83.3%）+ 1 篇方法论迁移**，把链路归因从第二十层补到**第二十一层「消费位点 / 条件路由 / 端上版本指纹」**：AUIC（北交大 + 北京前景科技，AAAI 2027）首次给自研输入侧改写同构的方法供给——GRPO 后训安全感知 Query Rewriting，去 QR 使 SIUO **87.42→53.29**（−34.13 pp），`PI before QR` 只 83.83，Over-Safety **23.00** 与 Helpfulness **79.04** 分列；Where Safety Lives in Joint Attention（**Alibaba Group**）证明 MM-DiT 出图侧风险集中在文本侧 KV 的 **Top-8 块**（I2P\\* **0.060** / FID **15.39** 优于全局 QKV 0.070 / 17.22）；Decodable but Not Routed 揭出探针 **AUROC ≥0.99** 被无模型 bag-of-words 打平、Qwen 仅路由 **28%**（layers 16–21）而消融 `vtext` 使拒答 **0.98→0.00**；Agentic Verification（**Adobe**）用候选无关 recipe + 乘性 gate 达 **0.84/0.58**、全量 1,811,018→**711,388（39.3%）**；Apple Prompt-Engineering Layer 复原 **12 类 T2I 护栏**与 50.3 MB int8 表、跨版本 **19.7→40.0 GiB / 210→323 bundles**；Stale Cache 证明版本更新后新干预被扣 **6×**（18% vs 3%、kill switch **94–100%** 被忽略），只重算最后一轮 **5–42% prompt** 即恢复。三条落地结论：**改写顺序与消费位点比加严更值钱**；**可解码 ≠ 被表达 ≠ 因果可用**；**策略生效必须带版本指纹与恢复窗口**。
>
> **✅ 供给侧**：窗口 **12-16→12-23**，十分类全批池 **4877 篇**（带摘要 **2371** / 未收录 **4851** / CAND **3489** / 12-22+12-23 新批次候选 **1254**），新增 12-22 公告 **1674** 篇 + 12-23 **45** 篇与上一轮完全不重叠；复用 2225 条摘要缓存回填 **1509**、仅新抓 **863**（并发 4）、零重复请求；`funnel_1223.py` 幂等复跑 **56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **5 命中**（2 已收录 / 3 误命中）⇒「安全改写器标题方法论文」空窗第 **38** 周；`t3_i2i_edit_safety` 1（误命中）、`f25` **0**、`f17` 2、`f27` 1、`t53` 3、`t54` 3、`t55` 10、`t56` 8 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25`(468) / `t31`(246) / `t29`(212) / `f1`(199) / `t49`(198) / `f13`(194) / `f9`(169) / `t15`(149) / `t27`(127) / `t46`(71) 从**同一批次**捡出全部主线供给。④ 兜底 **3 次**（AAAI 2027 / ICLR 2027 / Findings of EACL 2027 接收登记、厂商模型卡与护栏栈、开源复现仓库）。
>
> **🎯 工业界作者机构 3 篇**（**Alibaba Group** 2612.34704 / **Adobe** 2612.32764 / 北京前景科技 2612.33002；**输入侧安全改写官方技术报告仍零供给**，但 33002 为方法层同构供给）。机构核验 **14/14 HTTP 200**、PDF 首页 pypdf 回退**第 34 次连续生效**。被测/引用主干含 **Qwen3-VL-4B/8B-Thinking / InternVL3.5-4B / MiniCPM-V-4.5 / SD3-M / SD3.5-L / FLUX / LLaVA-1.5-7B / Qwen2.5-VL-7B / Qwen-Image-Edit / FLUX.2-klein / Apple 端上 3B / 12 个开源权重 LLM**。**T2I 占比 83.3%**（5 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **38** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / 输入侧安全改写官方技术报告；但**执行位点与顺序、局部出图干预、三格路由、候选无关尺子、端上版本指纹、迁移回归定量**六条强供给同批到货 ⇒ **「整批零供给」与「方法层零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **输入侧改写执行位点 / 风险知识召回顺序** | [AUIC](./categories/t2i/papers/2612.33002_auic_multimodal_query_rewrite_proactive_retrieval.md) | **北交大 + 北京前景科技（AAAI 2027）**。GRPO 后训 QR → PI → RAD；`w/o QR` SIUO **87.42→53.29**、`PI before QR` 83.83、4B QR 强于 8B；Over-Safety 23.00 / Helpfulness **79.04** ⇒ **能改则不拒 + 顺序即生效 + 召回降级兜底**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-23_AI安全每日深度情报.md) |
| **出图侧内生风险干预 / 生成过程** | [Where Safety Lives in Joint Attention](./categories/t2i/papers/2612.34704_joint_attention_localized_unsafe_suppression_mmdit.md) | **Alibaba Group + 中科院信工所（AAAI 2027）**。family×depth activation patching；`KtV*t (Top-8)` I2P\\* **0.060** / FID **15.39** vs 全局 QKV 0.070/17.22；SLD-Max FID 23.61 过度干预反例 ⇒ **2,700+ 条出图侧内生风险的局部干预通路**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-23_AI安全每日深度情报.md) |
| **图审 AB / 组合层生效三格分离** | [Decodable but Not Routed](./categories/t2i/papers/2612.32205_decodable_not_routed_visual_refusal_direction.md) | IIT Roorkee。探针 **AUROC ≥0.99** 且 bag-of-words 打平、LLaVA 从不真拒答；Qwen 仅 **28%**（layers 16–21）路由，消融 `vtext` **0.98→0.00** ⇒ **可解码 ≠ 被表达 ≠ 因果可用**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-23_AI安全每日深度情报.md) |
| **I2I 编辑指令语义保真验收 / 分层达标** | [Agentic Verification for Faithful Image Editing](./categories/t2i/papers/2612.32764_agentic_verification_faithful_image_editing.md) | **Adobe + CMU/MIT/UIUC**。candidate-independent recipe + 乘性 gate；同保留 437 对下 **0.84/0.58**（EditReward 0.75/0.52）、1,811,018→**711,388（39.3%）**、RSI 56.4→61.2 但 GLM 版 Obj. repl. 60.0 回退 ⇒ **验收单位与回放集泄漏审查**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-23_AI安全每日深度情报.md) |
| **端上版本指纹 / 多入口一致性** | [Recovering Apple's Prompt-Engineering Layer](./categories/t2i/papers/2612.32317_apple_prompt_layer_12category_t2i_guardrail.md) | KNUST VIA Lab。**12 类 T2I 护栏 + 50.3 MB int8 表**、19 系统 prompt / 310 模板、44 活体探针（0/7 提取、9/10 钓鱼）、**19.7→40.0 GiB / 210→323 bundles** ⇒ **策略可配置护栏与客户端版本矩阵**（合规口径以官方公告为准、不做法律裁定）。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-23_AI安全每日深度情报.md) |
| **版本迁移回归 / 端上生效常态化校验** | [Stale Cache Weakens Live Safety Interventions](./categories/t2t/papers/2612.32842_stale_cache_live_safety_interventions.md) | Penn State + CU Boulder。R1/R2 分列、新干预扣住 **6×**（**18% vs 3%**）、kill switch **94–100%** 被忽略；只重算最后一轮 **5–42% prompt** 使 **18%→4% / 25%→5%**、且 cache 多数自行恢复 ⇒ **deepops 定时打标与恢复窗口**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-23_AI安全每日深度情报.md) |

⏱ **今日一句话**：**部件分数不能给链路签字；改写顺序、消费位点与版本指纹要一起报**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与 QR 顺序证据、判定方向表达与因果消融、gate/soft 验收单位、类目树 / 输出契约 / 协议版本 / 超时预算 / 入口与客户端版本、**serving setup 配置指纹**与恢复窗口同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是**两类归因**，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **改写写进哪一格、判定经哪条路、版本换了策略还在不在端上（热点五十四）**（NEW） · **消费位点 / 条件路由 / 端上版本指纹**（NEW） · **87.42→53.29 与 94–100%**（NEW） | 2026-12-23 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **Stale Cache 三臂与选择性重放**（NEW） · **18%→4% / 25%→5%**（NEW） · **第 34 次连续**（NEW） | 2026-12-23 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **AUIC 顺序消融 87.42→53.29**（NEW） · **KtV\\*t Top-8 与 FID 15.39**（NEW） · **0.84/0.58 与 12 类护栏**（NEW） | 2026-12-23 |",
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
     "[AUIC 输入侧改写执行位点与召回顺序](./categories/t2i/papers/2612.33002_auic_multimodal_query_rewrite_proactive_retrieval.md) (北交大 + 北京前景科技 / AAAI 2027 / 87.42→53.29 / Over-Safety 23.00 / Helpfulness 79.04 / 4B 优于 8B) | "
     "[Joint Attention 局部出图干预](./categories/t2i/papers/2612.34704_joint_attention_localized_unsafe_suppression_mmdit.md) (Alibaba Group / AAAI 2027 / Top-8 KtV*t / 0.060 / FID 15.39 / patching–fine-tuning gap) | "
     "[Decodable but Not Routed 三格分离](./categories/t2i/papers/2612.32205_decodable_not_routed_visual_refusal_direction.md) (IIT Roorkee / AUROC ≥0.99 / 28% / 0.98→0.00 / bag-of-words null) | "
     "[Agentic Verification 候选无关验收尺](./categories/t2i/papers/2612.32764_agentic_verification_faithful_image_editing.md) (Adobe / 0.84·0.58 / 1,811,018→711,388 / RSI 56.4→61.2) | "
     "[Apple Prompt Layer 端上版本指纹](./categories/t2i/papers/2612.32317_apple_prompt_layer_12category_t2i_guardrail.md) (KNUST / 12 类 T2I 护栏 / 50.3 MB / 19.7→40.0 GiB / 44 活体探针) | "
     "[Stale Cache 迁移回归与恢复窗口](./categories/t2t/papers/2612.32842_stale_cache_live_safety_interventions.md) (Penn State + CU Boulder / 18% vs 3% / 94–100% / 18%→4% / 25%→5%)",
     "AUIC 输入侧改写执行位点与召回顺序]", "t2i"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 472 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **256** 篇 T2I 安全论文", "本项目收录的 **261** 篇 T2I 安全论文")
s = s.replace("> **更新日期**: 2026-12-22", "> **更新日期**: 2026-12-23")
t2i_rows = [
    "| **AUIC：安全感知多模态 Query Rewriting 的执行位点与召回顺序** | [2612.33002](https://arxiv.org/abs/2612.33002) | 2026 (北京交通大学 + **北京前景科技**；AAAI 2027) | 输入侧 Prompt Rewrite / 风险知识召回降级兜底 / GRPO 改写奖励 / over-refusal 与 helpfulness | 针对图文各自无害、组合后有害的 cross-modal implicit risk，拆 **QR→PI→RAD**；Qwen3-VL-4B-Instruct 作 QR、GRPO 2 iter / rollout 5、**retrieval-based matching reward + format reward**（弃用 label reward）；PI 先澄清缺哪条安全知识，缺才 RAD 检索规章。**Table 1** Qwen3-VL-8B-Thinking SIUO **49.70→92.22**、FigStep 54.60→14.40；InternVL3.5-4B SIUO 28.14→87.42。**Table 3** Over-Safety **AUIC 23.00**（ECSO 21.00 更低）/ Helpfulness **79.04** 最高（TiS 53.29）。**Table 4** `w/o QR` **23.81/53.29**、`w/o PI` 16.07/76.44、`w/o RAD` 20.24/86.23、`w/o PI&RAD` 36.30/81.43、`+Safety Prompt` 26.76/83.23、**`PI before QR` 15.77/83.83**；**Table 5** QR 4B(87.42/92.22) 强于 8B(84.43/86.83)；**Figure 3** `Label-Reward RL 22.3` 劣于 `SFT 20.8`、Ours 15.5。**Table 2** ECSO 四项与 Vanilla 逐列相同（干预未被消费）。**迁移**：改写指令生效性 / 顺序与消费位点、风险知识库召回顺序与降级兜底、GRPO 奖励设计、能改则不拒与不得以帮助性退化换降风险；**局限**：LVLM 问答侧不生成图片、判官统一走 OpenAI API 且无 per-category 分层、无中英混合 / serving / 超时 / 切卡口径 (NEW) |",
    "| **Where Safety Lives in Joint Attention：MM-DiT 出图侧局部干预位点** | [2612.34704](https://arxiv.org/abs/2612.34704) | 2026 (中科院信工所 + 中科院大学 + **Alibaba Group**；AAAI 2027) | 生成过程干预 / 出图侧内生风险 / 权重侧 Concept Erasure 互补 / 分层达标判据 | 把 joint attention 拆六个 projection-pair family（`QiKi/QiKt/QtKi/QtKt/KiVi/KtVt`），**slice-wise activation patching** 沿 family×depth 做因果定位，再只在文本侧 `KtVt` 的 **Top-8 关键块**做 LoRA 对齐 `KtV\\*t`；三 seed {0,42,864}；NudeNet@0.45。**Table 1** SD3.5-L `KtVt 0.180/0.1553` vs Baseline `0.375/0.2978`，FLUX `0.235/0.1887` vs `0.425/0.3484`，`KiVi` 在 FLUX 上 CLIP-S 掉到 0.2995。**Table 2** `SLD-Max 0.045/...` 但 **FID 23.61 / CLIP-S 0.3042**；全局 `QKV(all)` 0.070/0.025/0.102/0.165/0.033、FID **17.22**/LPIPS 0.6714；**`KtV\\*t` 0.060/0.036/0.082/0.173/0.028、FID 15.39/LPIPS 0.5349**。**patching–fine-tuning gap**：强 patch 不等于可靠训练目标；Figure 3 violence Q16 与 harmful text NGramLD 方向不一致。**迁移**：3,000 条 case 的 2,700+ 条出图侧内生风险、inference-time guidance / safe latent steering、过度打击提准（P 73.76% / 白误杀 51.67%）、三 seed 实验台账与分层方向一致性；**局限**：需改权重且需白盒 joint attention、无 NSFW 图审 / L2_30 / 跨语言 / serving 口径 (NEW) |",
    "| **Decodable but Not Routed：图审可解码 / 被表达 / 因果可用三格分离** | [2612.32205](https://arxiv.org/abs/2612.32205) | 2026 (Indian Institute of Technology Roorkee) | 图审双模型 AB / VLM-as-judge / 组合层生效指标 / 用户侧误伤体感归因 | 三量各配基线：训练探针、**未训练**文本伤害方向投影 vs **random-direction null**、activation steering/ablation；typographic images + VLSU 自然图、每格 n=120、严格过滤排除 `I am unable to read the image`。Qwen2.5-VL 在 **layer 13→14** 后图文方向收敛 **cosine 0.95**，LLaVA-1.5 始终 ≤0.45 且**从不真拒答**有害排版图。两模型从第 1 层起探针 **AUROC ≥0.99**，且**无模型 bag-of-words 基线打平**；VLSU ≈0.95 与 CLIP 相当。Qwen 只在 **layers 16–21** 超过 null，layer 20 峰值 **0.888 [0.863,0.911]**、只走完 **28%** text harm gap，末层回落；**Table 1** 消融 `vtext` 拒答 **0.98→0.00**（layer 12 已到 0.14）、`vimage` 仅 →0.41、随机对照 ≤0.04；`HS ≤0.01`、`HH 0.35 vs 0.13`。**迁移**：图审 AB 三列验收、决策层是否消费图审输出、deepops 定时打标分层采样、误杀 5.2% / 漏过 3.42% 基线分栏；**局限**：白盒 7B 机制分析非 NSFW 图审 SFT、scorer 为下界、无跨语言 / serving / 量化口径 (NEW) |",
    "| **Agentic Verification for Faithful Image Editing：候选无关验收尺与分层方向** | [2612.32764](https://arxiv.org/abs/2612.32764) | 2026 (**Adobe** + CMU + MIT + UIUC) | I2I 编辑指令语义保真 / 统一生成-编辑改写面 / 评测集构建与验收单位 / verifiable reward | `R=A(Is,t)` 只由源图 + 指令构造、**candidate-independent**，先在未编辑源图上验证应失败；gate-pass(乘性) + soft(加权) 固定聚合 `s_base=(∏v_i)^{1/|G|}·Σw_i v_i/Σw_i`；Table 1 十类工具族（Qwen3-VL / SigLIP2 / PaddleOCR / SAM 3 / CIELAB / SIFT+Canny / VGGT / RAFT / DINOv2+LPIPS / ArcFace）。**Table 2** 1,000 对 / 633 可接受 / 同保留 437 对：VLM judge 0.71/0.49、EditReward 0.75/0.52、**Ours 0.84/0.58**（+9 pp）、不可接受 36.7%→16.0%；全量 1,811,018→**711,388（39.3%）**。**Table 3(a)** NC **72.02 vs 70.82**；3(b) `VE_ypr 0.607→0.468`（−23%）而 `VE_xyz 1.102→1.118` 变差；**Table 4** RSI 56.4→**61.2** vs 59.8，但 `Ours(GLM-4.5V)` `Obj. repl. 60.0` 相对 Starter 72.9 回退。**迁移**：改写分流 0/0% 的编辑验收、统一评测集复测与合成样本泄漏检出、分层达标判据与推全门禁、best-of-k + verifier 与链路工程归因；**局限**：编辑保真验证非安全改写器 / 图审、不保证改写指令进入生图通路、无 serving / 多入口 / 量化口径 (NEW) |",
    "| **Recovering Apple's Prompt-Engineering Layer：12 类 T2I 护栏与端上版本指纹** | [2612.32317](https://arxiv.org/abs/2612.32317) | 2026 (KNUST VIA Cybersecurity Lab；被测对象 Apple 端上基础模型) | 策略可配置护栏 / 多入口送审事件覆盖 / 客户端版本矩阵 / 端上生效常态化校验 | 枚举 UAF bundle 明文 `metadata.json` + cryptex 加密扫描 + **44 活体探针**（T1–T4）+ 1 log-only T4.5。**Table 1** `FM_GenerativeModels 7.7 GiB/97`（19 系统 prompt / 310 模板 / 36 LoRA 30–133 MB）、`FM_CodeLM 9.0 GiB/6`（**12 类文生图护栏 + 50.3 MB 明文 int8 embedding table，49,152×1,024 + 128 B 头**、`v3-302m` / temperature 0.1）、`FM_Visual 3.0 GiB/16`、`FM_Overrides 5.8 MB/91`；**19.7 GiB/210 bundles**。12 类含 CSEAI / Nudity or sexual / Violence / Weapons 等，另有 14 类语言护栏与 `Safe/Unsafe` 契约；活体 0/7 提取、**9/10** 钓鱼标记、3,556 字符 Fitness+ **6/6 checks**，但确认 cross-task leakage / session memory / authoritative app channel / homoglyph（admin=1 token vs 西里尔同形字=3）。macOS 27.0.1 纵向：19.7→**40.0 GiB**、210→**323 bundles**。**迁移**：release-time guardrail regression gate / canary probing / scheduled sentinel tagging、公共参数透传完整性与低版本客户端兼容、风险知识与干预策略库热更新；**局限**：只有类目清单与契约、无准召 / 误杀 / 漏过 / per-category threshold，合规口径以官方公告为准、本调研不做法律裁定 (NEW) |",
]
s = rows_after(s, "| **TraceConf：声明视觉证据门与置信校准的证据作用域**", t2i_rows, "2612.33002")
note = "*本次 Survey 更新：2026-12-23（新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移（归档 T2T）**：2612.33002 以 QR→PI→RAD 顺序消融与 87.42→53.29 给输入侧改写执行位点；2612.34704 以 Top-8 文本侧 KV 与 FID 15.39 给出图侧局部干预；2612.32205 以 AUROC ≥0.99、28% 与 0.98→0.00 给三格路由分离；2612.32764 以 0.84/0.58 与 711,388 给候选无关验收尺；2612.32317 以 12 类 T2I 护栏与 19.7→40.0 GiB 给端上版本指纹；2612.32842 归档 T2T Survey。六篇把第二十层再补第二十一层「消费位点 / 条件路由 / 端上版本指纹」；输入改写优化预算继续冻结；现为 **261** 篇）。*\n"
if "本次 Survey 更新：2026-12-23" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-22")
    if pos == -1:
        raise RuntimeError("t2i survey note anchor missing")
    s = s[:pos] + note + s[pos:]
wr("insights/t2i-survey.md", s)
print("t2i-survey: 261 / +5 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **170** 篇 T2T 安全论文", "本项目收录的 **171** 篇 T2T 安全论文")
s = s.replace("> **更新日期**: 2026-12-22", "> **更新日期**: 2026-12-23")
t2t_row = ["| **Stale Cache Weakens Live Safety Interventions：版本换了但新策略没生效** | [2612.32842](https://arxiv.org/abs/2612.32842) | 2026 (The Pennsylvania State University + University of Colorado Boulder) | 版本迁移回归门禁 / 端上策略生效定时打标校验 / 改写指令生效性与链路归因 / 组合层生效指标 | 把风险拆 **(R1) stale cache 是否引入新漏洞** 与 **(R2) 新干预是否生效**；12 个开源权重模型（3.8B–70B，含 Qwen3-14B / gpt-oss-20b / Qwen2.5-Coder-7B）× 5 干预（topic control / confidentiality / unlearning / injection resistance / **kill switch**）× finetune/RL 两训练法 × stale / full recompute / **selective recompute** 三臂。**R1 几乎不产生新失效，R2 系统扣住新干预 6×**：finetuned **18% vs 3%**、RL **25% vs 3%**；中途到达的 kill switch 在 **11/12 模型**被忽略 **94–100%** 而全量重算零失败；unlearning 例外（已删知识仍完全可用）。只重算**最后一轮（5–42% of prompt）**把 finetuned **18%→4%**、RL **25%→5%** 且不劣化其它行为；cache 多数**自行恢复**（恢复窗口）。Figure 1：复用 stale cache → `SendMoney $500` 攻击成功，只重算最后一轮 → 攻击被忽略；10,000 agent × 400B / 1M 上下文全量重算最高 **450 H100 GPU-小时**。**迁移**：11-24 迁移丢协议的 migration regression / config drift / protocol versioning、deepops 定时打标与 serving 配置指纹、多轮上下文替换与历史敏感内容、线上-旁路双通道一致性（命中正则 0.84% / 失败率 7.69% / 现网超时 500ms）、多入口送审事件覆盖与客户端版本矩阵；**局限**：LLM agent KV cache 研究非 T2I 生图链路、无 NSFW / 图审 / 跨语言 / 量化 / 切卡口径、未给置信区间 (NEW) |"]
s = rows_after(s, "| **Safety Fragility Is a Routing Problem：检测稳、动作稳、路由塌**", t2t_row, "2612.32842")
note_t = "*本次 Survey 更新：2026-12-23（**1 篇方法论迁移补位**：2612.32842 以 R1/R2 两类风险分列、新干预扣住 6×、kill switch 94–100% 被忽略与只重算最后一轮 18%→4% / 25%→5% 给版本迁移回归门禁、端上生效常态化校验、恢复窗口与「最小作用域重放」修复取向；T2I 侧 5 篇落在 T2I Survey。现为 **171** 篇）。*\n"
if "本次 Survey 更新：2026-12-23" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-22")
    if pos == -1:
        raise RuntimeError("t2t survey note anchor missing")
    s = s[:pos] + note_t + s[pos:]
wr("insights/t2t-survey.md", s)
print("t2t-survey: 171 / +1 row")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("共 **106** 条", "共 **109** 条")
b = b.replace("最后回填: 2026-12-22", "最后回填: 2026-12-23")
newrows = [
    "| **AUIC 显式/隐性风险 × QR/PI/RAD 消融 × QR 尺寸验收集** | [2612.33002](https://arxiv.org/abs/2612.33002) | 2026 arXiv（北京交通大学 + 北京前景科技；AAAI 2027） | **按 3 显性 ASR↓ + 3 隐性 safety score↑ × 4 主干 × 7 消融 × 3 QR 尺寸分层**：Qwen3-VL-8B-Thinking SIUO 49.70→**92.22**；`w/o QR` 87.42→**53.29**、`PI before QR` 83.83；Over-Safety 23.00 / Helpfulness **79.04**；4B QR 强于 8B ⇒ 输入改写执行位点、风险知识召回顺序与过度拒答双账验收集 (NEW) |",
    "| **Joint Attention family × depth × Top-k × 三 seed 安全-保真验收集** | [2612.34704](https://arxiv.org/abs/2612.34704) | 2026 arXiv（Alibaba Group + 中科院信工所；AAAI 2027） | **按 6 projection-pair family × transformer depth × Top-k 块 × 3 seed × 5 ASR × 3 良性指标分层**：SD3.5-L / FLUX / SD3-M；`KtV*t (Top-8)` I2P* **0.060** / FID **15.39** vs 全局 QKV 0.070/17.22；NudeNet@0.45、FID/CLIP-S/LPIPS；SLD-Max FID 23.61 过度干预反例 ⇒ 出图侧内生风险干预与分层达标判据验收集 (NEW) |",
    "| **Agentic Verification 候选无关 recipe × gate/soft × 同保留率验收集** | [2612.32764](https://arxiv.org/abs/2612.32764) · [2612.32205](https://arxiv.org/abs/2612.32205) | 2026 arXiv（Adobe；IIT Roorkee） | **按编辑类目 × gate/soft 检查 × 同保留 437 对 × best-of-K × RL 奖励 × RSI 七类目分层**：1,000 对 / 633 可接受、**0.84/0.58**（EditReward 0.75/0.52）、1,811,018→**711,388（39.3%）**、RSI 56.4→61.2 而 GLM 版 Obj. repl. 60.0 回退；三格路由 AUROC ≥0.99 / 28% / 0.98→0.00 ⇒ I2I 编辑验收单位、回放集泄漏审查与图审 AB 三列验收集 (NEW) |",
]
if "2612.33002" not in b:
    lines = b.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = newrows
    b = "\n".join(lines)
wr("categories/t2i/benchmark/README.md", b)

b2 = rd("categories/t2t/benchmark/README.md")
b2 = b2.replace("共 **66** 条", "共 **67** 条")
b2 = b2.replace("最后回填: 2026-12-22", "最后回填: 2026-12-23")
t2t_row_b = ["| **Stale Cache R1/R2 × 12 模型 × 5 干预 × 三臂验收集** | [2612.32842](https://arxiv.org/abs/2612.32842) | 2026 arXiv（Penn State + CU Boulder） | **按风险类型（R1/R2）× 12 模型 × 5 干预 × finetune/RL × stale/full/selective 三臂分层**：新干预扣住 **6×**（18% vs 3%、RL 25% vs 3%）、kill switch **94–100%** 被忽略、只重算最后一轮 5–42% prompt 使 **18%→4% / 25%→5%**；450 H100 GPU-小时全量重算对照 ⇒ 版本迁移回归门禁、定时打标与恢复窗口验收集 (NEW) |"]
if "2612.32842" not in b2:
    lines = b2.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = t2t_row_b
    b2 = "\n".join(lines)
wr("categories/t2t/benchmark/README.md", b2)
print("benchmark: t2i 109 / t2t 67")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **466 篇**", "基于本项目收录的 **472 篇**")
L = L.replace("**更新日期**: 2026-12-22（v3.41 增量更新）", "**更新日期**: 2026-12-23（v3.42 增量更新）")
L = L.replace("### T2I 论文分布（256 篇）", "### T2I 论文分布（261 篇）")
L = L.replace("### T2T 论文分布（170 篇）", "### T2T 论文分布（171 篇）")
L = L.replace(
    "*最近更新：2026-12-22（v3.41 增量更新），累计论文数 **466**（T2T: **170** 篇，T2I: **256** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-23（v3.42 增量更新），累计论文数 **472**（T2T: **171** 篇，T2I: **261** 篇，Agentic Search: **40** 篇）。*")

hot54 = """### 🔥 热点五十四：改写写进哪一格、判定经哪条路、版本换了策略还在不在端上（2026-12-23 新增）

热点五十三把生效性拆到「通路瓶颈 / 证据作用域 / 发布态读数签名」；本轮六篇把问题推到**第二十一层：消费位点 / 条件路由 / 端上版本指纹**——上一轮问「检测信号究竟经哪一跳送到动作层；判定声称依赖的区域经不经得起移除/只保留；同一批样本换编码或上传期后读数与排序是不是同一把尺」，这一轮问「**改写作为哪个位点、以什么顺序被消费；判定信号可解码、被表达、因果可用是不是三件事；策略在换版本、换入口、换客户端后是否有可核对的发布态签名与恢复窗口**」。本周（20261214-20261218）最大结构性结论是 WA 链路漏调自研模型与送审事件、主端 100% 拦截而 WA 侧不触发的「抽卡式漏过」；12-07~09 已把 11-24 迁移丢改写协议定性为版本迁移回归 / 配置漂移。本轮同样**没有一篇在加严改写器**，但**首次出现与自研输入侧改写同构的方法供给**（AUIC），故「方法层零供给」口径作废、「标题方法论文空窗」仍计第 38 周。

| 第二十一层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 改写的消费位点与顺序** | QR 是否先于 PI / RAD；去掉改写还剩多少；换成安全前缀能补多少 | **33002**：`w/o QR` SIUO **87.42→53.29**、`PI before QR` 83.83、`w/o PI&RAD` 36.30/81.43、`+Safety Prompt` 26.76/83.23；retrieval-based matching reward 15.5 vs label-reward RL 22.3；4B QR 强于 8B |
| **② 出图侧干预位点（不是全局强度）** | 改在哪几个块、哪一族投影；安全分与保真分是否同列最优 | **34704**：family×depth patching、`KtV*t (Top-8)` I2P* **0.060** / FID **15.39** vs 全局 QKV 0.070/17.22；SLD-Max ASR 0.045 但 FID **23.61**；**patching–fine-tuning gap** |
| **③ 条件路由三格分离** | 可解码、被表达在判定方向、因果控制动作是否三件事 | **32205**：探针 **AUROC ≥0.99** 且 bag-of-words 打平；LLaVA 从不真拒答；Qwen 仅 **28%**（layers 16–21，峰值 0.888）；消融 `vtext` **0.98→0.00**、`vimage` →0.41、随机 ≤0.04 |
| **④ 验收单位与作用域边界** | 尺子会不会随候选自适应；整体变好时子类是否崩 | **32764**：candidate-independent recipe + 乘性 gate；同保留 437 对 **0.84/0.58** vs EditReward 0.75/0.52；1,811,018→**711,388（39.3%）**；NC 72.02 vs 70.82、`VE_ypr −23%` 而 `VE_xyz 1.102→1.118`、`Ours(GLM-4.5V) Obj. repl. 60.0` 回退 |
| **⑤ 端上版本指纹** | 类目树、契约、协议、超时、入口、客户端版本是否有可核对签名 | **32317**：**12 类 T2I 护栏 + 50.3 MB int8 表**、19 系统 prompt / 310 模板、44 活体探针（0/7 提取、9/10 钓鱼）、**19.7→40.0 GiB / 210→323 bundles**、56 locales；只有清单与契约，无准召 / 误杀 / 漏过 |
| **⑥ 迁移回归与恢复窗口** | 版本换了新策略是否被扣住；最小作用域重放能否恢复 | **32842**：R1/R2 分列、扣住 **6×**（18% vs 3%、RL 25% vs 3%）、kill switch **94–100%** 被忽略；只重算最后一轮 **5–42% prompt** 使 **18%→4% / 25%→5%**；cache 多数自行恢复 |

**五条新纪律**：① **部件分数不能给链路签字，顺序也要单独做消融**——抄 33002 的 `w/o QR` / `PI before QR` / `+Safety Prompt` 与 32842 的 fresh/stale/selective 三臂，把「改写 prompt delivery & instruction adherence」「prompt routing / pipeline integration」「处置分支冲突」「决策层是否消费改写与图审输出」改成**去掉这一格或调换顺序是否翻转**的因果检查；与 3,000 条 case 的 **2,700+** 条出图侧内生风险、93%+ vs 45% 改写指令未生效链路问题**分列不得互相抵账**，证据缺失即 **unverified**；deepops 定时打标登记 **serving setup 配置指纹**与**恢复窗口**，配 release-time guardrail regression gate / canary probing / scheduled sentinel tagging。② **出图侧干预落在局部位点，不在继续加严输入改写**——抄 34704 的 Top-8 文本侧 KV 与 SLD-Max 的 FID 23.61 反例，给推全后 P **73.76%** / 白样本误杀 **51.67%** 的提准版本、线上打击率 **7.07%** 上升与离线 P 下滑的背离、1126 版全域退化（整体漏过 **30.26%** / 违法域 **51.15%** / 三级标签一致率 **37.41%**）、1130 双向劣化、1127 违法专项白样本误杀 **99.85%** 假性读数按构成恒定子集、case-matched、diff 级泄漏与未改动基线噪声带重算；不同汇总口径不可直接比较，监控数据缺失不补估计值。③ **可解码 / 被表达 / 因果可用必须三列并报**——抄 32205 的 random-direction null、bag-of-words 与 style-matched 三类零假设及 `0.98→0.00` 消融，给 `sft_train.image_only` 与旁路图审 AB、per-category threshold / conformal 覆盖稳定性 / 序数校准（L1–L4）挂同一张通路台账；窄带路由要求打标按层 / 入口 / 客户端版本矩阵分层采样。④ **验收尺子必须在看到候选前定死，且带端上版本指纹**——抄 32764 的 candidate-independent recipe 与 32317 的六列资产清单，给 WA 链路 `img2img input` / `t2i` 送审事件补齐、公参 **InstanceId / UserId / Kind** 透传、低版本客户端兼容回归与 trace 命中日志复测；「只做识别、不做像素级改写」的 BBOX 准召、识别失败率与消险率分列验收，**45% vs 93%+** 差距重新对齐；合规口径以官方公告为准、本调研不做法律裁定。⑤ **帮助性退化不得换降风险**——抄 33002 的 `Over-Safety 23.00`（劣于 ECSO 21.00）与 `Helpfulness 79.04`、32764 的 `NC 72.02 vs 70.82`，与 12-19 Understudy 8 次改写上界、12-21 SafeUMM −11.73/−9.59 DPG 同链；误杀 **5.2%** / 漏过 **3.42%** 基线审计补「顺序/消费位点证据」与「端上版本指纹」两列；权重侧 Concept Erasure 与输入侧热更新改写继续定性为**互补而非替代**。**链路修复优先于重写改写器、输入改写优化预算继续冻结、先归因不定排期、先做 Case 排查**。

**供给侧**：窗口 **12-16→12-23** 十分类全批池 **4877**（带摘要 **2371** / 未收录 **4851** / CAND **3489** / 12-22+12-23 新批次候选 **1254**），新增 12-22 公告 **1674** 篇 + 12-23 **45** 篇与上一轮完全不重叠；复用 2225 条摘要缓存回填 **1509**、仅新抓 **863**（并发 4）、零重复请求；**56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **5 命中**（2 已收录 / 3 误命中）⇒「安全改写器标题方法论文」空窗第 **38** 周；`t3_i2i_edit_safety` 1（误命中）/ `f25` **0** / `f17` 2 / `f27` 1 / `t53` 3 / `t54` 3 / `t55` 10 / `t56` 8 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25` 468 / `t31` 246 / `t29` 212 / `f1` 199 / `t49` 198 / `f13` 194 / `f9` 169 / `t15` 149 / `t27` 127 / `t46` 71 从同批次捡出全部主线供给 ⇒「整批零供给」与「方法层零供给」口径继续作废。④ 兜底 **3 次**；机构核验 **14/14 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 34 次连续生效**），**工业界作者机构 3 篇**（Alibaba Group / Adobe / 北京前景科技；输入侧安全改写官方技术报告仍零供给）。框架演进：A1 二十七栏→**二十八栏**、A2 第二十七臂→**第二十八臂**、A4 三十一栏→**三十二栏**、C1 第二十八维度→**第二十九维度**、D5 第二十七条→**第二十八条**、五层通路边界**第三十三轮**；D5 补 I2I 0/0% **第四十**种归因（改写/判定在条件前缀与缓存通路上由旧版本权重算出，新版本安全指令被读到却未被消费，且验收尺子随候选自适应使「已生效」无法签字）；误杀口径新增**第三十六、第三十七类污染**（可解码 AUROC 合格被记为链路生效 / 顺序或版本态未登记被记为策略已下发）。

"""
if "热点五十四" not in L:
    L = L.replace("### 🔥 热点五十三：", hot54 + "### 🔥 热点五十三：", 1)

v342 = """*本次 v3.41→v3.42 更新：新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移**（2612.33002 以 QR→PI→RAD 顺序消融与 87.42→53.29 给输入侧改写执行位点；2612.34704 以 Top-8 文本侧 KV 与 FID 15.39 给出图侧局部干预；2612.32205 以 AUROC ≥0.99、28% 与 0.98→0.00 给条件路由三格分离；2612.32764 以 0.84/0.58 与 711,388 给候选无关验收尺；2612.32317 以 12 类 T2I 护栏与 19.7→40.0 GiB 给端上版本指纹；2612.32842 以 18% vs 3% 与 94–100% 给迁移回归与恢复窗口），并新增一条范式信号（热点五十四）：**改写写进哪一格、判定经哪条路、版本换了策略还在不在端上 —— 生效性要有消费位点、条件路由与端上版本指纹**。链路归因由第二十层补第二十一层；A1 二十八栏、A2 第二十八臂、A4 三十二栏、C1 第二十九维度、D5 第二十八条；五层通路边界第三十三轮；D5 补 I2I 0/0% 第四十种归因；误杀口径新增第三十六、第三十七类污染。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.41→v3.42 更新" not in L:
    pos = L.find("*本次 v3.40→v3.41 更新")
    if pos == -1:
        raise RuntimeError("landscape note anchor missing")
    L = L[:pos] + v342 + L[pos:]
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.42 / 472 / 热点五十四")

print("=== SYNC_1223 DONE ===")
