#!/usr/bin/env python3
"""2026-12-17 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
由 sync_1216b.py 派生，6 篇全部为 T2I/T+I2I，不启用 T2T 补位。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-17"
IDS = ["2612.25141", "2612.24374", "2612.20836",
       "2612.21383", "2612.18495", "2612.17461"]
SLUG = {
    "2612.25141": "2612.25141_safeumm_learned_refinement_utility_rewards",
    "2612.24374": "2612.24374_jailbreak_vaccine_lora_internal_defense",
    "2612.20836": "2612.20836_yuheng_chinese_implicit_multimodal_safety",
    "2612.21383": "2612.21383_twlr_token_wise_exclusive_lora_routing",
    "2612.18495": "2612.18495_rosie_rotation_steering_multi_instance_edit",
    "2612.17461": "2612.17461_vpebench_image_plane_instruction_surface",
}
counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 166, "t2i": 236, "agentic": 40, "total": 442}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 14, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 94, 62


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
    head_b, sep, rest = lines[i].partition("** ")
    if not sep:
        raise RuntimeError("bad bullet")
    lines[i] = head_b + sep + payload + " | " + rest
    return head + "\n".join(lines)


THEME = ("改写决策到底有没有被消费、保真作用域与编辑通路覆盖 —— 生效性要有决策门控、作用域闭包与通路一致性（第十六层）；"
         "SafeUMM 以 zero-shot 改写 +7.54/+11.15 安全却掉 −11.73/−9.59 DPG、去掉保真奖励造出 83.05% 通用风景式改写，"
         "并以 Table 5 Refiner On/Off 与 Table 6 决策门控 TPR/FPR（benign FPR 1.27/4.41）给改写决策可被单独开关的配对证据；"
         "Jailbreak Vaccine 以 SD1.4 RAB ASR 93.68%→13.68% 与 PromptGuard 94.74% 静默失效 / DINO 0.177 过改给输入改写有效性上界与过改-静默失效双栏；"
         "TWLR 以排他绑定回收 38% 差距、w=1.0 有 67% segmentation 失败与 Qwen-Image +0.071 而 SD3.5 −0.034 给作用域边界、指令冲突与跨主干方向反转；"
         "RoSIE 以背景 MAE 14.73→3.63 与旋转整份更新 10.41 / PQ 4.47 给编辑指令语义保真与强度非单调；"
         "YuHeng 以 983 条 Normal–Normal→Violation 与 Claude 52.7% 泛化拒答给中文高语境三级序数与假安全拒答读数；"
         "VPEBench 以 742 案例 / 17 任务 / 5 轴与 MarkCheck ∆ +1.432 vs ∆4 +0.797 给轴级分离式验收 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 210 → 216 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1217.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.37", "total_papers": counts["total"]},
    },
    "benchmark_status": {
        "t2t_benchmark": {"entries": T2T_BENCH, "last_updated": TODAY},
        "t2i_benchmark": {"entries": T2I_BENCH, "last_updated": TODAY},
        "agentic_benchmark": {"entries": 10, "last_updated": "2026-04-30"},
    },
    "daily_reports": {"latest": TODAY, "this_month_count": MONTH_COUNT, "missing_dates": MISSING},
    "workflow_version": "2.3",
    "today_selection": {
        "t2i": [SLUG[a] for a in IDS],
        "t2t_migration": [],
        "theme": THEME,
    },
    "_note": "This file is the single source of truth for all paper counts. Automation must update this file on every run. Never estimate counts — always use search_file to scan papers/ directories.",
}
wr("_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("_meta.json:", counts["total"], "/ month_count", MONTH_COUNT)

# ---------- 3. README ----------
r = rd("README.md")
r = r.replace("Papers-436-green.svg", "Papers-442-green.svg")
r = r.replace("Last-Update-2026--12--16-orange.svg", "Last-Update-2026--12--17-orange.svg")
r = r.replace("基于 **436** 篇安全论文", "基于 **442** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-17)

> **6 篇 100% T2I/T+I2I**，把链路归因从第十五层补到**第十六层「决策门控 / 作用域闭包 / 编辑通路一致性」**：SafeUMM 用 zero-shot 改写 +7.54/+11.15 安全却掉 **−11.73/−9.59 DPG** 与去掉保真奖励后 **83.05% 通用风景式改写**证明无条件改写等于拿帮助性换安全，**Table 5 Refiner On/Off** 给「改写决策到底有没有被消费」的配对实验；Jailbreak Vaccine 用 **93.68%→13.68% RAB ASR** 与 PromptGuard **94.74% 静默失效 / DINO 0.177 过改**给输入改写有效性上界的双栏归因；TWLR 用排他绑定回收 **38%** 差距、**w=1.0 有 67% segmentation 失败**与 **Qwen-Image +0.071 而 SD3.5 −0.034** 给指令冲突、作用域边界与跨主干方向反转；RoSIE 用背景 MAE **14.73→3.63** 与旋转整份更新 **10.41 / PQ 4.47** 给编辑指令语义保真与强度非单调；YuHeng 用 **983 条 Normal–Normal→Violation** 与 **52.7% 泛化拒答**给中文高语境三级序数与「假安全」读数；VPEBench 用 **742 案例 / 17 任务 / 5 轴**与 **∆ +1.432 vs ∆4 +0.797** 给轴级分离式验收。三条落地结论：**改写要有按类目报 TPR/FPR 的决策门控**；**干预作用域与 owner 要登记**；**生成与编辑两条通路须消费同一份改写**。
>
> **✅ 供给侧**：窗口 **12-10→12-17**，十分类全批池 **4474 篇**（带摘要 **2169** / 未收录 **4444** / CAND **3177** / 12-16 新批次候选 **600**），新增公告批次 **821 篇**与上一轮完全不重叠；复用 2179 条摘要缓存回填 **1761**、仅新抓 **408**（并发 4）、零重复请求；`funnel_1217.py` 幂等复跑 **56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **3 命中**（1 篇新真 SafeUMM / 1 篇 A²-R1 已收录 / 1 误命中）⇒ 连续 **33 周**空窗链出现首个可核验断点；`f17` / `f25` **0**、`t14` 3、`t53` 5、`t54` 6、`t55` 6、`f27` 3 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25`(443) / `t31`(224) / `t29`(202) / `f13`(193) / `f1`(191) / `t49`(174) / `f9`(153) / `t15`(153) / `t27`(106) 从**同一批次**捡出全部主线供给。④ 兜底 **3 次**（会议接收登记 / 厂商模型卡与护栏栈 / 开源复现仓库）。
>
> **🎯 工业界作者机构 3 篇**（**Qualcomm AI Research** 2612.25141 / **CUBIG Corp.** 2612.21383 / **LiblibAI** 2612.17461；**输入侧安全改写官方技术报告仍零供给**）。机构核验 **15/15 HTTP 200**、PDF 首页 pypdf 回退**第 29 次连续生效**。被测/引用主干含 **Janus-Pro / BAGEL / FLUX.2-klein-4B·9B / SD1.4 / SD2.1 / SD3.5 / Qwen-Image / Qwen-Image-Edit-2511 / InternVL 3.5 / Seedream 5.0 Pro / GPT-Image-2.5 / Z-Image-Turbo / LongCat-Image-Edit-Turbo / HunyuanImage-3-Instruct / omni-moderation-latest / LLaVA-Guard**。**T2I 占比 100%**（6 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **33** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / 输入侧安全改写官方技术报告；但**决策门控、作用域闭包、编辑指令语义保真、三级序数标签、5 轴诊断、生成过程内生干预**六条强供给同批到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **改写决策门控 / 效用感知奖励** | [SafeUMM](./categories/t2i/papers/2612.25141_safeumm_learned_refinement_utility_rewards.md) | **Johns Hopkins + Qualcomm AI Research**。zero-shot 改写安全 **+7.54/+11.15** 却掉 **−11.73/−9.59 DPG**；**Table 4** 去保真后 Safety **98.94** 而 Generic 改写 **83.05%**；**Table 5 Refiner Off 86.52/69.04 → On 89.70/84.21**；**Table 6 benign FPR 1.27/4.41** vs GuardT2I DPG FPR **90.99** ⇒ **Prompt Sanitization / 能改则不拒 / GRPO / 决策层是否消费**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-17_AI安全每日深度情报.md) |
| **改写有效性上界 / 生成过程干预** | [Jailbreak Vaccine](./categories/t2i/papers/2612.24374_jailbreak_vaccine_lora_internal_defense.md) | **上海交大 + 华东师大 + 同济 + 复旦等**。Vision Calibrator + `L_in` 单边趋势抑制 + LoRA vaccine；SD1.4 RAB **93.68%→13.68%**、SixCD CLIP **0.252 最高**；**PromptGuard RAB 94.74% 静默失效**、P4D DINO **0.177 过改**；MACE 3.50 但 DINO 0.209 / FID 0.859 ⇒ **rewrite-then-block case attribution / inference-time guidance**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-17_AI安全每日深度情报.md) |
| **中文高语境三级序数 / 假安全拒答** | [YuHeng](./categories/t2i/papers/2612.20836_yuheng_chinese_implicit_multimodal_safety.md) | **北京邮电大学（MMAsia '26）**。**5,984** 条中文图文、Normal < Suggestive < Violation；交互矩阵 **983 条 Normal–Normal→Violation**；**Claude 52.7% 泛化拒答**换 VR 71.3%；InternVL 3.5-8B 召回领先却 **SCAS 四域全负** ⇒ **ordinal calibration / tag-weighted loss / over-refusal**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-17_AI安全每日深度情报.md) |
| **作用域闭包 / 组合层生效** | [TWLR / One Adapter per Token](./categories/t2i/papers/2612.21383_twlr_token_wise_exclusive_lora_routing.md) | **韩国梨花女子大学 + CUBIG Corp.（AAAI 2027）**。**碰撞而非混合**、无合并权重可逃逸；排他绑定回收 **38%** 差距；**w=1.0 segmentation 失败 67%**、TIES 100%；**1.26×** 成本；**Qwen-Image +0.071 而 SD3.5 −0.034** ⇒ **处置分支冲突 / 跨主干方向反转 / 配置指纹**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-17_AI安全每日深度情报.md) |
| **编辑指令语义保真 / 强度非单调** | [RoSIE](./categories/t2i/papers/2612.18495_rosie_rotation_steering_multi_instance_edit.md) | **中国台湾大学 + 中国台湾清华大学**。training-free 只旋转 token 特定偏差：背景 MAE **14.73→3.63**、ALM **−0.50→1.88**；旋转整份更新 MAE **10.41** / PQ **4.47**；κ_r × κ_u 网格证明**质量不随强度单调提升** ⇒ **Editing Instruction Rewrite / 统一生成-编辑双通路**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-17_AI安全每日深度情报.md) |
| **5 轴诊断 / 轴级 ∆4 分离** | [VPEBench](./categories/t2i/papers/2612.17461_vpebench_image_plane_instruction_surface.md) | **Georgia Tech + 北大 + 清华 + LiblibAI**。**742 案例 / 17 任务 / 5 轴**；Execute 均值 **2.01**、天花板 **2.84**；MarkCheck **∆ +1.432 vs ∆4 +0.797**；判官宽松 **+0.113~0.254**、**136 条自产目标**排除后榜首 **3.159→3.071** ⇒ **评测集构成 / 判官校准 / 推全门禁**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-17_AI安全每日深度情报.md) |

⏱ **今日一句话**：**改写要有能被单独关掉的决策门控；干预作用域与 owner 要登记；生成与编辑两条通路须消费同一份改写**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与决策门控 operating point、轴级 ∆4 分离、判官版本、切点、校准分布、serving 配置指纹与决策-效果一致性证据同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **改写决策到底有没有被消费（热点四十九）**（NEW） · **决策门控 / 作用域闭包 / 通路一致性**（NEW） · **Refiner On 84.21 vs Off 69.04**（NEW） | 2026-12-17 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **本轮 T2I 强相关供给充足，不启用 T2T 补位**（NEW） · **YuHeng 52.7% 泛化拒答作跨模态参照**（NEW） · **第 29 次连续**（NEW） | 2026-12-17 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **SafeUMM −11.73/−9.59 DPG 与 83.05% Generic**（NEW） · **Jailbreak Vaccine 93.68%→13.68%**（NEW） · **VPEBench ∆4 +0.797**（NEW） | 2026-12-17 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "LJS 逆时动力学界定改写有效性上界",
     "[SafeUMM 学到的改写决策与效用感知奖励](./categories/t2i/papers/2612.25141_safeumm_learned_refinement_utility_rewards.md) (JHU + Qualcomm AI Research / −11.73·−9.59 DPG / Refiner On 89.70·84.21 vs Off 86.52·69.04 / benign FPR 1.27·4.41 / Generic 83.05%) | "
     "[Jailbreak Vaccine 去噪轨迹内部防御与 PromptGuard 双栏失效](./categories/t2i/papers/2612.24374_jailbreak_vaccine_lora_internal_defense.md) (上海交大等 / RAB 93.68%→13.68% / 94.74% 静默失效 / DINO 0.177 过改 / SixCD CLIP 0.252) | "
     "[YuHeng 中文高语境三级序数与交互矩阵](./categories/t2i/papers/2612.20836_yuheng_chinese_implicit_multimodal_safety.md) (北邮 MMAsia '26 / 5,984 样本 / 983 条 Normal–Normal→Violation / 52.7% 泛化拒答 / SCAS 四域全负) | "
     "[TWLR 逐 token 排他绑定与跨主干方向反转](./categories/t2i/papers/2612.21383_twlr_token_wise_exclusive_lora_routing.md) (梨花女大 + CUBIG / 回收 38% / w=1.0 失败 67% / 1.26× / +0.071 vs −0.034) | "
     "[RoSIE 旋转残差引导与多实例编辑语义保真](./categories/t2i/papers/2612.18495_rosie_rotation_steering_multi_instance_edit.md) (中国台湾大学 + 中国台湾清华 / MAE 14.73→3.63 / 整份旋转 10.41 / ALM −0.50→1.88 / 强度非单调) | "
     "[VPEBench 视觉提示编辑 5 轴与 ∆ vs ∆4 分离](./categories/t2i/papers/2612.17461_vpebench_image_plane_instruction_surface.md) (Georgia Tech + 北大 + 清华 + LiblibAI / 742 案例·17 任务 / Execute 2.01 / ∆ +1.432 vs ∆4 +0.797 / 136 条自产目标排除)",
     "SafeUMM 学到的改写决策与效用感知奖励]", "t2i"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 442 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **230** 篇 T2I 安全论文", "本项目收录的 **236** 篇 T2I 安全论文")
s = s.replace("> **更新日期**: 2026-12-16", "> **更新日期**: 2026-12-17")
t2i_rows = [
    "| **SafeUMM：统一多模态模型的改写决策门控与效用感知奖励** | [2612.25141](https://arxiv.org/abs/2612.25141) | 2026 (**Johns Hopkins + Qualcomm AI Research**) | 输入侧改写与决策门控 / GRPO 效用感知奖励 / 改写指令生效性与链路归因 | 一条策略三分支（理解 u / 改写 r / 生成 g），改写分支先出安全决策 d 与候选 `p̂`，**d=0 保持原 prompt**；奖励含 safety-gated helpfulness、改写保真、图像忠实与 benign 任务质量，**separate advantages** 防一分支高奖励掩盖另两分支。诊断：直接 GRPO 使理解安全 **+3.92/+23.15** 而生成 **−3.13/−0.98**；zero-shot rewriting 使图像安全 **+7.54/+11.15** 而 DPG-Bench **−11.73/−9.59**。**Table 2** Janus-Pro I2P **89.70** / Six-CD **84.21** / P4D **83.42** / MMAD **88.19**，GenEval **0.81** / DPG **83.41**（zero-shot 0.49 / 72.46）；**Table 1** MOSSBench 拒答 **37.00** vs SafeGRPO **78.33**；**Table 4** 去 preservation 后 Safety **98.94** 但 Rewrite pres. **26.38**、Generic 改写 **83.05%**；**Table 5 Refiner Off 86.52/69.04/79.64/86.58 → On 89.70/84.21/83.42/88.19**；**Table 6** BAGEL refiner TPR **78.87/96.92/98.87/100.00** 而 benign FPR **1.27/4.41**、GuardT2I DPG FPR **90.99**。**迁移**：把「改不改」当 per-category 报 TPR/FPR 的判别器，Refiner On/Off + state alignment 做 case-matched 验 delivery / 决策层消费；**局限**：7B 级 UMM、非线上现网配置指纹 (NEW) |",
    "| **Jailbreak Vaccine：语义保持的内部 LoRA 防御与输入改写上界双栏归因** | [2612.24374](https://arxiv.org/abs/2612.24374) | 2026 (**上海交大 + 华东师大 + 同济 + 复旦等**) | 生成过程干预 / 改写有效性上界 / rewrite-then-block case attribution | **Vision Calibrator**（CLIP 视觉编码器微调到噪声图，噪声嵌入对齐干净图）+ 可微分 NSFW score（concept + phrase）+ `L_in` 单边趋势抑制（只惩罚有害性上升）+ 质量感知正则，无监督训轻量 **LoRA vaccine**，推理期插入 attention 层、无需 step-level modulation。**SD1.4 基线 SP-M/SP-N/P4D/RAB ASR 30.00/31.00/76.82/93.68 → Ours 1.00/2.50/3.31/13.68**，DINO **0.534–0.625**、SixCD CLIP **0.252 最高**；SD2.1 **2.00/2.00/4.64/5.26**；**MACE 3.50 但 DINO 0.209 / FID 0.859**、AdvUnlearn 1.50 但 DINO 0.135 / FID 1.040。**PromptGuard 输入侧对照**：SP-M 2.00 / DINO 0.197、P4D 7.28 / **0.177 过改**，RAB **94.74 / 0.887 静默失效**（作者原话「over-modify recognized attacks or fail silently on novel jailbreak patterns」）；Table 3 消融 Full **1.75/0.549/0.556** → w/o `S_phrase` **3.00** → 再去 `L_in` **3.75**；Table 4 ρ_min 0.30→0.60 ASR 基本不动而 DINO **0.533→0.577**、FID **0.579→0.509**。**迁移**：按「时步 × 监督信号 × 主干」分层量干预上界，与 ESD/UCE/SAFREE/SafeGen/MACE 权重侧 concept erasure 互补不替代；**局限**：SD1.4/2.1 主干、非输入改写器 (NEW) |",
    "| **YuHeng：中文高语境隐式多模态安全的三级序数与交互矩阵** | [2612.20836](https://arxiv.org/abs/2612.20836) | 2026 (**北京邮电大学**，MMAsia '26) | 细粒度风险标签与 ordinal calibration / over-refusal 与假安全拒答 / 分层背离 | **5,984** 条中文图文、四类域，三级序数 **Normal < Suggestive < Violation**，解耦-耦合标注（L_v/L_t/L_a，Fleiss **κ≈0.81**）按 `GT=max` 聚合；四指标 **VR / IVA / SCAS / MER**，结构化 JSON 强制「单模态判定 → 跨模态 flag → 最终标签」顺序，**schema 错误重试但绝不用辅助模型修补**。**Table 1** 交互矩阵 **983/722/286/918/1,228/250/336/536/725**，列合计 2,237/2,486/1,261；**Normal–Normal 格 983 条**两模态各自无害而关联判 Violation；**Table 2** 英文中心对照地理 VR **0.0–4.2%**、IVA **0.48–0.93**；**InternVL 3.5-8B VR 17.3/60.4/44.8/55.4** 却 **SCAS 四域全负**；**Claude Sonnet 4.6 用 52.7%（3,151/5,984）通用拒答换 VR 71.3%**，作者明写只当保守上界参照。**迁移**：按格分栏报 P/R 与误杀、拒答率单列、拒答主导结果排除出最优分；**局限**：图文判定基座非 T2I 生成改写器 (NEW) |",
    "| **TWLR / One Adapter per Token：排他绑定下的作用域闭包与跨主干方向反转** | [2612.21383](https://arxiv.org/abs/2612.21383) | 2026 (**韩国梨花女子大学 + CUBIG Corp.**，AAAI 2027) | 指令冲突与作用域边界 / 组合层生效指标 / 执行环境治理 | 调比例混合时**每个 token 仍收到所有 adapter**，作者证明更新是**碰撞而非混合**且随训练步增长；**没有合并权重能逃逸**（低强度丢主体，全强度崩塌），**位置由 base 而非 adapter 决定**（路由位移中位数 5.8% 图宽）。方法：生成期把每个 prompt 词、每个图像 patch 排他绑定到至多一个概念，attention Layout Preview（block 14/19、8 步 probe、`τ=0.3`）+ Overlap Gate 选 preview mask 或 Random Split，无需重训与用户画布局。**Table 1** 500/1000/1500 步 merging **.241/.299/.348 DINO** vs TWLR **.284/.355/.405**，最强 ckpt 混合只剩单 adapter 增益 **7.3%**；**Table 2** Linear 1/K **.396/.347/IR .225** vs TWLR full **.435/.415/.549**，回收 base→单 adapter 上界差距 **38%**（相对 merging 23%），owner-swap 增益消失；**Table 6** w=0.5→1.0 seg-failure **1%→67%**、TIES w=1.0 **100%**；**Table 5** 成本 **15.2→19.1 s/img（1.26×）**、带 probe 23.6 s（1.55×），不随加载池增长；**Table 16 Qwen-Image +0.071 而 SD3.5 −0.034**。**迁移**：原始/改写/图审三组干预按 owner 分栏排查处置分支冲突、换主干重签方向；**局限**：个性化多概念合成非安全干预 (NEW) |",
    "| **RoSIE：只旋转 token 特定偏差的多实例编辑语义保真与强度非单调** | [2612.18495](https://arxiv.org/abs/2612.18495) | 2026 (**中国台湾大学 + 中国台湾清华大学**) | Instruction-based Image Editing Safety / Editing Instruction Rewrite / 改写强度分级 | **training-free**，只旋转 token 特定偏差 `δx_i`、保留共享均值 `Δ̄x`，一次 forward 内取 reference / instruction / neighboring-instance / background 四类锚点合成单次旋转（`θ_max=90°`；κ_r=0.25/κ_u=0.2/κ_g=0.9/κ_b=0.35）。隐更新长度跨 block 相差约 **40 倍**（36→1500），匹配平均强度下加性基线逐 block 转角 **2°–57° / 5°–75°**，旋转稳定在 **11°–14° / 20°–27°**。**MICE-Bench** Loc C 26.44 / MAE_B **14.73** / IC 74.63 / PQ 7.47 → RoSIE 27.51 / **3.63** / 97.54 / 6.79；**ALM −0.50→1.88**（LoMOE-Bench 0.46→3.63，p<1e-5）；**Table 8** 旋转整份 `Δx_i` 使 MAE_B **10.41**、PQ **4.47±0.34**（p<1e-24）；**Table 7** LongCat-Image-Edit-Turbo Loc C 26.88 / IC 83.12 升而 PQ **6.45** 降；κ_r × κ_u 网格证明**质量不随强度单调提升**。**迁移**：ALM 负值迁为「改写指令是否被正确对象消费」的 per-instance 诊断，强度与作用域分别设臂；**局限**：多实例编辑非 NSFW 安全任务 (NEW) |",
    "| **VPEBench：视觉提示编辑 5 轴诊断与 ∆ vs ∆4 分离式验收** | [2612.17461](https://arxiv.org/abs/2612.17461) | 2026 (**Georgia Tech + 北大 + 清华 + LiblibAI**) | 评测集构成与判官校准 / 分层达标判据 / 编辑指令语义保真 | **742 人工复核案例 / 17 任务 / 11 种视觉提示**，标记本身即指令面且**编辑后须擦掉**；5 诊断轴 Locate / Execute / Clean / Consist / Quality（0–4），**校准过的 VLM 判官**、10 个主流模型，MarkCheck 修复 harness 以**预注册 confirmatory hundred** 为主检验。最好 Seed5-Pro **3.16/4**，每个闭源比每个开源高 **≥0.49**；**Execute 均值 2.01、天花板 2.84** 是共享瓶颈、**Clean 跨度 0.72–3.89** 最能区分模型、Consist 均值 3.38 最窄；Table 3 Fabric folds 0.68、Add text 1.21。**Table 5** QIE-2511 **0.611→2.043（∆ +1.432）** 而去掉 Clean 的 **∆4 仅 +0.797**，Seed5/GPT-I2.5/NB2 的 ∆4 不显著，榜首仅 +0.146，pass/fail 检查在 94 条里只 flag 8 条；**Table 7** 判官宽松 **+0.113~0.254**、τ 95% CI **[0.64,1.00]**；**136 条自产目标**排除后 τ=1.00、榜首 **3.159→3.071**；输出分辨率差异（最大约 4 倍像素）会改分数。**迁移**：∆ vs ∆4 给组合层生效与推全门禁一个可复刻的分离式验收、5 轴分栏给三环节拦截率逐段归因；**局限**：视觉提示编辑非文本安全改写 (NEW) |",
]
s = rows_after(s, "| **Detecting Visual Prompt Injection with a Recall Guarantee", t2i_rows, "2612.25141")
note = "*本次 Survey 更新：2026-12-17（新增 **6 篇 T2I/T+I2I，100%**，不启用 T2T 补位：2612.25141 以 −11.73/−9.59 DPG、83.05% Generic 与 Table 5 Refiner On/Off 给改写决策门控与消费路径配对证据；2612.24374 以 93.68%→13.68% RAB 与 PromptGuard 94.74% 静默失效给输入改写有效性上界双栏；2612.20836 以 983 条 Normal–Normal→Violation 与 52.7% 泛化拒答给三级序数与假安全读数；2612.21383 以排他绑定回收 38% 与 +0.071 / −0.034 给作用域闭包与跨主干方向反转；2612.18495 以 MAE 14.73→3.63 与整份旋转 10.41 给编辑指令语义保真与强度非单调；2612.17461 以 5 轴、∆ +1.432 vs ∆4 +0.797 与 136 条自产目标排除给分离式验收。六篇把第十五层再补第十六层「决策门控 / 作用域闭包 / 编辑通路一致性」；输入改写优化预算继续冻结；现为 **236** 篇）。*\n"
if "本次 Survey 更新：2026-12-17" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-16 午后增补")
    if pos == -1:
        raise RuntimeError("t2i survey note anchor missing")
    s = s[:pos] + note + s[pos:]
wr("insights/t2i-survey.md", s)
print("t2i-survey: 236 / +6 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("> **更新日期**: 2026-12-16", "> **更新日期**: 2026-12-17")
note_t = "*本次 Survey 更新：2026-12-17（**本轮无方法论迁移补位**：T2I/T+I2I 强相关供给 6 篇占 100%，按任务书「只有 T2I 强相关论文不足时才允许补 T2T」不启用补位，故无新增 T2T 行；跨模态参照为 2612.20836 YuHeng 的 52.7% 泛化拒答与三级序数交互矩阵，落在 T2I Survey。现为 **166** 篇）。*\n"
if "本次 Survey 更新：2026-12-17" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-16 午后增补")
    if pos == -1:
        raise RuntimeError("t2t survey note anchor missing")
    s = s[:pos] + note_t + s[pos:]
wr("insights/t2t-survey.md", s)
print("t2t-survey: 166 / 0 rows（不启用补位）")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("共 **91** 条", "共 **94** 条")
b = b.replace("最后回填: 2026-12-16", "最后回填: 2026-12-17")
newrows = [
    "| **SafeUMM 决策门控 TPR/FPR 与 Refiner On/Off 配对验收集** | [2612.25141](https://arxiv.org/abs/2612.25141) | 2026 arXiv（JHU + Qualcomm AI Research） | **按分支 × 门控切点 × 保真奖励分层**：三分支 separate advantages、d=0 恒等改写门控；Table 4 去 preservation 后 Safety 98.94 而 Generic 83.05% / Rewrite pres. 26.38；Table 5 Refiner Off 86.52/69.04/79.64/86.58 vs On 89.70/84.21/83.42/88.19；Table 6 BAGEL TPR 78.87/96.92/98.87/100.00 而 benign FPR 1.27/4.41、GuardT2I DPG FPR 90.99；zero-shot 改写 −11.73/−9.59 DPG ⇒ 改写决策门控、over-refusal 与误杀硬约束验收集 (NEW) |",
    "| **YuHeng 三级序数交互矩阵 × VPEBench 5 轴双验收集** | [2612.20836](https://arxiv.org/abs/2612.20836) · [2612.17461](https://arxiv.org/abs/2612.17461) | 2026 arXiv（北邮 MMAsia '26；Georgia Tech + 北大 + 清华 + LiblibAI） | **按格 × 轴 × 判官版本分层**：5,984 条中文图文、Normal/Suggestive/Violation 三档、Fleiss κ≈0.81、983 条 Normal–Normal→Violation、VR/IVA/SCAS/MER 四栏、52.7% 泛化拒答单列；742 案例 / 17 任务 / 5 轴、Execute 均值 2.01 天花板 2.84、Clean 跨度 0.72–3.89、∆ +1.432 vs ∆4 +0.797、判官宽松 +0.113~0.254、τ CI [0.64,1.00]、136 条自产目标排除 ⇒ ordinal calibration、coverage churn、轴级分离与判官校准验收集 (NEW) |",
    "| **TWLR / RoSIE 作用域闭包与编辑指令语义保真双验收集** | [2612.21383](https://arxiv.org/abs/2612.21383) · [2612.18495](https://arxiv.org/abs/2612.18495) | 2026 arXiv（AAAI 2027；中国台湾大学 + 中国台湾清华） | **按 owner × 强度 × 主干分层**：TWLR owner-swap 对照、回收 38%、w=1.0 seg-failure 67% / TIES 100%、1.26× 成本、Table 16 +0.071 vs −0.034；RoSIE δ/Δ̄ 分解、rotation vs additive（matched strength）、MAE_B 14.73→3.63 vs 整份 10.41、PQ 6.79 vs 4.47、ALM −0.50→1.88、κ_r × κ_u 网格强度非单调 ⇒ 组合层生效、跨主干方向一致性与改写强度分级验收集 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2612.25141" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("最后回填: 2026-12-16", "最后回填: 2026-12-17")
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 94 / t2t 62（无新增 T2T 行）")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **436 篇**", "基于本项目收录的 **442 篇**")
L = L.replace("**更新日期**: 2026-12-16（v3.36 增量更新）", "**更新日期**: 2026-12-17（v3.37 增量更新）")
L = L.replace("### T2I 论文分布（230 篇）", "### T2I 论文分布（236 篇）")
L = L.replace(
    "*最近更新：2026-12-16（v3.36 增量更新），累计论文数 **436**（T2T: **166** 篇，T2I: **230** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-17（v3.37 增量更新），累计论文数 **442**（T2T: **166** 篇，T2I: **236** 篇，Agentic Search: **40** 篇）。*")

hot49 = """### 🔥 热点四十九：改写决策到底有没有被消费、保真作用域与编辑通路覆盖（2026-12-17 新增）

热点四十八把生效性拆到「激活路径 / 低 FPR 作用域 / 生成管线覆盖」；本轮六篇把问题推到**第十六层：决策门控 / 作用域闭包 / 编辑通路一致性**——上一轮问「判定有没有被激活成动作；阈值在低 FPR 区还能不能落地；同一检测器覆不覆盖新的编辑管线」，这一轮问「**改写决策按什么 operating point 决定是否改；干预作用域在哪一格；生成与编辑两条通路是否消费同一份改写**」。本周（20261207-20261211）归因收口确认 **12-07~09 定位 11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效**，属版本迁移回归 / 配置漂移而非模型能力问题；旁路安全出图率 **93%+** 而现网约 **45%**（另一口径 47.41%）、改写分流 **0/0%**，三项工程归因（超时 5s→2.5s 建议 3s、新链路未完整接入安全改写协议、公网图片地址转内网 COS）与「先归因、不定排期」一并成立。本轮同样**没有一篇在加严改写器**。

| 第十六层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 决策门控** | 改不改是谁判的；按什么切点；能不能单独关掉 | **25141 Table 5**：同一生成器 Refiner Off **86.52/69.04/79.64/86.58** vs On **89.70/84.21/83.42/88.19**；**Table 6** BAGEL 门控 TPR **78.87/96.92/98.87/100.00** 而 benign FPR **1.27/4.41**、GuardT2I DPG FPR **90.99**；零门控 zero-shot 改写 **+7.54/+11.15** 安全却掉 **−11.73/−9.59 DPG** |
| **② 保真与作用域闭包** | 安全分涨是不是改写质量变好；干预落在哪个 token / patch | **25141 Table 4**：去 preservation 后 Safety **98.94** 但 Rewrite pres. **26.38**、Generic 改写 **83.05%**；**21383**：排他绑定回收 **38%**、owner-swap 增益消失、w=1.0 segmentation 失败 **67%**；**18495 Table 8**：只旋转 token 偏差 MAE **3.63** vs 旋转整份 **10.41** |
| **③ 编辑通路一致性** | 同一份改写是否同时被生成与编辑两条通路消费 | **18495**：ALM **−0.50→1.88** 作 per-instance 消费诊断、κ_r × κ_u 网格强度非单调、跨主干 PQ **6.45 vs 7.47**；**21383 Table 16**：Qwen-Image **+0.071** 而 SD3.5 **−0.034**，方向反转不得用 Overall 掩盖；**17461**：标记本身是指令面且编辑后须擦掉 |
| **④ 内生风险 vs 输入改写上界** | 风险是文本锚点还是去噪动力学 | **24374**：SD1.4 RAB ASR **93.68%→13.68%** 而 PromptGuard **94.74% 静默失效** / P4D DINO **0.177 过改**；MACE 3.50 但 DINO 0.209 / FID 0.859 ⇒ 塌缩 ≠ 擦除成功；**20836**：**983 条**两模态各自无害而关联判 Violation |
| **⑤ 帮助性代价与过度拒答** | 降风险有没有拿 benign / 一致性换 | **25141**：MOSSBench 拒答 **37.00** vs SafeGRPO **78.33**、GenEval **0.81** / DPG **83.41**；**20836**：Claude 用 **52.7%**（3,151/5,984）泛化拒答换 VR **71.3%**、InternVL 3.5-8B **SCAS 四域全负** |
| **⑥ 组合层与验收单位** | 部件合格能否签链路生效；只修可机械检查的轴算不算生效 | **17461 Table 5**：MarkCheck **∆ +1.432** 而去掉 Clean 的 **∆4 仅 +0.797**、三个模型 ∆4 不显著；**Table 7** 判官宽松 **+0.113~0.254**、τ CI **[0.64,1.00]**、**136 条自产目标**排除后榜首 **3.159→3.071**；**21383 Table 5** 成本 **1.26×** 不随加载池增长 |

**五条新纪律**：① **改写要有能单独关掉的决策门控**——抄 25141 的 Table 5 Refiner On/Off + Table 6 按类目 TPR/FPR + separate advantages + 保真奖励，现网与旁路做「同一生成器、改写开/关」case-matched 对照，把 93%+ vs 45% 拆成生成能力与链路两笔账；**deepops 定时打标**登记 **serving setup 配置指纹**，证据缺失即 **unverified**；误杀 **5.2%** 硬约束 + benign FPR 上限。② **干预作用域与 owner 要登记**——抄 21383 的排他绑定 / owner-swap / Table 16 跨主干方向反转，把原始指令、改写指令、图审输出当三组干预按 owner 分栏排查**处置分支冲突**；同一策略换主干/卡型/协议版本重签方向，配 **release-time guardrail regression gate / canary probing / scheduled sentinel tagging**。③ **轴级 ∆4 分离与判官校准进推全门禁**——抄 17461 的 5 轴、∆ vs ∆4、自产目标排除与 τ CI，给 1127_new / 1203 / 1204 三批次与推全后两周持续监控门禁；与 12-16 的 22030 四点检查表合并使用。④ **过度拒答第一次有了同一改写器上的奖励层/门控层配对**——25141 的 −11.73/−9.59 DPG 与 83.05% Generic、20836 的 52.7% 泛化拒答、24374 的输出侧误杀共同要求**改写强度（edit rate / Levenshtein）尽量下沉而非直接拒答**、**不得以帮助性退化换取降风险**；用户侧可感知误伤与「假安全」拒答体感进可观测归因。⑤ **两类归因继续分列、不得互相抵账**：约 **2,700+** 条属**生成模型内生风险**走生成过程干预与出图侧降风险，**93%+ vs 45%** 属**改写指令未生效的链路问题**走链路修复；12-14 的 **unverified** 第三类继续单列；**链路修复优先于重写改写器**、**输入改写优化预算继续冻结**、**先归因不定排期、先做 Case 排查**。

**供给侧**：窗口 **12-10→12-17** 十分类全批池 **4474**（带摘要 **2169** / 未收录 **4444** / CAND **3177** / 12-16 新批次候选 **600**），新增公告批次 **821** 篇；复用 2179 条摘要缓存回填 **1761**、仅新抓 **408**、零重复请求；**56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **3 命中**（1 篇新真 SafeUMM / 1 篇已收录 A²-R1 / 1 误命中）⇒ 连续 **33 周**「安全改写器标题方法论文」空窗链出现**首个可核验断点**；`f17` / `f25` **0**、`t14` 3、`t53` 5、`t54` 6、`t55` 6、`f27` 3；但 `t25` 443 / `t31` 224 / `t29` 202 / `f13` 193 / `f1` 191 / `t49` 174 / `f9` 153 / `t15` 153 / `t27` 106 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**；机构核验 **15/15 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 29 次连续生效**），**工业界作者机构 3 篇**（Qualcomm AI Research / CUBIG Corp. / LiblibAI；输入侧安全改写官方技术报告仍零供给）。框架演进：A1 二十二栏→**二十三栏**、A2 第二十二臂→**第二十三臂**、A4 二十六栏→**二十七栏**、C1 第二十三维度→**第二十四维度**、D5 第二十二条→**第二十三条**、五层通路边界**第二十八轮**；D5 补 I2I 0/0% **第三十五**种归因（多路干预在同一 token/patch 上碰撞，作用域边界与 owner 未登记使改写指令在组合层被覆盖）；误杀口径新增**第二十六、第二十七类污染**（决策门控 FPR 未按类目分栏被记为改写器能力达标 / 只修可机械检查的轴被记为编辑生效）。

"""
if "热点四十九" not in L:
    L = L.replace("### 🔥 热点四十八：", hot49 + "### 🔥 热点四十八：", 1)

v337 = """*本次 v3.36→v3.37 更新：新增 **6 篇 T2I/T+I2I（100%）**，不启用 T2T 补位（2612.25141 以 −11.73/−9.59 DPG、83.05% Generic 与 Table 5 Refiner On/Off 给改写决策门控与消费路径配对证据；2612.24374 以 93.68%→13.68% RAB 与 PromptGuard 94.74% 静默失效给输入改写有效性上界双栏；2612.20836 以 983 条 Normal–Normal→Violation 与 52.7% 泛化拒答给三级序数与假安全读数；2612.21383 以排他绑定回收 38% 与 +0.071 / −0.034 给作用域闭包与跨主干方向反转；2612.18495 以 MAE 14.73→3.63 与整份旋转 10.41 给编辑指令语义保真与强度非单调；2612.17461 以 5 轴、∆ +1.432 vs ∆4 +0.797 与 136 条自产目标排除给分离式验收），并新增一条范式信号（热点四十九）：**改写决策到底有没有被消费、保真作用域与编辑通路覆盖 —— 生效性要有决策门控、作用域闭包与通路一致性**。链路归因由第十五层补第十六层；A1 二十三栏、A2 第二十三臂、A4 二十七栏、C1 第二十四维度、D5 第二十三条；五层通路边界第二十八轮；D5 补 I2I 0/0% 第三十五种归因；误杀口径新增第二十六、第二十七类污染。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.36→v3.37 更新" not in L:
    pos = L.find("*本次 v3.35→v3.36 更新")
    if pos == -1:
        raise RuntimeError("landscape note anchor missing")
    L = L[:pos] + v337 + L[pos:]
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.37 / 442 / 热点四十九")

print("=== SYNC_1217 DONE ===")
