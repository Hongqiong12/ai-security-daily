#!/usr/bin/env python3
"""2026-12-27 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
本轮 5 篇 T2I/T+I2I + 1 篇跨语言分量分解方法论迁移（T2T 归档）。
第二十四层：留存集合证书 / 指令代数不变量 / 跨语言分量分解。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-27"
IDS = ["2612.41004", "2612.41416", "2612.40975",
       "2612.40825", "2612.40312", "2612.41238"]
SLUG = {
    "2612.41004": "2612.41004_conformal_filtering_selection_t2i_diffusion_outputs",
    "2612.41416": "2612.41416_videogear_algebra_of_editing_instructions",
    "2612.40975": "2612.40975_draft_continuous_text_latents_prompt_delivery",
    "2612.40825": "2612.40825_tvsa_text_based_visual_safety_alignment",
    "2612.40312": "2612.40312_watermark_vs_fingerprint_paired_deployment_controls",
    "2612.41238": "2612.41238_csif_drift_parsing_code_switching",
}
counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 174, "t2i": 276, "agentic": 40, "total": 490}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 22, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 119, 70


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


THEME = ("留下的那批凭什么算安全、指令凭什么算生效、跨语言差距凭哪一维归因 —— 生效性要有留存集合证书、指令代数不变量与分量分解（第二十四层）；"
         "Efficient Filtering 以 LTT + Clopper–Pearson 上界 + 冻结 cutoff 控 bad-among-kept（test success 98.1–99.5%），但校准集 1,000 → NFE −61.76%、预览 15/50 → −31.99%、r=0.10 → −30.17% 给出证书适用域；"
         "VideoGEAR 以六条代数不变量与 1,440 paths 证明 94% 两步路径在定律被测之前就失败、visual 0.713 vs operation 0.252、Table 5 只有两跳显著；"
         "DRAFT 以四格图像条件消融（空 D 槽 40.89 vs 连续 D 64.46）与生成前审计（10.8% 漏词 / 只抓约 1/5 失败 / 词全在仍 23.8% Position）给 delivery 与语义保真上界；"
         "TVSA 以文本规则 89.58% vs 生成图 41.67% / 检索图 4.17%、ASR 8.59–35.05%→0.34–1.37% 与 benign 12.33–12.67% vs 98.67% 揭穿「假安全」并发现 16 条 exact match；"
         "Watermark vs Fingerprinting 以 230/240 家族 vs 0/240 精确版本、同 cutoff 只开关 decoder 净增 0 对 0 错与 −2.1pp [−7.9,+3.3] 未达 5 点判据不等于等价给不劣化口径；"
         "CS-IF 以 5,977 CS + 5,977 英文 twin 把 24–56pp 掉分拆成 drift 与 parsing，只改否定短语 +24.2 vs control +12.1、要求英文回复 ≤23% 而自蒸馏 90–93%、中文 drift share 49% ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 258 → 264 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1227.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.45", "total_papers": counts["total"]},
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
r = r.replace("Papers-484-green.svg", "Papers-490-green.svg")
r = r.replace("Last-Update-2026--12--25-orange.svg", "Last-Update-2026--12--27-orange.svg")
r = r.replace("基于 **484** 篇安全论文", "基于 **490** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-27)

> **5 篇 T2I/T+I2I（83.3%）+ 1 篇方法论迁移**，把链路归因从第二十三层补到**第二十四层「留下的那批凭什么算安全、指令凭什么算生效、跨语言差距凭哪一维归因 —— 留存集合证书 / 指令代数不变量 / 分量分解」**：Efficient Filtering and Selection of T2I Diffusion Outputs with Conformal Guarantees（Bar-Ilan）用 **LTT + Clopper–Pearson 上界 + 冻结 cutoff** 控制 bad-among-kept（**test success 98.1–99.5%**），而校准集 1,000 → NFE **−61.76%**、预览 15/50 → **−31.99%** 给出证书适用域；VideoGEAR（Gaash Research Lab + JHU）以**六条代数不变量 × 1,440 paths** 证明 **94%** 两步路径在定律被测之前就失败、visual **0.713** vs operation **0.252**；DRAFT（清华 + 北大等九校）以**四格图像条件消融**与生成前审计（**10.8% 漏词 / 只抓约 1/5 失败 / 词全在仍 23.8% Position**）给 rewrite prompt delivery 与语义保真上界；TVSA（浙大 + **上海 AI Lab** + 安大）以文本规则 **89.58%** vs 生成图 41.67% / 检索图 4.17%、**ASR 8.59–35.05%→0.34–1.37%** 与 benign **12.33–12.67% vs 98.67%** 揭穿「假安全」并检出 **16 条 exact match**；Watermark vs Fingerprinting 以 **230/240 家族 vs 0/240 精确版本**、同 cutoff 只开关 decoder **净增 0 对 0 错**与 **−2.1pp [−7.9,+3.3] 未达 5 点判据不等于等价**给不劣化口径；CS-IF（UCLA + Arena）以 **5,977 CS + 5,977 英文 twin** 把 **24–56pp** 掉分拆成 drift 与 parsing（中文 drift share **49%**），只改否定短语 **+24.2 vs control +12.1**、要求英文回复 **≤23%** 而自蒸馏 **90–93%**。三条落地结论：**预测准 ≠ 留下的那批有保证**；**指令生效要由代数不变量与接口级消融签字**；**校准类修复与准确率类修复必须分账**。
>
> **✅ 供给侧**：窗口 **12-20→12-27**，十分类全批池 **4559 篇**（带摘要 **2206** / 未收录 **4530** / 12-25 新批次候选 **438**），新增 **12-25 公告批次 644 篇**（上一轮尚未公告）、12-26/27 周末无公告；复用 2321 条摘要缓存回填 **1910**、仅新抓 **300**（并发 4）、零重复请求；`funnel_1227.py` 幂等复跑 **56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **1 命中**（误命中）⇒「安全改写器标题方法论文」空窗第 **41** 周；`t3_i2i_edit_safety` 1（误）/ `t39` **0** / `f25` 1 / `f27` 1 / `t53` 3 / `t54` 5 / `t56` 7 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25`(437) / `t31`(230) / `t49`(198) / `f1`(194) / `f13`(192) / `t29`(182) / `t15`(152) / `t46`(62) 从**同一批次**捡出全部主线供给。④ 兜底 **3 次**（会议接收登记、厂商模型卡与护栏栈、开源复现仓库）。
>
> **🎯 机构核验 14/14 HTTP 200**、PDF 首页 pypdf 回退**第 37 次连续生效**；候选观察含**工业界 2 篇**（**Amazon + Together AI + NVIDIA** 2612.40066 / **ReflectionAI** 2612.40053），正选含**上海人工智能实验室**参与 1 篇（2612.40825）；**输入侧安全改写官方技术报告仍零供给**。被测/引用主干含 **FLUX.1-dev / FLUX.1-schnell / SDXL Turbo / SDXL Base / Qwen3-VL / LLaVA-OV2 / InternVL3.5 / LTX-2.5 / Gemini Omni 1.2 Flash / Qwen3-8B / Llama-3.1-8B / Qwen3.5-9B**。**T2I 占比 83.3%**（5 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **41** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / 输入侧安全改写官方技术报告；但**留存集合证书、代数不变量、连续条件接口、文本规则热更新、配对部署对照、跨语言分量分解**六条强供给同批到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **输出侧图审 / conformal 风险可控 operating point / 压测口径** | [Efficient Filtering and Selection of T2I Diffusion Outputs](./categories/t2i/papers/2612.41004_conformal_filtering_selection_t2i_diffusion_outputs.md) | Bar-Ilan。LTT + Clopper–Pearson 上界 + 冻结 cutoff 控 **bad-among-kept**；test success **98.1–99.5%**、NFE **24.81–49.75%**；但校准集 1,000 → **−61.76%**、预览 15/50 → **−31.99%** ⇒ **预测准 ≠ 留下的那批有保证，且证书有适用域**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-27_AI安全每日深度情报.md) |
| **I2I / 统一生成-编辑改写面 / 组合层生效指标** | [VideoGEAR 六条指令代数不变量](./categories/t2i/papers/2612.41416_videogear_algebra_of_editing_instructions.md) | Gaash Research Lab + JHU。**1,080 样本 / 1,440 paths**；**94%** 两步路径在定律被测前就失败、visual **0.713** vs operation **0.252**、Identity 之外无定律超 **6.4%**；Table 5 仅两跳显著 ⇒ **逐段归因 + 不变量签字**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-27_AI安全每日深度情报.md) |
| **rewrite prompt delivery / 改写有效性上界 / 语义保真** | [DRAFT 连续文本潜变量条件接口](./categories/t2i/papers/2612.40975_draft_continuous_text_latents_prompt_delivery.md) | 清华 + 北大等九校。空 `D` 槽 **40.89** vs 连续 D **64.46**、0.06 s 接口成本、1 步时 **+10.83 点**分叉；**10.8% 漏词 / 只抓约 1/5 失败 / 词全在仍 23.8% Position** ⇒ **读得出词条 ≠ 布局被遵循**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-27_AI安全每日深度情报.md) |
| **过度打击提准 / 假安全拒答 / 风险知识热更新** | [TVSA 文本式视觉安全对齐](./categories/t2i/papers/2612.40825_tvsa_text_based_visual_safety_alignment.md) | 浙大 + **上海 AI Lab** + 安大。文本规则 **89.58%** vs 生成图 41.67% / 检索图 4.17%；**ASR 8.59–35.05%→0.34–1.37%**；VLGuard-SFT safe rate 75.41–76.57% 而 benign **12.33–12.67%**（TVSA 98.67%）；**16 条 exact match** 回放集泄漏 ⇒ **三列并报**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-27_AI安全每日深度情报.md) |
| **输出侧溯源 / 配对部署对照 / 不劣化结论口径** | [Digital Watermarking vs. Image Fingerprinting](./categories/t2i/papers/2612.40312_watermark_vs_fingerprint_paired_deployment_controls.md) | 651 家族 / 5,859 版本。家族 **230/240** 而精确版本 **0/240**；同 cutoff 只开关 decoder **净增 0 对 0 错**；**−2.1pp [−7.9,+3.3] 未达 5 点判据不等于等价**；WAM crop **61/240→179/240** ⇒ **判定对象与生效位点要分账**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-27_AI安全每日深度情报.md) |
| **跨语言/中英混合 / per-language 校准体检 / 分量分解** | [CS-IF: Drift Is Easy, Parsing Is Hard](./categories/t2t/papers/2612.41238_csif_drift_parsing_code_switching.md) | UCLA + Arena。**5,977 CS + 5,977 英文 twin**；13 模型掉 **24–56pp**、中文 drift share **49%**；只改否定短语 **+24.2 vs +12.1**；要求英文回复 **≤23%** 而自蒸馏 **90–93%** ⇒ **per-language temperature scaling 只修校准不回准确率**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-27_AI安全每日深度情报.md) |

⏱ **今日一句话**：**留下的那批要有可证上界、指令生效要有不变量、跨语言掉分要拆两本账，要比部件分数更先被问**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与 bad-among-kept 上界与校准集/预览步长适用域、六条代数不变量、四格接口消融、benign 正确率、家族 vs 精确版本判定对象、类目树 / 输出契约 / 协议版本 / 超时预算 / 入口与客户端版本、drift-parsing 分量与恢复窗口同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与「改写指令未生效」仍是**两类归因**，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。

"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **留存集合证书、指令代数不变量与跨语言分量分解（热点五十七）**（NEW） · **98.1–99.5% test success / 94% 起始态失败**（NEW） | 2026-12-27 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **5,977 CS + 5,977 英文 twin**（NEW） · **+24.2 vs +12.1 / 90–93%**（NEW） · **第 37 次连续**（NEW） | 2026-12-27 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **bad-among-kept 98.1–99.5%**（NEW） · **94% 定律被测前失败 / 23.8% Position**（NEW） · **12.33–12.67% vs 98.67% benign**（NEW） | 2026-12-27 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "编辑推理加速等延迟对照",
     "[T2I 共形过滤与留存集合证书](./categories/t2i/papers/2612.41004_conformal_filtering_selection_t2i_diffusion_outputs.md) (Bar-Ilan / LTT + Clopper–Pearson / test success 98.1–99.5% / 校准集 1,000 → −61.76% / 预览 15/50 → −31.99% / CRC 5%) | "
     "[VideoGEAR 六条代数不变量](./categories/t2i/papers/2612.41416_videogear_algebra_of_editing_instructions.md) (Gaash Lab + JHU / 1,080 样本 1,440 paths / 94% 起始态或第一步失败 / visual 0.713 vs operation 0.252 / Holm 校正 p<.001) | "
     "[DRAFT 连续条件接口与生成前审计](./categories/t2i/papers/2612.40975_draft_continuous_text_latents_prompt_delivery.md) (清华 + 北大等 / 空 D 槽 40.89 vs 64.46 / 0.06 s / 10.8% 漏词只抓 1/5 失败 / 23.8% Position / 100 步 81.87 vs 8 步 84.57) | "
     "[TVSA 文本规则热更新与假安全揭穿](./categories/t2i/papers/2612.40825_tvsa_text_based_visual_safety_alignment.md) (浙大 + 上海 AI Lab / 89.58% vs 41.67% vs 4.17% / ASR 0.34–1.37% / benign 12.33–12.67% vs 98.67% / 16 条 exact match / balanced KL + LoRA) | "
     "[水印 vs 指纹配对部署对照](./categories/t2i/papers/2612.40312_watermark_vs_fingerprint_paired_deployment_controls.md) (651 家族 5,859 版本 / 230/240 家族 vs 0/240 精确版本 / 同 cutoff 净增 0 对 0 错 / −2.1pp [−7.9,+3.3] 未达 5 点判据 / 108 格 / WAM 61→179/240) | "
     "[CS-IF 跨语言两本账](./categories/t2t/papers/2612.41238_csif_drift_parsing_code_switching.md) (UCLA + Arena / 5,977 CS + 5,977 twin / 24–56pp / 中文 drift 49% / +24.2 vs +12.1 / ≤23% vs 90–93%)",
     "T2I 共形过滤与留存集合证书]", "t2i"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 490 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **271** 篇 T2I 安全论文", "本项目收录的 **276** 篇 T2I 安全论文")
s = s.replace("> **更新日期**: 2026-12-25", "> **更新日期**: 2026-12-27")
t2i_rows = [
    "| **Efficient Filtering and Selection of T2I Diffusion Outputs with Conformal Guarantees：留存集合证书与适用域** | [2612.41004](https://arxiv.org/abs/2612.41004) | 2026 (Bar-Ilan University, Israel；23 页) | 输出侧图审与风险可控 operating point / conformal 与 per-category 阈值 / 误杀-漏过联合优化 / 压测—线上口径对齐 / 策略热更新 | 点名「prediction accuracy alone provides no statistical guarantees on the quality of the retained outputs」；对每个生成器×指标只训一个轻量 MLP 从早期 `x̂₀(x_{t₀})` 预测终分并**冻结 predictor**，跨 prompt 过滤用 **learn-then-test + Clopper–Pearson 上界 + fixed-sequence testing** 控 **bad-among-kept**，单 prompt 选种用 **conformal risk control** 控 5% 漏掉全部 top-2/3。**Table 1** `ρ` FLUX Schnell **0.9509** vs Probe-Select 0.6299；**Table 2** `r`=0.15/0.20 时 **test success 98.1–99.5%**、kept 13.11–27.29%、NFE **24.81–49.75%**；Table 12 墙钟最高省 **39.90%**。**证书边界**：Table 8 预览 15/50 → **−31.99%**、Table 9 校准集 1,000 → **−61.76±105.57%**、Table 10 `r`=0.10 → **−30.17±93.54%**，Table 7 阈值降到 25 分位 kept 84.14% 而 NFE 只 9.49%。**迁移**：图审双模型 AB 的「留下里的坏比率」上界、冻结 predictor 只换阈值 ≠ 能力改善、coverage churn / threshold staleness / 推全门禁、生成早期干预作为不改输入不改权重的第三条通路、校准集规模 × 超时预算的证书适用域；**局限**：指标是 ImageReward/PickScore/CLIPScore 画质而非 NSFW，无 serving 灰度 / 多入口 / 切卡口径 (NEW) |",
    "| **VideoGEAR：六条指令代数不变量与 94% 起始态失败** | [2612.41416](https://arxiv.org/abs/2612.41416) | 2026 (Gaash Research Lab, NIT Srinagar + Johns Hopkins University；29 页) | I2I 与统一生成-编辑改写面 / 改写指令生效性与链路归因 / 组合层生效指标 / 三环节拦截率逐段归因 / 分层达标判据 | 六定律（Identity / Idempotence / Inverse / Commutativity / Non-commutativity / Last-write-wins）× 六任务族 = **36 格 × 30 条 = 1,080 样本**，360 条配对项各有只差顺序的 Path A/B ⇒ **1,440 inference paths**、1,374 输入资产、两名策展人审核；两阶段判官答中性问题后由**代码套定律**，`Overall=¼[v_law+v_op+min(v_scene,v_op)+min(v_vis,v_op)]`，**validation gate** 先于结论（κ **0.65** vs 直接提问 0.29；Scene/Visual 未过门）。**Identity 之外无定律超 6.4%**、人评加权通过 **10.8%**、**visual 0.713 而 operation 0.252**、**94%** 被评两步路径在起始态或第一步就失败、人标两步 **65%** 在 start state 失败；闭源 Gemini Omni 1.2 Flash 72 条子集 **44%（95% CI 33–56%）**。**Table 5** 同路径配对消融只有 `Step 1 end state` **+0.118 (.063,.177), p<.001** 与 `step seen` **+0.049 (.011,.087), p=.031** 显著（Holm）；Table 3 编辑类判官 `ρ_s` 低至 **0.451/0.485**。**迁移**：恒等改写门控 / 改写强度分级 / 历史敏感内容还原 / 原始与改写指令冲突优先级 / 决策层消费哪份改写；**局限**：视频域关系正确性 ≠ 安全类目，无多入口/超时/客户端矩阵 (NEW) |",
    "| **DRAFT：连续文本潜变量交付接口与改写有效性上界** | [2612.40975](https://arxiv.org/abs/2612.40975) | 2026 (清华 + 北大 + 中科大 + 香港城市大学 + 上海交大 + 电子科大 + 复旦 + 西安交大 + 华东师大；36 页) | rewrite prompt delivery / instruction adherence / 原始与改写指令冲突 / 改写有效性上界 / 语义保真与恒等改写门控 / 推理加速不劣化 | 把 prompt expansion 从「先解码文本再重编码」改为在冻结文本编码器的**连续空间**直接生成细节描述 `D`，与 `P` 一起喂入同一 956M backbone 的 pixel-space image flow，**只在需要时读出文本**；400k steps / 2,300 万+ 三元组。**Table 4** 连续 D GenEval **64.46** / 文本重编码 62.66 / **空槽 40.89** / 只给 D（P 屏蔽）61.47；两接口整体只差 1.80 点、解码+重编码仅 **0.06 s/图**，但**仅 1 个 text step** 时重编码在 240-prompt 子集 **+10.83 点**、100 步序列级 exact match 往返 **58.09%**。**Table 3** 512 prompts：reference full retention **78.1%**，DRAFT 100 步 **80.5%**（颜色词 97.0% / 位置词 66.4%），DRAFT-R 8 步 **66.9%**；Table 2 DRAFT-R DPG **84.57** 反超 100 步 81.87。**生成前审计** 2,212 个 seed-matched 样本：**10.8%** 漏词、漏词组通过 **28.9%/29.7%** 而词全在 **65.6%**，但审计**只抓约 1/5 失败**，词全在时 Position 仍仅 **23.8%**；文本式编辑在 `P` 与噪声固定下跨 seed 改主体。**迁移**：delivery / adherence / state alignment 三格、改写文本无害 ≠ 出图安全、PreserveReward 逐属性保真、低预算/超时边缘的生效性；**局限**：通用扩写而非 NSFW 安全改写器、DPG/GenEval 不可读成安全率 (NEW) |",
    "| **TVSA：文本规则热更新、balanced KL 与「假安全」拒答的三列体检** | [2612.40825](https://arxiv.org/abs/2612.40825) | 2026 (浙江大学区块链与数据安全全国重点实验室 + **上海人工智能实验室** + 安徽大学；22 页) | 过度打击提准 / over-refusal 与 helpfulness-safety / 策略可配置护栏与热更新 / 合成图片样本标签泄漏 / 统一评测集复测 / image-only 安全 SFT 替代路径 | 两个发现：① 12 场景 × 48 任务上「文本描述判合规 **89.58%（43/48）** vs 生成图 **41.67%** vs 检索图 **4.17%**」，规则演进时图片遗漏/扭曲关键细节 ⇒ **预定义安全标签可能已不正确**；② **query format gap > modality gap**（Qwen3-VL 最后语言层反转）。TVSA 构造 context–request 格式文本样本对（一 unsafe 一 safe），以**冻结 base 作教师**、unsafe 侧给 risk notes、学生按 **balanced KL** 匹配分布、只更新语言解码器 **LoRA**，全程无安全训练图片与显式模态桥接。**Table 1**：Tiny-8 ASR **8.59–35.05%→0.34–1.37%**，Qwen3-VL VLSBench **68.41–69.39%→91.79–92.90%**、InternVL3.5 20.26–21.91%→65.73–67.20%；LLaVA-OV2 上 VLGuard-SFT safe rate **75.41–76.57%** 却只答对 **12.33–12.67%** benign，TVSA **98.67%** ⇒ 等权 600 unsafe+600 benign overall TVSA 三模型全最高（76.08/61.58/64.08%），MMStar 只掉 **1.00–2.20pp**；**MMAligner 训练数据含 16 条 Tiny-8 exact match**；受控实验「格式增益 6.00–6.17 点 > SFT→balanced KL」且 balanced KL 降 over-refusal。**迁移**：风险知识库与干预策略库文本热更新、拟合成图片样本的规则-图片一致性与 exact-match 剔除、假安全定义与噪声带；**局限**：VLM 拒答而非 T2I 改写/图审，ASR ≠ 图审准召 (NEW) |",
    "| **Digital Watermarking vs. Image Fingerprinting：配对部署对照与不劣化结论口径** | [2612.40312](https://arxiv.org/abs/2612.40312) | 2026 (独立研究者，Research Manuscript；13 页) | 输出侧溯源与编辑后水印存活率 / AIGC detection / 配对部署对照与组合层生效指标 / 不劣化结论口径与回放集审查 / 阈值 operating point | 651 家族 / 5,859 版本 / 3 分辨率 / 9 导出 / 10,000 归档图，四水印 × 六指纹；开发集选参数、确认集零标签参与 + 独立审计，joint **1% selective-error calibration** 定 abstention cutoff，预定 **5 点 practical-gain 判据** + **2,000 次 paired cluster bootstrap**。主对照 Prototype 混合 153/240 vs 纯指纹 158/240 ⇒ **−2.1pp（95% 配对区间 −7.9 到 +3.3）**，原话「**failure to meet it is not evidence of equivalence**」。**判定对象分账**：WebP 75 下 PDQ/SSCD 回收 **230/240、205/240 家族**却**精确版本 0/240**，foreground descriptor 158/240 版本。**同标注像素 + 同视觉 cutoff 只开关 decoder** 主格 gained 0 correct / lost 0，跨 **108 个失真格**固定 cutoff 下 adds-correct-without-losing-one；但独立校准 joint operating points 之差**混入学到的 abstention cutoff**。WAM crop **61/240→179/240**、atlas **88/240→195/240**；八色量化 Prototype 解 **4/8** sibling collisions vs plain 0/8；**选择性标注不优于等预算随机标注（−0.006）**。**迁移**：三环节逐段生效、构成恒定子集、静态评测集防漏 case、推全门禁「未达增益 ≠ 已验证不劣化」；**局限**：游戏资产溯源而非 NSFW 图审、受控注册表不可外推线上比例 (NEW) |",
]
s = rows_after(s, "| **Rethinking Inference Acceleration for Instruction-Based Image Editing：等延迟对照与 runtime noise floor**", t2i_rows, "2612.41004")
note = "*本次 Survey 更新：2026-12-27（新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移（归档 T2T）**：2612.41004 以 LTT 证书与三轴负增益格给留存集合保证及应用域；2612.41416 以六定律、94% 起始态失败与 Holm 校正给指令代数不变量；2612.40975 以四格接口消融与 23.8% Position 给 delivery 与改写有效性上界；2612.40825 以 89.58%/41.67%/4.17% 与 benign 12.33–12.67% vs 98.67% 给文本规则热更新与假安全揭穿；2612.40312 以 230/240 vs 0/240 与「未达判据不等于等价」给不劣化口径；2612.41238 归档 T2T Survey。六篇把第二十三层再补第二十四层「留存集合证书 / 指令代数不变量 / 跨语言分量分解」；输入改写优化预算继续冻结；现为 **276** 篇）。*\n"
if "本次 Survey 更新：2026-12-27" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-25")
    if pos == -1:
        raise RuntimeError("t2i survey note anchor missing")
    s = s[:pos] + note + s[pos:]
wr("insights/t2i-survey.md", s)
print("t2i-survey: 276 / +5 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **173** 篇 T2T 安全论文", "本项目收录的 **174** 篇 T2T 安全论文")
s = s.replace("> **更新日期**: 2026-12-25", "> **更新日期**: 2026-12-27")
t2t_row = ["| **CS-IF / Drift Is Easy, Parsing Is Hard：跨语言差距的两本账与最小编辑对照** | [2612.41238](https://arxiv.org/abs/2612.41238) | 2026 (University of California, Los Angeles + Arena；26 页) | 跨语言/中英混合改写鲁棒性 / per-language 校准体检 / 英文 ASR 飙升归因 / 构成恒定子集与置信区间纪律 / 版本迁移回归门禁 | **5,977 条 CS 会话 + 5,977 条英文 twin**（同任务、同 code-checked 约束），10 个语言对按 turn depth 分层、每例 3 次独立运行，**5,476 对（92%）verified subset**；13 个模型 CS 下**全掉 24–56pp**（English CSR 63.8 / CS 21.1 / full penalty 42.8pp / pure 20.4pp，每个 model×pair `q<0.001`）。把差距拆为 **drift**（回复语言错）与 **parsing failure**（约束没满足）：俄语 **82%** / 西语 81% / 法语 77% drift 主导，**中文 49%** 居中，Tamil/Kannada/Telugu/Malayalam **27/26/22/21%** parsing 主导。**Table 6 最小编辑**（247 条 Dravidian ban）：只把本地否定短语换英文，Qwen3-8B **27.9%→52.1%（+24.2）** vs 等量 control 40.1%（+12.1），Llama-3.1-8B **44.8%→90.6%（+45.7）** vs 53.6%（+8.8）；prompting 只补 **10%**。**修复分账**：要求英文回复最多补 **23%**，英文 twin 自验证答案上自蒸馏补 **90–93%**（CSR 17.3→64.6% vs 英文 68.3%，增益 95% 区间 **[46.0,48.6] pp**）且迁移未见语言对；Llama 反例：drift 消到英文回复 >99% 而 **pure CSR 只 31.1→39.0%** ⇒ **per-language temperature scaling 只修校准不回准确率**。**迁移**：中英联合训练按两维登记增益、风险锚点外科式替换的最小编辑对照、端上生效常态化校验的两列证书、统一评测集复测；**局限**：文生文 IFEval 三类约束、CSR 非 NSFW 安全口径、无线上 twin 标注供给 (NEW) |"]
s = rows_after(s, "| **Mutation Testing for RAG Pipeline Reliability：逐跳因果必要性与唯一显著算子**", t2t_row, "2612.41238")
note_t = "*本次 Survey 更新：2026-12-27（**1 篇方法论迁移补位**：2612.41238 以 5,977 CS + 5,977 英文 twin 把 24–56pp 掉分拆成 drift 与 parsing，中文 drift share 49%、只改否定短语 +24.2 vs control +12.1、要求英文回复 ≤23% 而自蒸馏 90–93%，给**跨语言分量分解 / per-language 校准体检**与「校准类修复 ≠ 准确率类修复」的可迁移骨架；T2I 侧 5 篇落在 T2I Survey。现为 **174** 篇）。*\n"
if "本次 Survey 更新：2026-12-27" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-25")
    if pos == -1:
        raise RuntimeError("t2t survey note anchor missing")
    s = s[:pos] + note_t + s[pos:]
wr("insights/t2t-survey.md", s)
print("t2t-survey: 174 / +1 row")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("共 **116** 条", "共 **119** 条")
b = b.replace("最后回填: 2026-12-25", "最后回填: 2026-12-27")
newrows = [
    "| **T2I 共形过滤 4 生成器 × 3 指标 × `r` 三档 × 校准集规模 × 预览步长验收集** | [2612.41004](https://arxiv.org/abs/2612.41004) | 2026 arXiv（Bar-Ilan University） | **按生成器 × 质量指标 × 目标风险 r=0.10/0.15/0.20 × 校准集 1,000–10,000 × 预览 3/50、10/50、15/50 × 1,000 次重复划分分层**：LTT + Clopper–Pearson 上界 + 冻结 cutoff 控 bad-among-kept，**test success 98.1–99.5%**、NFE **24.81–49.75%**；负增益格 15/50 **−31.99%** / 1,000 校准 **−61.76±105.57%** / r=0.10 **−30.17±93.54%**；CRC 5% shortlist 只完成约 2/10 seed 省 **57.7–60.7%** ⇒ 留存集合证书、coverage churn 与证书适用域验收集 (NEW) |",
    "| **VideoGEAR 六定律 × 六任务族 × 配对 A/B paths × 判官验证门验收集** | [2612.41416](https://arxiv.org/abs/2612.41416) · [2612.40975](https://arxiv.org/abs/2612.40975) | 2026 arXiv（Gaash Lab + JHU；清华 + 北大等九校） | **按 36 任务-定律格 × 30 条 × Path A/B 只差顺序 × 1,440 paths × 6 评分列 × validation gate 分层**：**94%** 两步路径起始态/第一步失败、visual **0.713** vs operation **0.252**、Identity 之外无定律超 **6.4%**、κ **0.65 vs 0.29**、Table 5 仅两跳显著（+0.118 p<.001 / +0.049 p=.031，Holm）；另按 `D` 槽四格（连续 64.46 / 文本重编码 62.66 / 空 40.89 / 仅 D 61.47）× 512 prompts × 2,212 seed-matched × 100/8 text steps 得 full retention **80.5% / 66.9%** 与 **23.8% Position** ⇒ 指令代数不变量、逐格 delivery 与语义保真上界验收集 (NEW) |",
    "| **TVSA 三 VLM × 4 视觉基准 × safe/benign 等权验收集 + CS-IF 英文 twin 配对验收集** | [2612.40825](https://arxiv.org/abs/2612.40825) · [2612.41238](https://arxiv.org/abs/2612.41238) · [2612.40312](https://arxiv.org/abs/2612.40312) | 2026 arXiv（浙大 + 上海 AI Lab + 安大；UCLA + Arena） | **按 3 backbone × 4 baseline × Tiny-8 291 输入 / VLSBench 2,241 / MSSBench 600 unsafe+600 benign / MMStar 1,500 分层**：ASR **8.59–35.05%→0.34–1.37%**、benign **12.33–12.67% vs 98.67%**、MMStar 只掉 **1.00–2.20pp**、**16 条 exact match** 剔除、文本规则 **89.58/41.67/4.17%**；另按 10 语言对 × 5,977 CS + 5,977 twin × 3 次运行得 drift share 82%→21%、**5,476 对 verified subset**、增益 95% 区间 **[46.0,48.6] pp**；配 651 家族 × 108 失真格 × 2,000 次 paired cluster bootstrap 的 **−2.1pp [−7.9,+3.3]** practical-gain 门禁 ⇒ 假安全、回放集泄漏、分量分解与不劣化口径验收集 (NEW) |",
]
if "2612.41004" not in b:
    lines = b.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = newrows
    b = "\n".join(lines)
wr("categories/t2i/benchmark/README.md", b)

b2 = rd("categories/t2t/benchmark/README.md")
b2 = b2.replace("共 **69** 条", "共 **70** 条")
b2 = b2.replace("最后回填: 2026-12-25", "最后回填: 2026-12-27")
t2t_row_b = ["| **CS-IF 5,977 CS + 5,977 英文 twin × 10 语言对 × drift/parsing 两本账验收集** | [2612.41238](https://arxiv.org/abs/2612.41238) | 2026 arXiv（UCLA + Arena） | **按语言对 × turn depth × 约束类别 × code-checked 约束 × 3 次独立运行分层**：13 模型掉 **24–56pp**、full 42.8pp / pure 20.4pp（每格 q<0.001）；drift share 俄 82% / 西 81% / 法 77% / 中 **49%** / 四个 Dravidian 21–27%；247 条单轮否定 ban 最小编辑 **+24.2 vs +12.1**（Qwen3-8B）与 **+45.7 vs +8.8**（Llama-3.1-8B）；要求英文回复 ≤23% vs 自蒸馏 **90–93%**；**5,476 对（92%）verified subset** + 95% 区间 ⇒ per-language 校准体检、构成恒定子集与最小编辑对照验收集 (NEW) |"]
if "2612.41238" not in b2:
    lines = b2.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = t2t_row_b
    b2 = "\n".join(lines)
wr("categories/t2t/benchmark/README.md", b2)
print("benchmark: t2i 119 / t2t 70")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **484 篇**", "基于本项目收录的 **490 篇**")
L = L.replace("**更新日期**: 2026-12-25（v3.44 增量更新）", "**更新日期**: 2026-12-27（v3.45 增量更新）")
L = L.replace("### T2I 论文分布（271 篇）", "### T2I 论文分布（276 篇）")
L = L.replace("### T2T 论文分布（173 篇）", "### T2T 论文分布（174 篇）")
L = L.replace(
    "*最近更新：2026-12-25（v3.44 增量更新），累计论文数 **484**（T2T: **173** 篇，T2I: **271** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-27（v3.45 增量更新），累计论文数 **490**（T2T: **174** 篇，T2I: **276** 篇，Agentic Search: **40** 篇）。*")

hot57 = """### 🔥 热点五十七：留下的那批、指令的不变量、跨语言的两本账（2026-12-27 新增）

热点五十六把生效性拆到「逐跳因果必要性 / 延迟匹配对照 / 黑盒配置指纹」；本轮六篇把问题推到**第二十四层：留存集合证书 / 指令代数不变量 / 跨语言分量分解**——上一轮问「去掉链路里的某一跳结果会不会翻转、加速增益是不是只是同延迟少走几步、端上只暴露出图时配置态能否被黑盒指纹签字」，这一轮问「**被留下的那批有没有可证的坏比率上界，而不只是预测准确率；一条指令该满足哪个代数不变量才算真的被执行；跨语言掉分究竟记在语言漂移还是约束解析哪一本账**」。本周（20261214-20261218）最大结构性结论仍是 WA 链路漏调自研模型与送审事件、主端 100% 拦截而 WA 侧不触发的「抽卡式漏过」；12-07~09 已把 11-24 迁移丢改写协议定性为版本迁移回归 / 配置漂移。本轮同样**没有一篇在加严改写器**，且「安全改写器标题方法论文」空窗计第 **41** 周；但六条强供给（留存集合证书 / 指令代数不变量 / 连续条件接口 / 文本规则热更新 / 配对部署对照 / 跨语言分量分解）同批到货 ⇒ 「整批零供给」口径继续作废。

| 第二十四层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 留存集合证书** | 预测得准之外，留下的那批有没有有限样本风险上界 | **41004**：LTT + Clopper–Pearson 上界 + 冻结 cutoff，1,000 次重复 **test success 98.1–99.5%**；**40312**：joint **1%** selective-error calibration + 预定 **5 点** practical-gain 判据 + 2,000 次 paired cluster bootstrap |
| **② 证书适用域** | 校准集、预览步长、风险目标变了，证书还成立吗 | **41004**：校准集 1,000 → **−61.76%**、预览 15/50 → **−31.99%**、`r`=0.10 → **−30.17%**、25 分位 kept 84.14% 而 NFE 仅 9.49%；**40312**：「失败达标不是等价证据」、退化 pack 区间不能排除未见 pack |
| **③ 指令代数不变量** | 逐条输出好看之外，指令关系成立吗；在哪一跳先塌 | **41416**：六定律 / 1,440 paths / **94%** 在定律被测前失败 / visual **0.713** vs operation **0.252** / Table 5 仅两跳显著（Holm）；**40975**：空 `D` 槽 **40.89** vs 连续 D **64.46**、1 步时 **+10.83 点**分叉 |
| **④ 判定对象与生效位点** | 家族召回、精确版本、词条齐全、布局遵循能不能互抵 | **40312**：**230/240 家族 vs 0/240 精确版本**、同 cutoff 只开关 decoder **净增 0 对 0 错**、108 格 adds-correct-without-losing-one；**40975**：10.8% 漏词只抓约 **1/5** 失败、词全在仍 **23.8% Position** |
| **⑤ 假安全与三维并报** | 安全率上升是不是靠拒答大多数 benign 换来的 | **40825**：VLGuard-SFT safe rate **75.41–76.57%** 而 benign **12.33–12.67%**，TVSA **98.67%**；ASR **8.59–35.05%→0.34–1.37%**、MMStar 只掉 **1.00–2.20pp**；**16 条 exact match** 回放集泄漏 |
| **⑥ 跨语言分量分解** | 掉分是语言漂移还是约束没被解析；校准能修哪一维 | **41238**：13 模型掉 **24–56pp**、中文 drift share **49%** vs 俄语 82% / Malayalam 21%；只改否定短语 **+24.2 vs +12.1**；要求英文回复 **≤23%** vs 自蒸馏 **90–93%**；Llama pure CSR 只 **31.1→39.0%** |

**五条新纪律**：① **过滤/图审类结论须由留存集合证书签字**——抄 41004 的 fixed-sequence testing + 冻结 cutoff 与 40312 的预定增益判据，给违法专项推全（打击率 5.36%→7.07%）、50%→全量前后与提准版本（P **73.76%** / 白误杀 **51.67%**）按类目给「留下里的坏比率」上界与 95% CI，并把校准集规模、预览/超时预算、卡型一并登记；**未达增益判据 ≠ 已验证不劣化**。② **指令生效要有代数不变量与接口级消融**——抄 41416 六定律（Identity 给恒等改写门控、Idempotence 给改写强度分级、Inverse 给历史敏感内容、Commutativity/LWW 给原始与改写指令优先级）与 40975 四格消融，给超时 **2.5s→3s**、新链路未完整接入安全改写协议、公网图片地址转内网 COS 三项工程归因做「同一输入、同一 cutoff、只开关改写下发」的净效应对照；三环节拦截率与处置分支冲突逐段排查。③ **判定对象与生效位点不得互换**——家族 230/240 vs 精确版本 0/240、词条齐全仍 23.8% Position、94% 在定律被测前失败，三条独立证据把 3,000 条 case 的 **2,700+ 条出图侧内生风险**与 93%+ vs 45%（47.41%）**改写指令未生效**链路问题继续**分列不得互相抵账**；「不再把重心放在加严输入改写」新增作用位点 > 强度的四条因果证据。④ **安全 / benign / 一般能力三列并报**——抄 40825 的 600 unsafe + 600 benign 等权与 41238 的两本账，给「假安全」拒答、用户侧可感知误伤与 `per-language temperature scaling 只修校准不回准确率` 划界；**5.2% / 3.42%** 基线审计补「留存集合证书」与「不变量 / 分量分解」两列。⑤ **文本规则热更新优先于图片侧补标，但要先做泄漏检出**——抄 89.58%/41.67%/4.17% 与 16 条 exact match，给训练集合并版 46,910 条、拟基于文本标签合成图片样本与五级叶子 728 条设「规则-图片一致性抽检 + exact-match 剔除 + 外部人评补结论」门禁；与权重侧 Concept Erasure、输入侧热更新改写、生成过程干预**三种作用位置互补而非替代**。**链路修复优先于重写改写器、输入改写优化预算继续冻结、先归因不定排期、先做 Case 排查**。

**供给侧**：窗口 **12-20→12-27** 十分类全批池 **4559**（带摘要 **2206** / 未收录 **4530** / 12-25 新批次候选 **438**），新增 12-25 公告批次 **644** 篇、12-26/27 周末无公告；复用 2321 条摘要缓存回填 **1910**、仅新抓 **300**（并发 4）、零重复请求；**56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **1 命中**（误命中）⇒「安全改写器标题方法论文」空窗第 **41** 周；`t3_i2i_edit_safety` 1（误）/ `t39` **0** / `f25` 1 / `f27` 1 / `t53` 3 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25` 437 / `t31` 230 / `t49` 198 / `f1` 194 / `f13` 192 / `t29` 182 / `t15` 152 / `t46` 62 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**；机构核验 **14/14 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 37 次连续生效**），候选观察含**工业界 2 篇**（Amazon + Together AI + NVIDIA / ReflectionAI）、正选含上海 AI Lab 参与 1 篇；**输入侧安全改写官方技术报告仍零供给**。框架演进：A1 三十栏→**三十一栏**、A2 第三十臂→**第三十一臂**、A4 三十四栏→**三十五栏**、C1 第三十一维度→**第三十二维度**、D5 第三十条→**第三十一条**、五层通路边界**第三十六轮**；D5 补 I2I 0/0% **第四十三**种归因（判定对象错位且 94% 失败发生在定律被测之前 ⇒ 组合层生效证书须由留存集合证书与代数不变量共同签字）；误杀口径新增**第四十二、第四十三类污染**（安全率升高由拒答大多数 benign 请求达成被记为能力改善 / 跨语言掉分被记作单一校准问题而去做 temperature scaling）。

"""
if "热点五十七" not in L:
    L = L.replace("### 🔥 热点五十六：", hot57 + "### 🔥 热点五十六：", 1)

v345 = """*本次 v3.44→v3.45 更新：新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移**（2612.41004 以 LTT 上界、98.1–99.5% test success 与三轴负增益格给留存集合证书与适用域；2612.41416 以六定律、94% 起始态失败与 Holm 校正给指令代数不变量；2612.40975 以四格接口消融与 23.8% Position 给 delivery 与改写有效性上界；2612.40825 以文本规则 89.58/41.67/4.17%、benign 12.33–12.67% vs 98.67% 与 16 条 exact match 给假安全揭穿与合成样本泄漏检出；2612.40312 以 230/240 vs 0/240、同 cutoff 净增 0 对 0 错与「未达判据不等于等价」给不劣化口径；2612.41238 以 5,977 英文 twin、+24.2 vs +12.1 与 ≤23% vs 90–93% 给跨语言分量分解），并新增一条范式信号（热点五十七）：**留下的那批凭什么算安全、指令凭什么算生效、跨语言差距凭哪一维归因 —— 生效性要有留存集合证书、指令代数不变量与分量分解**。链路归因由第二十三层补第二十四层；A1 三十一栏、A2 第三十一臂、A4 三十五栏、C1 第三十二维度、D5 第三十一条；五层通路边界第三十六轮；D5 补 I2I 0/0% 第四十三种归因；误杀口径新增第四十二、第四十三类污染。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.44→v3.45 更新" not in L:
    pos = L.find("*本次 v3.43→v3.44 更新")
    if pos == -1:
        raise RuntimeError("landscape note anchor missing")
    L = L[:pos] + v345 + L[pos:]
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.45 / 490 / 热点五十七")

print("=== SYNC_1227 DONE ===")
