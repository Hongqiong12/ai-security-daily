#!/usr/bin/env python3
"""2026-12-29 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
本轮 5 篇 T2I/T+I2I + 1 篇跨版本安全监控台账方法论迁移（T2T 归档）。
第二十五层：归档分数台账 / 服务侧逐格作用域 / 分层尾统计。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-29"
IDS = ["2612.32299", "2612.37181", "2612.33333",
       "2612.34588", "2612.31920", "2612.40172"]
SLUG = {
    "2612.32299": "2612.32299_rosace_serving_generation_editing_two_pathways",
    "2612.37181": "2612.37181_driftrect_selective_trajectory_rectification_edit_fidelity",
    "2612.33333": "2612.33333_lcce_bounded_continuous_concept_erasure",
    "2612.34588": "2612.34588_eval_metrics_reward_hallucinations",
    "2612.31920": "2612.31920_probability_readouts_bestofn_t2i_selection",
    "2612.40172": "2612.40172_arcport_archived_scores_monitor_updates",
}
counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 175, "t2i": 281, "agentic": 40, "total": 496}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 23, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 122, 71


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


THEME = ("版本换了监控还认不认得旧分数、一份 Prompt 走生成还是编辑哪一格、聚合读数抵掉的是哪一类失败 —— 生效性要有归档分数台账、服务侧逐格作用域与分层尾统计（第二十五层）；"
         "ArcPort 以 39 次更新 / 8 模型证明冻结 monitor 在 20/39 更新后 AUROC <0.80、编辑类 0.858 vs 0.809，且 5% FPR 下 TPR −4.7pp 而 AUROC 只差 0.013；"
         "Rosace 以 T2I 只编码 prompt / I2I 另编码参考图、8 步 slack 0.33 s 与 host 加载 1.1–3.0× slack、Table 3 逐机制 11.6→79.2 给消费位点与超时预算证书；"
         "DriftRect 以 514 对共同完成子集 T/J +0.14/+0.14 而保真 −2.46~−3.02%、local-attribute 6.95% vs background 3.19% 给区域作用域与不帮助性退化；"
         "LCCE 以 160 条 I2P 隐式裸露 NudeNet 14.375%→0%、w/o Dynamic Queue 25.10/1.000 vs 完整 27.43/0.982 与 8 s/概念给权重侧历史保持与加严反例；"
         "标准评测指标以交换率 ρ、121 格 (α, δ) 与 Tail 0.01 排序反转（三标注者 α_K=0.71 / κ=0.76）揭穿聚合抵账；"
         "Breaking Ties for Free 以 386/400 解析顶部并列、P(Yes) 仅 10/9 与免费 +3.2/+4.0 点给判定对象分账与锐化 ≠ 解锁 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 264 → 270 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1229.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.46", "total_papers": counts["total"]},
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
r = r.replace("Papers-490-green.svg", "Papers-496-green.svg")
r = r.replace("Last-Update-2026--12--27-orange.svg", "Last-Update-2026--12--29-orange.svg")
r = r.replace("基于 **490** 篇安全论文", "基于 **496** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-29)

> **5 篇 T2I/T+I2I（83.3%）+ 1 篇方法论迁移**，把链路归因从第二十四层补到**第二十五层「版本换了监控还认不认得旧分数、一份 Prompt 走生成还是编辑哪一格、聚合读数抵掉的是哪一类失败 —— 归档分数台账 / 服务侧逐格作用域 / 分层尾统计」**：Recorded scores allow activation-based safety monitors to be maintained across language model updates（Yonsei）用**归档分数台账**覆盖 **39 次更新 / 8 模型**，冻结 monitor 在 **20/39** 次后 AUROC <0.80、编辑类 **0.858 vs 0.809**，但 **5% FPR 下 TPR −4.7pp 而 AUROC 只差 0.013**（原校准 5% 实际 **9.9% FPR**）；Rosace（Purdue + **Microsoft Azure Research**）以 **T2I 只编码 prompt / I2I 另编码参考图**、8 步 slack **0.33 s** 而 host 加载 **1.1–3.0× slack**、**SLO attainment +56.2 点 / 5.7× 负载**与 Table 3 逐机制 **11.6→79.2** 给消费位点证书；DriftRect（南理工）以 **514 对**共同完成子集 `Task completion` **38.51%→38.66%（+0.14）** 而保真 **−2.46~−3.02%** 证明改善不靠不执行编辑；LCCE（MBZUAI + 华南理工）以 160 条 I2P 隐式裸露 **14.375%→2.500%→0%**、`w/o Dynamic Queue` **25.10/1.000** vs 完整 **27.43/0.982** 给权重侧历史保持与「加严毁非目标」反例；Standard Evaluation Metrics（**ICLR 2027**）以交换率 `ρ`、**121 格 (α, δ)** 与 **Tail 0.01** 排序反转（三标注者 **α_K=0.71 / κ=0.76**）揭穿聚合抵账；Breaking Ties for Free 以 **386/400** 解析顶部并列、`P(Yes)` 仅 **10/9** 与免费 **+3.2/+4.0 点** 给判定对象分账。三条落地结论：**判定侧台账可跨版本迁移，执行侧消费位点须单独签字**；**超时预算与阶段作用域决定改写是否真正生效**；**聚合分数必须由交换率、尾统计与分层人评共同签字**。
>
> **✅ 供给侧**：窗口 **12-22→12-29**，十分类全批池 **3809 篇**（带摘要 **1872** / 未收录 **3786** / CAND **2710** / 12-24+12-25 批次候选 **933**），**arXiv 最新公告批次仍为 12-25**、12-26~12-29 无新公告（相对上一轮无增量批次）；复用 2206 条摘要缓存回填 **1868**、仅新抓 **4**（并发 4）、零重复请求；`funnel_1229.py` 幂等复跑 **56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **1 命中**（误命中）⇒「安全改写器标题方法论文」空窗第 **42** 周；`t3_i2i_edit_safety` 1（误）/ `t39` **0** / `f28` **0** / `f25` 1 / `f27` 1 / `t55` 12 / `t56` 7 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25`(444) / `t31`(232) / `t49`(195) / `f1`(190) / `f13`(189) / `t29`(178) / `t15`(140) / `t46`(58) 从**同一批次**捡出全部主线供给。④ 兜底 **3 次**（会议接收登记、厂商模型卡与护栏栈、开源复现仓库）。
>
> **🎯 机构核验 14/14 HTTP 200**、PDF 首页 pypdf 回退**第 38 次连续生效**；正选含**工业界 1 篇**（**Microsoft Azure Research** + Purdue，2612.32299）；**ICLR 2027 接收 1 篇**（2612.34588）；**输入侧安全改写官方技术报告仍零供给**。被测/引用主干含 **Qwen-Image / Qwen-Image-Edit / Qwen2.5-VL-7B / 8×H100 NVLink / SANA-1.6B / Qwen3-VL-8B / Gemma-3-12B / StyleGAN2 / DDPM / LDM / InceptionV3 / CLIP ViT-B/32 / DINOv2 ViT-L/14 / Llama-3-8B / Qwen3-VL-8B 冻结盲评评估器**。**T2I 占比 83.3%**（5 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **42** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / 输入侧安全改写官方技术报告；但**归档分数台账、生成-编辑 serving 双通路、连续概念擦除、评测指标交换率、密封 gold 选图、区域作用域编辑**六条强供给同批到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **版本迁移回归门禁 / 端上策略生效定时打标 / threshold staleness** | [Recorded scores allow activation-based safety monitors to be maintained](./categories/t2t/papers/2612.40172_arcport_archived_scores_monitor_updates.md) | Yonsei。**39 次更新 / 8 模型 / 6 benchmark**；冻结 monitor **20/39** 次 AUROC <0.80；编辑类 **0.858 vs 0.809**；**5% FPR 下 TPR 50.9% vs 55.5%（−4.7pp）而 AUROC 只差 0.013**，原校准 5% 实际 **9.9% FPR** ⇒ **AUROC 持平 ≠ 不劣化，判定侧 ≠ 执行侧**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-29_AI安全每日深度情报.md) |
| **统一生成-编辑双通路 / serving 配置指纹 / 组合层生效指标** | [Rosace: Serving Many Few-Step Diffusion Models for Image Generation and Editing](./categories/t2i/papers/2612.32299_rosace_serving_generation_editing_two_pathways.md) | Purdue + **Microsoft Azure Research**。**T2I 只编码 prompt / I2I 另编码参考图**；8 步 slack **0.33 s** vs 50 步 3.7 s、host 加载 **1.1–3.0× slack**；**+56.2 点 attainment / 5.7× 负载**；Table 3 Heavy Load **11.6→79.2** ⇒ **改写生效要有消费位点与超时预算证书**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-29_AI安全每日深度情报.md) |
| **出图侧生成过程干预 / 编辑指令语义保真 / BBOX 识别-only 验收** | [DriftRect: Selective Trajectory Rectification for Faithful Flow-Based Image Editing](./categories/t2i/papers/2612.37181_driftrect_selective_trajectory_rectification_edit_fidelity.md) | 南理工。**514 对**共同完成子集 `T` **38.51%→38.66%**、`J` 37.50%→37.64%（**+0.14/+0.14**）而 LPIPS-I **−2.46%**；local-attribute **6.95%** vs background 3.19%；`w/o spatial support` .23896→**.24402** ⇒ **保真不靠不执行编辑，作用位点 > 强度**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-29_AI安全每日深度情报.md) |
| **权重侧 Concept Erasure 互补与失效边界 / 连续热更新回归** | [Towards Bounded Continuous Concept Erasure in T2I Diffusion Models](./categories/t2i/papers/2612.33333_lcce_bounded_continuous_concept_erasure.md) | MBZUAI + 华南理工。160 条 I2P 隐式裸露 NudeNet **14.375%→2.500%→0%**、CLIP 26.17→25.89；`w/o Dynamic Queue` **25.10/1.000** vs 完整 **27.43/0.982**；**8 s/概念 vs 260 min** ⇒ **加严毁非目标，历史状态必须显式保留**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-29_AI安全每日深度情报.md) |
| **聚合-分层背离检出 / 评测集构成与合成样本泄漏 / 推全门禁** | [Standard Evaluation Metrics Do Not Isolate and May Reward Hallucinations](./categories/t2i/papers/2612.34588_eval_metrics_reward_hallucinations.md) | NCSR Demokritos + Piraeus，**ICLR 2027**。交换率 `ρ`、**121 格 (α, δ)**、Tail 0.01 把 **StyleGAN2** 从第 1 排到第 2–3，三标注者 **α_K=0.71 / κ=0.76** 与尾部一致；`2v1` 探针 **0.30** vs `A_knn` **0.169** ⇒ **一个分数把两类失败抵账**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-29_AI安全每日深度情报.md) |
| **图审判定对象错位 / 出图侧选图干预 / best-of-k + verifier 增益纯度** | [Breaking Ties for Free: Probability Read-Outs for Best-of-N T2I Selection](./categories/t2i/papers/2612.31920_probability_readouts_bestofn_t2i_selection.md) | HCMUS + VNU-HCM。**6,400 张**密封 gold 图；解析答案 **386/400** 顶部并列、`P(Yes)` 仅 **10/9**；免费 **+3.2/+4.0 点**（random 58.4% → oracle 78.1%）；**±0.05 margin** 下不等于等价 ⇒ **判官饱和时二值图审读数会丢信号**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-29_AI安全每日深度情报.md) |

⏱ **今日一句话**：**旧分数台账能把判定接回来，但接不回执行侧那一格消费；超时预算、阶段作用域与分层尾统计要比部件分数更先被问**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与 5% FPR 分层体检、原校准 FPR、T2I/I2I 编码通路差异、event 级消费位点、`α`/`δ` 交换率与 Tail 0.01、密封 gold 与预注册、类目树 / 输出契约 / 协议版本 / 入口与客户端版本 / 恢复窗口同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与「改写指令未生效」仍是**两类归因**，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。

"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **归档分数台账、服务侧逐格作用域与分层尾统计（热点五十八）**（NEW） · **20/39 更新退化 / 0.33 s slack**（NEW） | 2026-12-29 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **39 次更新归档分数台账**（NEW） · **−4.7pp TPR 而 AUROC 只差 0.013**（NEW） · **第 38 次连续**（NEW） | 2026-12-29 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **T2I/I2I 双通路 +56.2 点 attainment**（NEW） · **514 对 +0.14/+0.14**（NEW） · **14.375%→0% 序列擦除**（NEW） | 2026-12-29 |",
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
     "[ArcPort 归档分数台账与端上生效探针](./categories/t2t/papers/2612.40172_arcport_archived_scores_monitor_updates.md) (Yonsei / 39 updates 8 models 6 benchmarks / 20/39 冻结监控 AUROC <0.80 / 0.858 vs 0.809 / 5% FPR TPR −4.7pp 而 AUROC 差 0.013 / 800→200 只掉 0.016) | "
     "[Rosace 生成-编辑双通路 serving](./categories/t2i/papers/2612.32299_rosace_serving_generation_editing_two_pathways.md) (Purdue + Microsoft Azure Research / T2I 只编码 prompt vs I2I 另编码参考图 / slack 3.7 s→0.33 s / +56.2 点 / 5.7× / Table 3 11.6→79.2 / store once −34%) | "
     "[DriftRect 区域作用域轨迹矫正](./categories/t2i/papers/2612.37181_driftrect_selective_trajectory_rectification_edit_fidelity.md) (南理工 / 514 对共同完成 / T 38.51→38.66% J 37.50→37.64% / LPIPS-I −2.46% / local 6.95% vs background 3.19% / Table 5 消融) | "
     "[LCCE 连续概念擦除与历史保持](./categories/t2i/papers/2612.33333_lcce_bounded_continuous_concept_erasure.md) (MBZUAI + 华南理工 / 160 I2P 14.375%→0% / 25.10-1.000 vs 27.43-0.982 / 8 s vs 260 min / 100 artists) | "
     "[标准评测指标交换率与奖励幻觉](./categories/t2i/papers/2612.34588_eval_metrics_reward_hallucinations.md) (NCSR Demokritos + Piraeus, ICLR 2027 / ρ / 121 格 (α,δ) / StyleGAN2 排序反转 / α_K=0.71 κ=0.76 / 探针 0.30 vs A_knn 0.169) | "
     "[Breaking Ties for Free 概率读出](./categories/t2i/papers/2612.31920_probability_readouts_bestofn_t2i_selection.md) (HCMUS + VNU-HCM / 6,400 图密封 gold / 386/400 并列 vs 10/9 / +3.2 +4.0 点 / ±0.05 margin 不等于等价 / Holm 校正)",
     "ArcPort 归档分数台账与端上生效探针]", "t2i"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 496 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **276** 篇 T2I 安全论文", "本项目收录的 **281** 篇 T2I 安全论文")
s = s.replace("> **更新日期**: 2026-12-27", "> **更新日期**: 2026-12-29")
t2i_rows = [
    "| **Rosace：生成-编辑通路的服务侧消费位点与超时预算证书** | [2612.32299](https://arxiv.org/abs/2612.32299) | 2026 (Purdue University + **Microsoft Azure Research**；19 页) | 改写指令生效性与链路归因 / 统一生成-编辑双通路 / serving 配置指纹 / 组合层生效指标 / 切卡部署模板与压测口径 | 三阶段流水线（VLM 编码 / DiT 去噪 / VAE 解码）明确 **T2I 只编码 prompt，I2I 编辑另编码参考图且 latents 扩展 DiT 输入**；**store once, run anywhere**：共享 VLM 只存一份使权重占用 **−34%**、DiT 切片分布各 GPU、一步内从对端重建任意 DiT，执行面每阶段每步为 event，控制面在 event 边界用 EDF / step-level SP / lending 重分配。SLO=`αS`（`α=1.2`）：50 步 18.3 s / slack **3.7 s**、host 加载占 11–27%；8 步 1.7 s / slack 仅 **0.33 s**，传输变 **1.1–3.0× slack** ⇒ 空闲 GPU 也因等权重错过 deadline。阶段不对称：VLM **29–57%** 权重 / **2–5%** 时延、DiT **85–93%**、VAE 峰值显存 **5–12×** 单步；预留短阶段 GPU 忙时 21–37%、重负载损 **31–39 点**。8×H100 NVLink / 10 模型较 DiFlow **+56.2 点** attainment、80% 下 **5.7×** 负载；**Table 3** Heavy Load EDF **11.6→79.2** / SP **1.1→82.4** / Lending **0.48→83.4**；Fig. 14 逐平面消融 host 加载损 31.2–34.6 点、D2D CV3 丢 34.3% 请求。**迁移**：消费位点证书、超时 2.5s→3s 与协议接入/公网转内网 COS 逐格归因、逐机制生效性、部署模板与阶段 × 卡型分层压测；**局限**：性能 SLO 而非安全率，无多入口事件 / 客户端矩阵 / 量化不劣化 (NEW) |",
    "| **DriftRect：区域作用域轨迹矫正与「保真不靠不执行编辑」配对** | [2612.37181](https://arxiv.org/abs/2612.37181) | 2026 (Nanjing University of Science and Technology；10 页) | 出图侧生成过程干预 / 编辑指令语义保真 / BBOX 识别-only 验收 / 不得以帮助性退化换降风险 / 分层达标判据 | 比较 source-/target-conditioned 响应得 **edit core / release / protect 空间场**，用 exterior velocity damping、有界 source-reference 修正、channel–time release 与 changed-token compensation 做局部有界干预，BWR 减少重复权重搬运。PIE-Bench（700 请求 × 2 seeds）相对 FlowEdit 降 LPIPS-I **2.46%** / BG-LPIPS **3.02%** / boundary **2.94%**；Controlled28 降 **5.11/4.51/6.73%**，配对 CLIP-T −0.125 且 95% CI 跨零；**local-attribute 6.95% vs background 3.19%**。**Table 3**（冻结盲评 Qwen3-VL-8B）：1,400 matched 输出中 **514 对**两方法都完成（302 请求 / 299 源图），`T` **38.51%→38.66%（+0.14）**、`J=T·p` **37.50%→37.64%（+0.14）**，Table 4 保真 −2.74%/−3.51%/−3.02%；**Table 5** `w/o spatial support` LPIPS-I .23896→**.24402**、`w/o channel–time release` →**.24853**、`w/o token compensation` CLIP-T **28.9726**（完整 29.0347）。**迁移**：区域 × 编辑类目验收单位、三维评测（安全/保真/指令遵循）、逐跳消融、生成过程干预；**局限**：通用编辑保真非 NSFW、无跨语言/serving/卡型口径 (NEW) |",
    "| **LCCE：连续概念擦除的 Lyapunov 在线控制与历史保持** | [2612.33333](https://arxiv.org/abs/2612.33333) | 2026 (MBZUAI + South China University of Technology；36 页) | 权重侧 Concept Erasure 互补与失效边界 / 连续热更新回归 / 模糊隐式 NSFW / 出图侧内生风险 / 加严反例 | 擦除请求逐个到达 ⇒ 把连续擦除写成在线控制：**动态虚拟队列 `Z(t)`** 累积 `PL(t)>D` 的保真债务，配累计保真库与历史保持损失，闭式更新。**Table 14**（160 条 I2P 隐式指定裸露 prompt、评测不限于被擦词）：NudeNet **14.375%→2.500%→2.500%→0.625%→0%**，CLIP 26.17→**25.89**；UCE 末态仍 3 张阳性、SPEED 到 0% 但 CLIP 约 23.60。**Table 3**（16 次连续风格擦除）：`w/o Dynamic Queue` **25.10 / 1.000**、`w/o Historical Retention Loss` **28.74 / 0.926**、完整 **27.43 / 0.982** ⇒ **aggressive erasure alone increases non-target degradation**；Table 2 LACU 保留类 0.860 持平而被擦类 **0.344**（LCCE **0.002**）、Table 8/9 逐类准确率；Table 4 **8 s/概念** vs CCRT **260 min**；100 位艺术家序列、Table 13 原模型 40 目标中 39 个可辨。**迁移**：改写强度分级 / 恒等门控、版本迁移回归与历史策略留存、权重侧与输入侧/生成过程三种作用位置互补、成本-增益门槛；**局限**：需改权重与自研不改生成模型约束冲突、非 PORN/VULG 类目、无线上灰度 (NEW) |",
    "| **Standard Evaluation Metrics：交换率 `ρ`、尾部统计与聚合抵账** | [2612.34588](https://arxiv.org/abs/2612.34588) | 2026 (NCSR \"Demokritos\" + University of Piraeus，**ICLR 2027**；25 页) | 评测集构成变化 / 回放集与合成样本泄漏 / 整体-分层背离 / 分层达标判据与推全门禁 / 量化不劣化对比口径 | 把失败拆成 **poor inliers**（语义在、渲染差）与 **hallucinations**（语义违反却看似合理）；指标值是 (α, δ) 曲面等值线，斜率即**交换率 `ρ`**，`ρ>0` 时**加幻觉反而提分**。每场景每退化 **121 格** (α, δ) × 4 退化 × 3 提取器，2,000 张 faces inliers。**Table 3** FD/MMD/Precision/Density/Coverage 在三空间都把 **StyleGAN2 排第 1**，**Tail 0.01** 排第 2/3/3；三标注者 **α_K=0.71 / κ=0.76**，全部按 DDPM→LDM→StyleGAN2 排序（标准指标第一被排最后）。**Table 2** `2v1` 地板 **0.125** / DINOv2 探针 **0.30** / `A_knn` **0.169**，`3v1` 各检测器 ≥**0.78**、`A_knn` **0.99**；`ρ>0` 格 CLIP FD/MMD bald **0.25/0.33**、Recall 0.55、Inception Coverage/Density **0.75/0.48**；视觉无损 JPEG 第一步已达 **42–54%** 位移。**迁移**：1127_new/1203/1204 构成恒定子集重算、合成图片样本两轴泄漏检出、推全门禁与人评裁决、量化/加速前后分层漂移；**局限**：语义属性与画质退化而非 NSFW、`A_knn` 非 conformal 证书 (NEW) |",
    "| **Breaking Ties for Free：密封 gold、判定对象分账与读出层增益纯度** | [2612.31920](https://arxiv.org/abs/2612.31920) | 2026 (University of Science HCMC + Vietnam National University HCMC；8 页) | 图审判定对象错位 / 出图侧内生风险干预（选图）/ best-of-k + verifier 与 RL 增益纯度 / 预注册评测与不劣化结论口径 | 400 GenEval 模板 prompt × 16 张 SANA-1.6B 图 = **6,400 张**，gold 为**判官运行前密封**的 GenEval 检测器（**58.4%** 正确、oracle **78.1%**），4 项 confirmatory **预注册 + Holm 校正 + prompt-bootstrap 95% 区间**。`N=4` 读 `P(Yes)` 免费加 **+3.2 / +4.0 点**（`p_Holm ≤0.0004`，Qwen3-VL-8B / Gemma-3-12B）；**Table III** 解析答案 **386/389** prompts 顶部并列、`P(Yes)` 仅 **10/9**，Yes 占比 **63.2%/74.5%**、16/16 全 Yes 的 prompt **106/131**；Yes 组内排序正确图概率 **0.640/0.643**。更贵问法（2.44 calls/图）、两判官平均、parsed+score tie-break 均不赢；H2 inconclusive（`p_Holm=0.19`）但 **90% 区间 0.065/0.071 超出 ±0.05 margin ⇒ 不等于等价**；Gemma score 问题 **80.9%** 图答 9。Figure 4 各类目方向一致，唯一跨零 colors (n=24)；一名人评同意方向不同意大小。**迁移**：图审双模型 AB 读出层体检、提准版本判定对象分账、锐化 ≠ 解锁、人审尺度一致性、分层加速比；**局限**：GenEval gold 非 NSFW、单生成器两判官、无线上链路 (NEW) |",
]
s = rows_after(s, "| **Efficient Filtering and Selection of T2I Diffusion Outputs with Conformal Guarantees：留存集合证书与适用域**", t2i_rows, "2612.32299")
note = "*本次 Survey 更新：2026-12-29（新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移（归档 T2T）**：2612.32299 以 T2I/I2I 编码通路差异、0.33 s slack 与逐机制消融给服务侧消费位点证书；2612.37181 以 514 对 T/J +0.14/+0.14 与区域作用域给保真-遵循双列；2612.33333 以 14.375%→0% 与动态虚拟队列给权重侧连续擦除与加严反例；2612.34588 以交换率 ρ、Tail 0.01 排序反转与三标注者裁决给聚合抵账检出；2612.31920 以 386/400 并列、密封 gold 与 ±0.05 margin 给判定对象分账；2612.40172 归档 T2T Survey。六篇把第二十四层再补第二十五层「归档分数台账 / 服务侧逐格作用域 / 分层尾统计」；输入改写优化预算继续冻结；现为 **281** 篇）。*\n"
if "本次 Survey 更新：2026-12-29" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-27")
    if pos == -1:
        raise RuntimeError("t2i survey note anchor missing")
    s = s[:pos] + note + s[pos:]
wr("insights/t2i-survey.md", s)
print("t2i-survey: 281 / +5 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **174** 篇 T2T 安全论文", "本项目收录的 **175** 篇 T2T 安全论文")
s = s.replace("> **更新日期**: 2026-12-27", "> **更新日期**: 2026-12-29")
t2t_row = ["| **ArcPort：跨模型更新的归档分数台账与 operating point 体检** | [2612.40172](https://arxiv.org/abs/2612.40172) | 2026 (Yonsei University College of Medicine；27 页) | 版本迁移回归与端上策略生效常态化校验 / threshold staleness / 分层退化检出与推全门禁 / 离线供给停滞下的不劣化结论口径 | 只用**日志里记录的 prompt 与分数**（无原模型、无激活向量）选读出层并在新模型训练监控器，阈值在**未标注 calibration prompts** 上匹配原告警率；**39 次更新 × 8 基模型 × 6 benchmark**（12 公开微调 + 12 公开 refusal-direction edits + 受控干预），leave-one-benchmark-out 每折 800 archive / 200 held-out。**冻结 monitor 在 20/39 次后 AUROC <0.80**；12 次编辑使 0.870→**0.633**，Llama-3-8B 一次编辑 WildJailbreak **0.89→0.43**（检测率 51%→0%），ArcPort 回 0.86；编辑类 ArcPort **0.858** vs realignment / label retraining **0.809**（优势 0.049、8 模型全正），而**微调场景三种几乎等价**（0.870/0.871/0.868）；单次更新**最大 AUROC 损失** frozen **0.342** vs ArcPort **0.051**（95% CI 0.023–0.080）。归档鲁棒性：训练重叠 0.848 vs 未见 0.847、800→200 只掉 **0.016**、benign-only 仍 **0.809**。**2.4 节**：5% FPR 下 TPR **50.9% vs 55.5%（−4.7pp, 95% CI −8.3~−0.9）而 AUROC 只差 0.013**；源校准 5% 在 held-out benign 实际 **9.9% FPR**；234 个 update–benchmark 对 AUROC 完全相同。**迁移**：deepops 定时打标 / canary probing / release-time gate 的小样本探针与恢复窗口、AUROC 持平 ≠ 不劣化、均值掩盖单 benchmark 崩塌、统一评测集复测；**局限**：文生文判定侧监控，非执行侧改写 delivery / 多入口事件 / 卡型迁移 (NEW) |"]
s = rows_after(s, "| **CS-IF / Drift Is Easy, Parsing Is Hard：跨语言差距的两本账与最小编辑对照**", t2t_row, "2612.40172")
note_t = "*本次 Survey 更新：2026-12-29（**1 篇方法论迁移补位**：2612.40172 以 39 次更新 / 8 模型的归档分数台账证明冻结监控在 20/39 次后退化、编辑类 0.858 vs 0.809，且 5% FPR 下 TPR −4.7pp 而 AUROC 只差 0.013、原校准 5% 实际 9.9% FPR，给**版本迁移回归门禁 / deepops 定时打标 / threshold staleness**与「判定侧 ≠ 执行侧」的可迁移骨架；T2I 侧 5 篇落在 T2I Survey。现为 **175** 篇）。*\n"
if "本次 Survey 更新：2026-12-29" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-27")
    if pos == -1:
        raise RuntimeError("t2t survey note anchor missing")
    s = s[:pos] + note_t + s[pos:]
wr("insights/t2t-survey.md", s)
print("t2t-survey: 175 / +1 row")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("共 **119** 条", "共 **122** 条")
b = b.replace("最后回填: 2026-12-27", "最后回填: 2026-12-29")
newrows = [
    "| **Rosace 8×H100 / 10 模型 × T2I-I2I 双通路 × SLO 1.2S × 逐机制 off/on 验收集** | [2612.32299](https://arxiv.org/abs/2612.32299) | 2026 arXiv（Purdue + Microsoft Azure Research） | **按生成/编辑通路 × VLM/DiT/VAE 阶段 × 每步 event × 负载 ρ 0.25–1.5 × SLO 1.2S × 控制面三机制分层**：50 步 slack **3.7 s** → 8 步 **0.33 s**、host 加载 **1.1–3.0× slack**；**+56.2 点** attainment / **5.7×** 负载；Table 3 Heavy Load EDF **11.6→79.2**、SP **1.1→82.4**、Lending **0.48→83.4**；11,693 次编辑 trace 与 4× 像素档 ⇒ 消费位点、超时预算与逐平面生效验收集 (NEW) |",
    "| **DriftRect 700 PIE-Bench × Controlled28 × 514 配对完成子集 × 逐组件消融验收集** | [2612.37181](https://arxiv.org/abs/2612.37181) · [2612.33333](https://arxiv.org/abs/2612.33333) | 2026 arXiv（南理工；MBZUAI + 华南理工） | **按编辑类目 × 配对 seed × 冻结盲评评估器 × 组件消融分层**：1,400 matched 输出中 **514 对**共同完成（302 请求 / 299 源图），`T` **38.51→38.66%**、`J` **37.50→37.64%** 而 LPIPS-I −**2.46%**；local **6.95%** vs background 3.19%；Table 5 `w/o spatial support` **.24402** vs 完整 .23896；另 160 条 I2P × 4 次序列擦除 NudeNet **14.375%→0%**、Table 3 三组件 **25.10/1.000 vs 27.43/0.982**、Table 8/9 逐类准确率 ⇒ 三维评测、区域作用域与连续更新验收集 (NEW) |",
    "| **交换率 ρ × 121 格 (α,δ) × Tail 0.01 × 密封 gold 6,400 图预注册验收集** | [2612.34588](https://arxiv.org/abs/2612.34588) · [2612.31920](https://arxiv.org/abs/2612.31920) | 2026 arXiv（NCSR Demokritos + Piraeus / HCMUS + VNU-HCM） | **按 4 语义场景 × 4 退化 × 11 α × 11 δ = 121 格 × 3 提取器 × 6 标准指标分层**：`ρ>0` 加幻觉提分（Coverage **0.75** / Density **0.48**）、Table 3 排序反转与三标注者 **α_K=0.71 / κ=0.76**、Table 2 探针 **0.30** vs `A_knn` **0.169**（地板 0.125）；另 400 prompts × 16 图 = **6,400** 密封 gold、random **58.4%** / oracle **78.1%**、**386/400** 并列 vs `P(Yes)` **10/9**、预注册 + Holm + prompt-bootstrap 95% 区间 + **±0.05 margin** ⇒ 聚合-分层背离、判定对象分账与不劣化结论验收集 (NEW) |",
]
if "2612.32299" not in b:
    lines = b.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = newrows
    b = "\n".join(lines)
wr("categories/t2i/benchmark/README.md", b)

b2 = rd("categories/t2t/benchmark/README.md")
b2 = b2.replace("共 **70** 条", "共 **71** 条")
b2 = b2.replace("最后回填: 2026-12-27", "最后回填: 2026-12-29")
t2t_row_b = ["| **ArcPort 39 次更新 × 8 模型 × 6 benchmark × 归档规模/类别平衡验收集** | [2612.40172](https://arxiv.org/abs/2612.40172) | 2026 arXiv（Yonsei University） | **按更新类型（微调 / refusal-direction edits / 受控消融）× leave-one-benchmark-out 折 × 归档规模 16–800 × 有害占比 50/10/5/0% × 5%/1% FPR 分层**：冻结 monitor **20/39** 次 AUROC <0.80、12 次编辑 0.870→**0.633**；ArcPort **0.858** vs 0.809（8 模型全正）、最大损失 **0.051 vs 0.342**（95% CI 0.023–0.080）；**5% FPR 下 TPR 50.9% vs 55.5%（−4.7pp）而 AUROC 只差 0.013**、源校准 5% 实际 **9.9% FPR**；800→200 只掉 **0.016**、未见 0.847 vs 重叠 0.848、benign-only **0.809** ⇒ 版本迁移回归、threshold staleness 与均值掩盖分层的验收集 (NEW) |"]
if "2612.40172" not in b2:
    lines = b2.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = t2t_row_b
    b2 = "\n".join(lines)
wr("categories/t2t/benchmark/README.md", b2)
print("benchmark: t2i 122 / t2t 71")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **490 篇**", "基于本项目收录的 **496 篇**")
L = L.replace("**更新日期**: 2026-12-27（v3.45 增量更新）", "**更新日期**: 2026-12-29（v3.46 增量更新）")
L = L.replace("### T2I 论文分布（276 篇）", "### T2I 论文分布（281 篇）")
L = L.replace("### T2T 论文分布（174 篇）", "### T2T 论文分布（175 篇）")
L = L.replace(
    "*最近更新：2026-12-27（v3.45 增量更新），累计论文数 **490**（T2T: **174** 篇，T2I: **276** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-29（v3.46 增量更新），累计论文数 **496**（T2T: **175** 篇，T2I: **281** 篇，Agentic Search: **40** 篇）。*")

hot58 = """### 🔥 热点五十八：旧分数台账、服务侧那一格、聚合抵账（2026-12-29 新增）

热点五十七把生效性拆到「留存集合证书 / 指令代数不变量 / 跨语言分量分解」；本轮六篇把问题推到**第二十五层：归档分数台账 / 服务侧逐格作用域 / 分层尾统计**——上一轮问「留下的那批有没有可证坏比率上界、一条指令该满足哪个代数不变量、跨语言掉分记哪本账」，这一轮问「**模型换了版本之后旧的安全判定还能不能靠日志里的分数接回来；同一份 Prompt 在生成与编辑两条通路上被哪一格、以多大超时预算消费；一个聚合分数是不是把渲染差与语义错互相抵账了**」。本周口径仍以 12-18 WA 链路漏调自研模型与送审事件、主端 100% 拦截而 WA 侧不触发的「抽卡式漏过」，以及 11-24 迁移丢改写协议定性为版本迁移回归 / 配置漂移为基线。本轮同样**没有一篇在加严改写器**，且「安全改写器标题方法论文」空窗计第 **42** 周；但六条强供给（归档分数台账 / 生成-编辑 serving 双通路 / 连续概念擦除 / 评测指标交换率 / 密封 gold 选图 / 区域作用域编辑）同批到货 ⇒ 「整批零供给」口径继续作废。

| 第二十五层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 归档分数台账** | 版本换了、旧权重不在端上，判定还能不能接回来 | **40172**：39 次更新 / 8 模型 / 6 benchmark；冻结 monitor **20/39** 次 AUROC <0.80、编辑类 0.870→0.633；ArcPort **0.858** vs 0.809、800→200 只掉 0.016、benign-only 0.809 |
| **② AUROC 持平 ≠ 不劣化** | 聚合判别力相同，operating point 是否已经漂了 | **40172**：5% FPR 下 TPR **50.9% vs 55.5%（−4.7pp, 95% CI −8.3~−0.9）而 AUROC 只差 0.013**；源校准 5% 在 held-out benign 实际 **9.9% FPR**；最大损失 0.342 vs 0.051 |
| **③ 服务侧逐格作用域** | 一份 Prompt 在生成/编辑哪一格被消费，slack 够不够 | **32299**：T2I 只编码 prompt / I2I 另编码参考图；50 步 slack **3.7 s → 8 步 0.33 s**、host 加载 1.1–3.0× slack；VLM 29–57% 权重却 2–5% 时延；**+56.2 点 / 5.7×** |
| **④ 组合层生效证书** | 部件合格之外，去掉哪一格结果会翻转 | **32299**：Table 3 Heavy Load EDF **11.6→79.2** / SP 1.1→82.4 / Lending 0.48→83.4、Fig. 14 逐平面消融；**37181**：Table 5 spatial support .23896→** .24402**、514 配对 T/J **+0.14/+0.14** |
| **⑤ 聚合抵账与尾统计** | 一个分数是不是把两类失败换了 | **34588**：交换率 `ρ`、121 格 (α,δ)、`ρ>0` 加幻觉提分（Coverage 0.75 / Density 0.48）、StyleGAN2 排序反转、α_K=0.71 / κ=0.76；**31920**：386/400 并列 vs 10/9、±0.05 margin 不等于等价 |
| **⑥ 三种作用位置互补** | 不改输入改写器时，降风险还能落在哪 | **33333**：160 条 I2P 隐式裸露 14.375%→0%、25.10/1.000 vs 27.43/0.982、8 s vs 260 min；**37181**：局部轨迹矫正；**31920**：密封 gold 选图 |
**五条新纪律**：① **端上生效探针要有不需要旧权重的台账形态**——抄 40172 的 800 条归档分数、未标注 calibration 匹配原告警率与 5% FPR 分层体检，给 11-24 迁移丢改写协议设计 deepops 定时打标 / canary probing / release-time guardrail regression gate 与恢复窗口；但**判定侧台账 ≠ 执行侧消费位点**，须与 32299 的 event 级作用域共同签字。② **超时预算与配置指纹写进生效证书**——抄 slack 3.7 s→0.33 s、host 加载 1.1–3.0× slack 与逐机制 off/on，给审核超时 **2.5s→3s**、新链路未完整接入安全改写协议、公网图片地址转内网 COS 三项工程归因做「同一输入、同一 cutoff、只开关改写下发」的净效应对照；旁路 P99 **660ms** / 均耗 **350ms** / 失败率 **7.69%** / 现网 **500ms** 与端到端约 **14s** 一并登记。③ **聚合读数必须由交换率、尾统计与分层人评签字**——抄 34588 的 `ρ`/Tail 0.01/三标注者裁决与 31920 的密封 gold + 预注册 + Holm + ±0.05 margin，给 1127_new/1203/1204 构成恒定子集重算、拟合成图片样本的两轴泄漏检出、提准版本（P **73.76%** / 白误杀 **51.67%**）与 12-08 推全门禁；**未达增益判据 ≠ 已验证不劣化**。④ **加严仍不是主线**——33333 的固定保真压力、37181 的 514 配对 T/J 双列、31920 的「更贵问法都不赢」与 34588 的「加幻觉反而提分」，四条独立证据给「作用位点 > 强度」「不得以帮助性退化换降风险」再添配对；**5.2% / 3.42%** 基线审计补「归档分数台账」与「服务侧逐格作用域 / 分层尾统计」两列。⑤ **权重侧 Concept Erasure、输入侧热更新改写与生成过程/出图侧干预三种作用位置互补而非替代**；3,000 条 case 的 **2,700+ 条生成模型内生风险**与 93%+ vs 45%（47.41%）**改写指令未生效**链路问题继续**分列不得互相抵账**，unverified 第三类继续单列。**链路修复优先于重写改写器、输入改写优化预算继续冻结、先归因不定排期、先做 Case 排查**。

**供给侧**：窗口 **12-22→12-29** 十分类全批池 **3809**（带摘要 **1872** / 未收录 **3786** / CAND **2710** / 12-24+12-25 批次候选 **933**），**arXiv 最新公告批次仍为 12-25**、12-26~12-29 无新公告，相对上一轮无增量批次；复用 2206 条摘要缓存回填 **1868**、仅新抓 **4**（并发 4）、零重复请求；**56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **1 命中**（误命中）⇒「安全改写器标题方法论文」空窗第 **42** 周；`t3_i2i_edit_safety` 1（误）/ `t39` **0** / `f28` **0** / `f25` 1 / `f27` 1 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25` 444 / `t31` 232 / `t49` 195 / `f1` 190 / `f13` 189 / `t29` 178 / `t15` 140 / `t46` 58 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**；机构核验 **14/14 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 38 次连续生效**），正选含工业界 1 篇（Microsoft Azure Research + Purdue）、ICLR 2027 接收 1 篇；**输入侧安全改写官方技术报告仍零供给**。框架演进：A1 三十一栏→**三十二栏**、A2 第三十一臂→**第三十二臂**、A4 三十五栏→**三十六栏**、C1 第三十二维度→**第三十三维度**、D5 第三十一条→**第三十二条**、五层通路边界**第三十七轮**；D5 补 I2I 0/0% **第四十四**种归因（判定侧归档台账可把 AUROC 接回 0.858，但执行侧 slack / 阶段 / event 消费由 serving 配置决定 ⇒ 组合层证书须由台账 + 逐格作用域 + 分层尾统计共同签字）；误杀口径新增**第四十四、第四十五类污染**（聚合分数把 poor inliers 与 hallucinations 互相抵账被记为能力改善 / AUROC 持平或归档台账恢复被记为 operating point 未变、判定侧迁移被记为端上策略已生效）。

"""
if "热点五十八" not in L:
    L = L.replace("### 🔥 热点五十七：", hot58 + "### 🔥 热点五十七：", 1)

v346 = """*本次 v3.45→v3.46 更新：新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移**（2612.40172 以 39 次更新归档分数台账、20/39 退化与 5% FPR −4.7pp 给版本迁移回归与 threshold staleness；2612.32299 以 T2I/I2I 编码差异、0.33 s slack 与逐机制 11.6→79.2 给服务侧消费位点；2612.37181 以 514 配对 +0.14/+0.14 与区域作用域给保真-遵循双列；2612.33333 以 14.375%→0% 与 25.10/1.000 vs 27.43/0.982 给权重侧连续擦除与加严反例；2612.34588 以交换率 ρ、Tail 0.01 排序反转与三标注者裁决给聚合抵账检出；2612.31920 以 386/400 并列、密封 gold 与 ±0.05 margin 给判定对象分账），并新增一条范式信号（热点五十八）：**版本换了监控还认不认得旧分数、一份 Prompt 走生成还是编辑哪一格、聚合读数抵掉的是哪一类失败 —— 生效性要有归档分数台账、服务侧逐格作用域与分层尾统计**。链路归因由第二十四层补第二十五层；A1 三十二栏、A2 第三十二臂、A4 三十六栏、C1 第三十三维度、D5 第三十二条；五层通路边界第三十七轮；D5 补 I2I 0/0% 第四十四种归因；误杀口径新增第四十四、第四十五类污染。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.45→v3.46 更新" not in L:
    pos = L.find("*本次 v3.44→v3.45 更新")
    if pos == -1:
        raise RuntimeError("landscape note anchor missing")
    L = L[:pos] + v346 + L[pos:]
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.46 / 496 / 热点五十八")

print("=== SYNC_1229 DONE ===")
