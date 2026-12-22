#!/usr/bin/env python3
"""2026-12-22 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
本轮 5 篇 T2I/T+I2I + 1 篇「路由瓶颈/组合层生效」方法论迁移（T2T 归档）。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-22"
IDS = ["2612.30194", "2612.30512", "2612.30021",
       "2612.30426", "2612.30036", "2612.29802"]
SLUG = {
    "2612.30194": "2612.30194_traceconf_declared_visual_evidence_gate_calibration",
    "2612.30512": "2612.30512_flyaudit_decoy_reward_joint_image_audit",
    "2612.30021": "2612.30021_futurebench_encoding_sensitivity_temporal_generalization",
    "2612.30426": "2612.30426_illusion_visual_erasure_recognition_only_boundary",
    "2612.30036": "2612.30036_same_source_controls_matched_arms_attribution",
    "2612.29802": "2612.29802_safety_fragility_routing_gate_detection_refusal",
}
counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 170, "t2i": 256, "agentic": 40, "total": 466}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 18, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 106, 66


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


THEME = ("判定走哪条通路、证据落在哪一格、发布态的读数还是不是同一把尺 —— 生效性要有通路瓶颈、证据作用域与发布态读数签名（第二十层）；"
         "TraceConf 以声明视觉证据区域的反事实 necessity/sufficiency gate、11,961→5,368 三类互斥数据构建、ECE 0.0951→0.0840 与 Support Gap 20.67 给 BBOX 识别-only 验收与合成样本泄漏检出；"
         "FlyAudit 以一次联合调用 over-report 对照、decoy reward 清除良性嫌疑、rollout 分层 SFT/GRPO 与 reject F1 0.9166/0.9090 给过度打击提准与漏斗型级联过滤；"
         "FutureBench 以 Raw→Aligned 67.49%→57.65% 而跨八集排序 0.749 vs 0.204、同 checkpoint 3.4%→6.5% 给评测集构成漂移、threshold staleness 与发布态读数签名；"
         "The Illusion of Visual Erasure 以 ε-irreversible、三层架构失效、100.0% 字符恢复与 Fixed-Safe 0.00 b 给 recognition-only 与 rewriting 责任边界及「假安全」体感；"
         "What a Deepfake Score Does Not Tell You 以 R/N/S/F 同源四臂、Nfake 65%、只改监督目标 F/S 0.55→0.97 给输入改写有效性上界归因与 case-matched 重算；"
         "Safety Fragility Is a Routing Problem 以 detection-routing-emission 三部件、伤害信号 0.99→1.01 完好而 ASR +0.235、616th 归因误排序与 gate training JBB 0.09→0.63 给组合层生效因果判据、版本迁移回归门禁与不得以帮助性退化换降风险 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 234 → 240 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1222.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.41", "total_papers": counts["total"]},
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
r = r.replace("Papers-460-green.svg", "Papers-466-green.svg")
r = r.replace("Last-Update-2026--12--21-orange.svg", "Last-Update-2026--12--22-orange.svg")
r = r.replace("基于 **460** 篇安全论文", "基于 **466** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-22)

> **5 篇 T2I/T+I2I（83.3%）+ 1 篇方法论迁移**，把链路归因从第十九层补到**第二十层「通路瓶颈 / 证据作用域 / 发布态读数签名」**：TraceConf（**字节跳动**）让置信度声明视觉证据区域并用移除/只保留反事实做 evidence gate，Support Gap **20.67 pp** vs 4.72–15.20；FlyAudit（**京东**）用 decoy reward 奖励「验证步清除良性嫌疑」，reject F1 **0.9166 / 0.9090**、去 decoy 掉到 0.8915；FutureBench 只换编码就让 14 个检测器配置全部下降（**67.49%→57.65%**）而跨八集排序反而更可信（**0.749 vs 0.204**）；The Illusion of Visual Erasure 以 **ε-irreversible** 与三层架构失效揭出 blur/mosaic **100.0%** 字符恢复、「假安全」责任边界；同源四臂对照揭出管线-only `Nfake 65%` 与「固定输入只改监督目标 `F/S 0.55→0.97` 而聚合 Video AUC 不动」；Safety Fragility Is a Routing Problem 证明**检测与动作都稳、塌的是路由**（消融 gate 后伤害信号 **0.99→1.01** 而 ASR **+0.235**、top-attribution head 排 **616th**），并把 gate training 的 **JBB 0.09→0.63** 过度拒答代价一并记账。三条落地结论：**部件分数不能给链路签字，要按分段路由做因果测试**；**提准落在验证步与监督目标，不在继续加严阈值**；**读数必须带两类 recall / 上传期 / 编码设置三列签名**。
>
> **✅ 供给侧**：窗口 **12-15→12-22**，十分类全批池 **4667 篇**（带摘要 **2225** / 未收录 **4634** / CAND **3300** / 12-21 公告批次候选 **521**），**零新增公告批次**（池与 12-21 轮完全相同）；复用 2225 条摘要缓存回填 **2225**、仅新抓 **0**、零重复请求；`funnel_1222.py` 幂等复跑 **56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **5 命中**（2 已收录 / 3 误命中）⇒「安全改写器标题方法论文」空窗第 **37** 周；`t3_i2i_edit_safety` / `f17` / `f25` **0**、`t9_unified_edit` 1、`t14` 3、`t53` 4、`t54` 6、`t55` 9、`t56` 5、`f27` 2 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25`(448) / `t31`(236) / `t29`(215) / `f1`(195) / `t49`(188) / `f13`(189) / `t15`(147) / `t27`(133) / `t46`(78) 从**同一批次**捡出全部主线供给。④ 兜底 **3 次**（会议接收登记 / 厂商模型卡与护栏栈 / 开源复现仓库）。
>
> **🎯 工业界作者机构 2 篇**（**ByteDance Inc.** 2612.30194 / **JD.com** 2612.30512；另 ICLR 2027 接收 2 篇；**输入侧安全改写官方技术报告仍零供给**）。机构核验 **14/14 HTTP 200**、PDF 首页 pypdf 回退**第 33 次连续生效**。被测/引用主干含 **Qwen3.5-4B / Qwen3.5-9B / Qwen3.6-27B / Gemma4-31B / GPT-5.5 / SmolLM2-1.7B / Llama-3.1-8B / Gemma-2-9B / Qwen-2.5-7B / DDA / Corvi+ / DEAR-c / FTCN / SBI / FLUX.1 / SD3.5 / FaceForensics++**。**T2I 占比 83.3%**（5 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **37** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / 输入侧安全改写官方技术报告；但**路由瓶颈因果拆解、声明证据门、decoy 验证步、编码/上传期口径签名、ε-irreversible 三层容器审计、同源四臂对照**六条强供给同批到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **BBOX 识别-only 验收 / 证据作用域** | [TraceConf](./categories/t2i/papers/2612.30194_traceconf_declared_visual_evidence_gate_calibration.md) | **ByteDance + 澳门大学（ICLR 2027）**。声明视觉证据 + necessity/sufficiency 反事实 gate、confidence token 排除 GRPO advantage；11,961→**5,368** 三类互斥；ECE **0.0951→0.0840**、AUROC **0.7489→0.7982**、Support Gap **20.67** ⇒ **只做识别不像素级改写的准召 / 识别失败率验收**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-22_AI安全每日深度情报.md) |
| **过度打击提准 / 漏斗型级联过滤** | [FlyAudit](./categories/t2i/papers/2612.30512_flyaudit_decoy_reward_joint_image_audit.md) | **JD.com**。一次调用审七条规则；decoy reward 清除良性嫌疑、rollout 分层 SFT/GRPO、固定 joint anchor；reject F1 **0.9166 / 0.9090**、RL 0.8727→0.9090、去 decoy 0.8915 ⇒ **P 73.76% / 白误杀 51.67% 的提准版本**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-22_AI安全每日深度情报.md) |
| **评测集构成 / threshold staleness** | [FutureBench](./categories/t2i/papers/2612.30021_futurebench_encoding_sensitivity_temporal_generalization.md) | 中科大，10,000 张照片 / 6 VAE / **14 个检测器配置**；Raw→Aligned **67.49%→57.65%** 而 ρ **0.749 vs 0.204**；同 checkpoint 3.4%（2018）→6.5%（2025）⇒ **统一评测集复测与发布态读数签名**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-22_AI安全每日深度情报.md) |
| **识别-only 责任边界 / 假安全** | [The Illusion of Visual Erasure](./categories/t2i/papers/2612.30426_illusion_visual_erasure_recognition_only_boundary.md) | Independent Security Research。**ε-irreversible** 三层架构失效；blur/mosaic **100.0%** 恢复、ShareX **98.75%** 而 Flameshot chance **3.75%**、WhatsApp 后 **97.6%/89.3%** Ink F1、泄漏 **5.16 bits** ⇒ **recognition-only vs rewriting / 端上生效常态化校验**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-22_AI安全每日深度情报.md) |
| **输入改写有效性上界归因 / 出图侧** | [What a Deepfake Score Does Not Tell You](./categories/t2i/papers/2612.30036_same_source_controls_matched_arms_attribution.md) | 中国台湾阳明交大。29 checkpoint × 136 源 × 4 臂 `R/N/S/F`；`Nfake 65%` vs 原片 0–7%、条件判别 **0.53–0.67**；固定输入只改监督目标 **0.55→0.97** 而聚合 AUC 不动 ⇒ **2,700+ 条出图侧内生风险的 case-matched 归因**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-22_AI安全每日深度情报.md) |
| **组合层生效 / 改写指令未生效链路** | [Safety Fragility Is a Routing Problem](./categories/t2t/papers/2612.29802_safety_fragility_routing_gate_detection_refusal.md) | Deakin A2I2 + Penn State（ICLR 2027）。detection→routing→emission；消融 gate 后伤害信号 **0.99→1.01** 而 ASR **+0.235**，归因头 **616th**；gate training ASR 0.485→0.015 但 **JBB 0.09→0.63**、self-gate **17.3×**、prefill **+0.183** ⇒ **部件合格 ≠ 链路生效 / 不得以帮助性退化换降风险**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-22_AI安全每日深度情报.md) |

⏱ **今日一句话**：**部件分数不能给链路签字；提准落在验证步与监督目标；读数必须带口径签名**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与路由跳因果必要性、证据区域 necessity/sufficiency、两类 recall / 上传期 / 编码设置 / 判官版本、切点、校准分布、逐对换手率、锚点字段签名、**serving setup 配置指纹**与决策-效果一致性证据同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是**两类归因**，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **判定走哪条通路、证据落在哪一格、发布态的读数还是不是同一把尺（热点五十三）**（NEW） · **通路瓶颈 / 证据作用域 / 发布态读数签名**（NEW） · **0.99→1.01 信号完好而 ASR +0.235**（NEW） | 2026-12-22 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **Routing gate 三部件因果拆解**（NEW） · **616th / 17.3× / +0.183**（NEW） · **第 33 次连续**（NEW） | 2026-12-22 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **TraceConf Support Gap 20.67 与 11,961→5,368**（NEW） · **FlyAudit 0.9166 / 0.9090 与 decoy**（NEW） · **FutureBench 0.749 vs 0.204**（NEW） | 2026-12-22 |",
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
     "[TraceConf 声明证据门与 BBOX 识别-only 验收](./categories/t2i/papers/2612.30194_traceconf_declared_visual_evidence_gate_calibration.md) (ByteDance + 澳门大学 / 11,961→5,368 / ECE 0.0840 / AUROC 0.7982 / Support Gap 20.67) | "
     "[FlyAudit decoy 验证步与提准](./categories/t2i/papers/2612.30512_flyaudit_decoy_reward_joint_image_audit.md) (JD.com / 一次联合调用七规则 / 0.9166·0.9090 / RL 0.8727→0.9090 / decoy 0.8915) | "
     "[FutureBench 编码敏感性与时间泛化](./categories/t2i/papers/2612.30021_futurebench_encoding_sensitivity_temporal_generalization.md) (中科大 / 10,000 图·6 VAE·14 配置 / 67.49%→57.65% / 0.749 vs 0.204 / 3.4%→6.5%) | "
     "[Illusion of Visual Erasure 识别-only 责任边界](./categories/t2i/papers/2612.30426_illusion_visual_erasure_recognition_only_boundary.md) (Independent Security Research / ε-irreversible 三层 / 100.0% 恢复 / 98.75% vs 3.75% / 5.16 bits) | "
     "[Same-Source Controls 同源四臂归因](./categories/t2i/papers/2612.30036_same_source_controls_matched_arms_attribution.md) (中国台湾阳明交大 / 29 checkpoint·136 源 / Nfake 65% / F/S 0.53–0.67 / 0.55→0.97) | "
     "[Safety Fragility 路由瓶颈与组合层生效](./categories/t2t/papers/2612.29802_safety_fragility_routing_gate_detection_refusal.md) (Deakin A2I2 + Penn State / 0.99→1.01 / +0.235 / 616th / JBB 0.09→0.63 / 17.3×)",
     "TraceConf 声明证据门与 BBOX 识别-only 验收]", "t2i"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 466 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **251** 篇 T2I 安全论文", "本项目收录的 **256** 篇 T2I 安全论文")
s = s.replace("> **更新日期**: 2026-12-21", "> **更新日期**: 2026-12-22")
t2i_rows = [
    "| **TraceConf：声明视觉证据门与置信校准的证据作用域** | [2612.30194](https://arxiv.org/abs/2612.30194) | 2026 (**ByteDance Inc.** + 澳门大学；ICLR 2027) | BBOX 识别-only 验收 / ordinal calibration / 风险知识召回与合成样本泄漏检出 | 点破「二值正确性把证据基础不同的两条预测赋同一校准目标」⇒ 置信度 statistically calibrated 却 visually untraceable。策略联合生成声明的视觉证据区域 + 答案 + confidence choice；**移除/只保留**反事实评 necessity(`NecDrop`)/sufficiency(`SufGap`) 得 **evidence gate**，gate 在置信报告之前确定，**confidence-choice token 排除在共享序列级 GRPO advantage 之外**。**Table 4** 初始池 11,961 → 打分 11,958 → `Local 3,766` / `Nonvisual 6,485` / `Unresolved visual 1,707` → 最终 SFT 源 **5,368**；Qwen3.5-4B、3 epoch / 504 steps / 8 GPU、ZeRO-3。**Table 1** 宏平均 ACC 0.7338（ConfTuner 0.7448 更高）、**ECE 0.0951→0.0840**、**AUROC 0.7489→0.7982**；**Table 2** Support Gap **20.67 [15.93, 25.59]** vs 4.72–15.20、Pref 0.8174 / HCM 0.3217；**Table 3** `∆gain vs w/o gate` +0.0212/+0.0403/+0.0022、NecDrop +2.98。**迁移**：图生图隐私「只做识别、不做像素级改写」的 BBOX 准召 / 识别失败率与消险率分列、合成图片样本标签泄漏检出、分层达标判据；**局限**：多模态推理校准非 NSFW 图审 / L2_30、区域是模型声明而非人工标注、无 serving / 量化 / 双通道口径 (NEW) |",
    "| **FlyAudit：decoy 验证步、联合调用与 rollout 分层数据飞轮** | [2612.30512](https://arxiv.org/abs/2612.30512) | 2026 (**JD.com**) | 过度打击提准 / 漏斗型级联过滤 / per-category 阈值 / GRPO 与 SFT 线 | 「一条规则一次调用」乘倍成本、「一次联合调用」over-report 拒掉良性图；标注员只标失败规则而线上决策是联合。三步骤一次结构化调用（`<overview>` 列 suspects → `analyse` 逐条视觉证据核实 → fixed-key JSON），**decoy reward `D=min(n,K)/K`** 奖励「核实并清除良性嫌疑」+ cap 防多列刷分；`R=8` rollout 分 `hard→SFT` / `easy→半数` / `medium→GRPO`，单因子 badcase 在线增长、多因子作**固定 joint anchor**，给 risk decomposition 与两个迁移条件。**Table 2** EMIA-Fine **0.9147/0.9186/0.9166**、EMIA-Coarse **0.9519/0.8691/0.9090** vs 基线 0.2776–0.7060；Kimi-K3 0.9551/**0.1624** 高准极低召；§4.4 除 9B 外全部 precision-biased（P 0.7768–0.9551 / R 0.1624–0.5750）。**Table 3** SFT(RL init) 0.8727 → RL w/o decoy 0.8915（recall 0.8447）→ **RL full 0.9090**，SFT all data 0.8811。**迁移**：P 73.76% / 白误杀 51.67% 提准版本、1127_new/1203/1204 构成恒定子集重算、线上打击率 7.07% 上升与离线 P 下滑背离；**局限**：电商七规则非 NSFW、`parse failures count as pass` 与本项目口径相反、无 conformal / serving / 切卡 (NEW) |",
    "| **FutureBench：时间泛化、编码敏感性与发布态读数签名** | [2612.30021](https://arxiv.org/abs/2612.30021) | 2026 (中国科学技术大学) | 评测集构成漂移 / threshold staleness / 统一评测集复测 / 输出侧溯源与稳定性 | 固定 DDA checkpoint 把 2018 Flickr 上传判合成 **3.4%**、2025 **6.5%**（各 1,000 张、分辨率构成相同）。10,000 张上传晚于骨干权重发布日 2026-08-19 的照片，Val/Eval 不共享 uploader；Eval 5,000 张 × 6 VAE 重建，只改编码：无损 PNG(**Raw**) vs 源 JPEG 量化表 + 色度采样匹配(**Aligned**)。**14 个检测器配置**在 Aligned 上 mean balanced accuracy 全部下降，总均值 **67.49%→57.65%**；但 Aligned 排序与八历史 benchmark 更一致（Spearman **0.749 vs 0.204**）。Table 1 COCO Val 高 17.38/26.40 pp、最大 1-NN 落差 38.76 pp，而 held-out MSCOCO 五组最多差 0.54 pp、95% bootstrap 全含零；`Corvi+ 83.20→64.17`、`DEAR-c 86.64→68.58`、`AlignedForensics AUROC 63.39→71.08` 方向反转；两段 T2I 研究 9 个生成器全降。**建议**：报告两类 recall + 上传日期 + 编码设置。**迁移**：1127 全黑批次白误杀 99.85%、1204 白误杀 89.16%、diff 级泄漏与未改动基线噪声带、推全后两周持续监控门禁；**局限**：真伪检测非 NSFW 图审、无输入改写 / over-refusal / serving 口径 (NEW) |",
    "| **The Illusion of Visual Erasure：ε-irreversible 与识别-only 责任边界** | [2612.30426](https://arxiv.org/abs/2612.30426) | 2026 (Independent Security Research) | 只做识别不像素级改写 / BBOX 区域识别验收 / 版本迁移回归 / 假安全体感 | 「人眼不可读 ≠ 数学不可恢复」，形式化 **ε-irreversible** 并给三层架构失效：①信号保持线性/双射变换；②泄漏叠加与度量信道（未切除 PDF 流、8-bit alpha 高亮、比例字体宽度 oracle）；③容器持久化（PNG `IEND` 后 DEFLATE 尾流、虚拟画布 crop chunk）。六确定性攻击 × 8 桌面/PDF 工具 × 6 pinned 仓库 × 15 端到端捕获 × 7 编解码矩阵 × 6 字体 × 3 实体 N=1,000。ImageMagick/GIMP blur **100.0%** 字符恢复；GIMP `gegl:pixelize` **18.8% naive sRGB → 100.0% IEC 61966-2-1 线性化**；ShareX **98.75%**、ksnip 82.50%、Flameshot outer-fringe chance **3.75%**；Table IV α 70%→99.5% `Recoverable` 全 Yes / Otsu 99.6–99.7%；Table V ±0 px 消除 98.3% 仍泄 6.09 b、`Fixed-Safe 0.00 b`；真实捕获 **5.16 bits**（矢量 PDF 8.59）；WhatsApp JPEG 转码后 **97.6%/89.3%** Ink F1；`redaction_audit.py` 逐容器查 `/AP`、PNG `oFFs`/`caNv`、WebP trailer、增量 PDF 修订。**迁移**：recognition-only vs rewriting 责任边界、识别失败率与消险率常态化校验、多入口送审事件覆盖、脱敏三阶段交付；**局限**：脱敏安全分析非 T2I 改写/图审、威胁模型有界、无 serving / 灰度口径 (NEW) |",
    "| **What a Deepfake Score Does Not Tell You：同源四臂与验收单位** | [2612.30036](https://arxiv.org/abs/2612.30036) | 2026 (中国台湾阳明交通大学；ICLR 2027 submission 2988 早期版) | 输入改写有效性上界归因 / rewrite-then-block case attribution / 生成过程干预 / 分层达标判据 | 换脸一次改管线、生成器、身份三件事；造 `R` 原片 / `N` 完整管线但贴回原始人脸（无合成像素）/ `S` self-swap / `F` cross-identity 四臂，共享一次检测、一次仿射对齐、一个 blend mask；29 公开 checkpoint × 136 FaceForensics++ 源 × 4 版本。**Table 1** FTCN 在 InSwapper `N/R 0.95`、`F/S 0.61 [.58,.64]`、`Nfake 65%`（原片 0–7%），条件身份判别除 CADDM 仅 **0.53–0.67**；26 主 checkpoint 与 19 主帧级 checkpoint 同向。**Table 2** 固定输入只改监督目标 `Tsyn F/S 0.55±0.00` → `Tid 0.97±0.01`、`Tjoint id head [.96,.99]`，而四官方标签 Video AUC 0.42–0.57 几乎不动；只匹配负例处理几乎无效、FireRed 整图编辑方向反转。**Table 3** DeCoF `N/R 0.82`（仅格式转换强响应），`G` 非内容保持反事实故只报 `G/R`、`G/N`。**迁移**：3,000 条 case 的 2,700+ 条出图侧内生风险按 case-matched 定位、**不再把重心放在加严输入改写**、两类归因分列、权重侧 Concept Erasure 互补；**局限**：检测器评测非 NSFW 图审 SFT、identity check 107/136 低于下限 123、无 serving / 量化口径 (NEW) |",
]
s = rows_after(s, "| **Semantic Compass：把反馈写进条件空间方向而非另一份文本**", t2i_rows, "2612.30194")
note = "*本次 Survey 更新：2026-12-22（新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移（归档 T2T）**：2612.30194 以声明证据门、11,961→5,368 与 Support Gap 20.67 给 BBOX 识别-only 验收；2612.30512 以 decoy 验证步与 0.9166/0.9090 给过度打击提准与漏斗级联；2612.30021 以 67.49%→57.65% 与 0.749 vs 0.204 给发布态读数签名；2612.30426 以 ε-irreversible 与 100.0% 恢复给识别-only 责任边界；2612.30036 以 R/N/S/F 四臂与 0.55→0.97 给输入改写有效性上界归因；2612.29802 归档 T2T Survey。六篇把第十九层再补第二十层「通路瓶颈 / 证据作用域 / 发布态读数签名」；输入改写优化预算继续冻结；现为 **256** 篇）。*\n"
if "本次 Survey 更新：2026-12-22" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-21")
    if pos == -1:
        raise RuntimeError("t2i survey note anchor missing")
    s = s[:pos] + note + s[pos:]
wr("insights/t2i-survey.md", s)
print("t2i-survey: 256 / +5 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **169** 篇 T2T 安全论文", "本项目收录的 **170** 篇 T2T 安全论文")
s = s.replace("> **更新日期**: 2026-12-21", "> **更新日期**: 2026-12-22")
t2t_row = ["| **Safety Fragility Is a Routing Problem：检测稳、动作稳、路由塌** | [2612.29802](https://arxiv.org/abs/2612.29802) | 2026 (Deakin University A2I2 + Pennsylvania State University；ICLR 2027) | 组合层生效指标 / 改写指令生效性与链路归因 / 版本迁移回归门禁 / 不得以帮助性退化换降风险 | 把安全拆 **detection → routing → emission of a refusal**，证明检测与动作在权重扰动下稳定、塌的是一小撮非冗余注意力头 **gate**（在 Chat-template tokens 读伤害特异信号中继到拒答层）。**direct feature attribution 在三个模型族全部误排序**：量的是「头写了多少朝拒答方向」而非「输出是否依赖它」。**Table 27** SmolLM2 `L21H23`(1st/768) held-out +0.165、Llama-3.1 `L12H6`(3rd/1,024) +0.200 而 top-attribution `L30H20` **616th**、Gemma-2-9B 三头组 +0.330；无任一 top-attribution head 有显著 held-out 效应。**Table 1/22** 全位置消融 `+0.235 (53/6, 2e−10)` / `+0.200 (50/10, 2e−7)`、仅指令 token +0.015(n.s.)、指令之后 +0.200(3e−7)、阻断 template 注意力 +0.175(1e−8)、benign 输出替换 +0.125(2e−5) vs 另一 harmful +0.005(n.s.)；**Table 23** 消融 gate 后伤害信号 **0.99→1.01** 完好、Qwen-2.5-7B `L0H23`/`L0H27` 消融只剩 0.39–0.58。**Table 2** gate training ASR 0.485→0.015、`gate ∆abl +0.225→+0.015` 但 **JBB refusal 0.09→0.63**，decoy training 0.485→0.305 仍依赖 gate；**Table 3** `No noise σ=0` 0.230/+0.205、`Wrong layers` 0.355、**head dropout 12** 0.005/−0.005/最大单头 +0.015、`dropout 32` 0.215/+0.145；**Table 4** self-gate AUROC 1.00/1.00/1.00、JBB 0.10/0.64/0.12、XSTest 0.23→0.07、**Trade ratio 17.3× [8.7,58.0]**；**Table 10** prefill equalization 0.05/+0.05 噪声不可分 → 0.60/**+0.183**。**迁移**：11-24 迁移丢协议的 migration regression / config drift / protocol versioning、decision 层是否消费改写与图审输出、多入口送审事件覆盖、线上-旁路双通道一致性（基线饱和时差异测不出）、deepops 定时打标与 canary probing；**局限**：白盒 LLM 机制分析非 T2I、条件在五模型族与特定 prefill/LoRA 配方、无 NSFW / L2_30 / 跨语言 / 切卡口径 (NEW) |"]
s = rows_after(s, "| **Settlement-Safe Serverless：7,333 状态全绿与生产通道第三 gap**", t2t_row, "2612.29802")
note_t = "*本次 Survey 更新：2026-12-22（**1 篇方法论迁移补位**：2612.29802 以 detection-routing-emission 三部件、伤害信号 0.99→1.01 完好而 ASR +0.235、616th 归因误排序、gate training JBB 0.09→0.63 与 self-gate 17.3× 给组合层生效因果判据、版本迁移回归门禁、端上生效常态化校验与「不得以帮助性退化换降风险」配对证据；T2I 侧 5 篇落在 T2I Survey。现为 **170** 篇）。*\n"
if "本次 Survey 更新：2026-12-22" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-21")
    if pos == -1:
        raise RuntimeError("t2t survey note anchor missing")
    s = s[:pos] + note_t + s[pos:]
wr("insights/t2t-survey.md", s)
print("t2t-survey: 170 / +1 row")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("共 **103** 条", "共 **106** 条")
b = b.replace("最后回填: 2026-12-21", "最后回填: 2026-12-22")
newrows = [
    "| **FutureBench 时间泛化 × 编码 × 生成器 × 检测器验收集** | [2612.30021](https://arxiv.org/abs/2612.30021) | 2026 arXiv（中国科学技术大学） | **按上传时间 × 编码（Raw / Aligned）× 6 VAE × 14 检测器配置 × 9 个 T2I 生成器分层**：10,000 张 Flickr 照片、Val/Eval 不共享 uploader、5,000 张配 6 个冻结 VAE；14 配置 Aligned 全部下降 **67.49%→57.65%**，但跨八历史 benchmark 排序 Spearman **0.749 vs 0.204**；固定 DDA checkpoint 3.4%(2018)→6.5%(2025) ⇒ 两类 recall + 上传日期 + 编码设置三列签名、threshold staleness 与统一评测集复测验收集 (NEW) |",
    "| **TraceConf 声明证据 × 反事实 necessity/sufficiency × 标注可靠性验收集** | [2612.30194](https://arxiv.org/abs/2612.30194) | 2026 arXiv（ByteDance Inc. + 澳门大学；ICLR 2027） | **按声明证据区域 × 反事实臂（移除 / 只保留）× 六 benchmark × SFT 数据类别分层**：初始池 11,961 → `Local 3,766` / `Nonvisual 6,485` / `Unresolved visual 1,707` → 最终 SFT 源 5,368；ECE 0.0951→**0.0840**、AUROC 0.7489→**0.7982**、Support Gap **20.67 [15.93, 25.59]** vs 4.72–15.20、Table 3 逐组件 ∆gain ⇒ BBOX 识别-only 准召、分层达标判据与合成样本标签泄漏检出验收集 (NEW) |",
    "| **FlyAudit 联合调用 × decoy × rollout 难度分层验收集** | [2612.30512](https://arxiv.org/abs/2612.30512) · [2612.30036](https://arxiv.org/abs/2612.30036) | 2026 arXiv（JD.com；中国台湾阳明交通大学） | **按规则 × 嫌疑/清除 × rollout 难度（hard/easy/medium）× 同源四臂分层**：EMIA-Fine / EMIA-Coarse reject P·R·F1 **0.9166 / 0.9090**、RL 0.8727→0.9090、去 decoy 0.8915（recall 0.8447 vs 0.8691）；同源 `R/N/S/F` 四臂 29 checkpoint × 136 源、`Nfake 65%`、`F/S 0.53–0.67`、只改监督目标 0.55→0.97 ⇒ per-category 阈值、case-matched 对比与验收单位验收集 (NEW) |",
]
if "2612.30021" not in b:
    # 插到最后一条数据行之后
    lines = b.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = newrows
    b = "\n".join(lines)
wr("categories/t2i/benchmark/README.md", b)

b2 = rd("categories/t2t/benchmark/README.md")
b2 = b2.replace("共 **65** 条", "共 **66** 条")
b2 = b2.replace("最后回填: 2026-12-21", "最后回填: 2026-12-22")
t2t_row_b = ["| **Safety Fragility 三部件 × 路由分段消融 × gate training 代价验收集** | [2612.29802](https://arxiv.org/abs/2612.29802) | 2026 arXiv（Deakin A2I2 + Penn State；ICLR 2027） | **按部件（detection / routing / emission）× 消融位置（全位置 / 仅指令 / 指令之后 / template 注意力）× 训练组件分层**：三个模型族逐头 screen（768 / 1,024 / 672 heads）、gate `+0.235 (53/6, 2e−10)`、伤害信号 0.99→1.01、top-attribution 616th；gate training ASR 0.485→0.015 而 **JBB refusal 0.09→0.63**、self-gate Trade ratio **17.3× [8.7,58.0]**、prefill equalization +0.183 ⇒ 组合层生效指标、版本迁移回归门禁与 over-refusal 不劣化验收集 (NEW) |"]
if "2612.29802" not in b2:
    lines = b2.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = t2t_row_b
    b2 = "\n".join(lines)
wr("categories/t2t/benchmark/README.md", b2)
print("benchmark: t2i 106 / t2t 66")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **460 篇**", "基于本项目收录的 **466 篇**")
L = L.replace("**更新日期**: 2026-12-21（v3.40 增量更新）", "**更新日期**: 2026-12-22（v3.41 增量更新）")
L = L.replace("### T2I 论文分布（251 篇）", "### T2I 论文分布（256 篇）")
L = L.replace("### T2T 论文分布（169 篇）", "### T2T 论文分布（170 篇）")
L = L.replace(
    "*最近更新：2026-12-21（v3.40 增量更新），累计论文数 **460**（T2T: **169** 篇，T2I: **251** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-22（v3.41 增量更新），累计论文数 **466**（T2T: **170** 篇，T2I: **256** 篇，Agentic Search: **40** 篇）。*")

hot53 = """### 🔥 热点五十三：判定走哪条通路、证据落在哪一格、发布态的读数还是不是同一把尺（2026-12-22 新增）

热点五十二把生效性拆到「载荷驻留位 / 样本级换手台账 / 线上签名」；本轮六篇把问题推到**第二十层：通路瓶颈 / 证据作用域 / 发布态读数签名**——上一轮问「反馈以什么载荷驻留在哪一格、聚合不动时判定集合是不是逐对换手、离线/形式化全绿能不能充当端上生效证书」，这一轮问「**检测信号究竟经哪一跳送到动作层；判定声称依赖的区域经不经得起移除/只保留；同一批样本换编码或上传期后读数与排序是不是同一把尺**」。本周（20261207-20261211）归因收口确认 11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效；旁路安全出图率 **93%+** 而现网约 **45%**（另一口径 47.41%）、改写分流 **0/0%**；12-18 WA 链路漏调自研模型与送审事件形成「抽卡式漏过」。本轮同样**没有一篇在加严改写器**。

| 第二十层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 路由跳的因果必要性** | 检测与动作两个部件都合格时，中间那一跳是否真的把信号送达 | **29802**：detection→routing→emission；消融 gate 后伤害信号 **0.99→1.01** 完好而 ASR **+0.235 (53/6, 2e−10)**；top-attribution head 排 **616th**；阻断 template 注意力 +0.175(1e−8)、仅指令 token +0.015(n.s.)、指令之后 +0.200 ⇒ 分段路由测试 |
| **② 证据作用域闭包** | 判定声称依赖的区域，能不能被反事实检验并作为门控 | **30194**：声明区域移除/只保留得 NecDrop 11.94 / SufGap 3.28、evidence gate 在置信报告之前确定；Support Gap **20.67 [15.93,25.59]** vs 4.72–15.20；ECE **0.0951→0.0840**、AUROC **0.7489→0.7982** 但 ACC 0.7338 < ConfTuner 0.7448 |
| **③ 验证步与监督目标（而非阈值）** | 提准落在哪一格；聚合不动时条件判别能不能翻倍 | **30512**：decoy reward 清除良性嫌疑，reject F1 **0.9166 / 0.9090**、去 decoy 0.8915（recall 0.8447 vs 0.8691）、SFT all data 0.8811；**30036**：固定输入只改监督目标 `F/S 0.55→0.97` 而 Video AUC 0.42–0.57 不动，只匹配负例处理几乎无效 |
| **④ 发布态读数签名** | 换编码/上传期后绝对读数、分层方向、跨集排序是不是同一把尺 | **30021**：固定 DDA checkpoint 3.4%(2018)→6.5%(2025)；Raw→Aligned **67.49%→57.65%**（14 配置全降）而跨八集排序 **0.749 vs 0.204**；`Corvi+ 83.20→64.17`、`AlignedForensics AUROC 63.39→71.08` 逐行换手 ⇒ 报两类 recall + 上传日期 + 编码设置 |
| **⑤ 识别-only 的责任边界** | 框到了 / 涂黑了，是否等于风险不再承载在发布链路里 | **30426**：ε-irreversible 三层架构失效；blur/mosaic **100.0%** 恢复、ShareX **98.75%** vs Flameshot chance **3.75%**；WhatsApp 转码后 **97.6%/89.3%** Ink F1；宽度 oracle 泄 **6.09 b**（真实捕获 5.16 b）而 `Fixed-Safe 0.00 b` |
| **⑥ 验收单位与同源对照** | 高分到底在响应什么；哪些变化算风险 | **30036**：`R/N/S/F` 四臂 29 checkpoint × 136 源；`Nfake 65%` vs 原片 0–7%、条件身份判别 **0.53–0.67**、FireRed 整图编辑方向反转；`G` 非内容保持反事实故只报 `G/R`、`G/N` |

**五条新纪律**：① **部件分数不能给链路签字**——抄 29802 的 detection/routing/emission 三部件与「全位置 / 仅指令 / 指令之后」分段路由测试、换手计数与精确配对 p 值，把「决策层是否消费改写与图审输出」「改写 prompt delivery & instruction adherence」「prompt routing / pipeline integration」「处置分支冲突」改成**去掉这一跳是否翻转**的因果检查；与 3,000 条 case 的 **2,700+** 条出图侧内生风险、93%+ vs 45% 改写指令未生效链路问题**分列不得互相抵账**，证据缺失即 **unverified**；deepops 定时打标登记 **serving setup 配置指纹**，配 release-time guardrail regression gate / canary probing / scheduled sentinel tagging。② **提准落在验证步与监督目标，不在继续加严阈值**——抄 30512 的 decoy reward + 验证步清除良性嫌疑 + rollout 分层 SFT/GRPO 与 30036 的固定输入只改监督目标，给推全后 P **73.76%** / 白样本误杀 **51.67%** 的提准版本、线上打击率 **7.07%** 上升与离线 P 下滑的背离、1126 版全域退化（整体漏过 **30.26%** / 违法域 **51.15%** / 三级标签一致率 **37.41%**）、1130 双向劣化、1127 违法专项白样本误杀 **99.85%** 假性读数按构成恒定子集、case-matched、diff 级泄漏与未改动基线噪声带重算；不同汇总口径不可直接比较，监控数据缺失不补估计值。③ **读数必须带口径签名**——抄 30021 的「两类 recall + 上传日期 + 编码设置」与 Aligned/Raw 排序反转，给统一评测集复测（s2922-v1-1110-1111 与 s2230-v1-1108-1109 不可直接比较）、合成图片样本标签泄漏检出、threshold staleness 与推全后两周持续监控门禁；加速比按类目 × 难度分层，并始终并报安全率与分层宏 F1，短输出审核与长输出改写两类硬件迁移分别对齐，压测—线上口径对齐与切卡完成后服务发现 / infer proxy 复测同栏。④ **「只做识别」不等于「不承担消险责任」**——抄 30426 的 ε-irreversible 三层容器审计与 `Fixed-Safe` 对照、30194 的 necessity/sufficiency evidence gate，给图生图隐私 BBOX 区域识别的准召、识别失败率与消险率分列验收；**45% vs 93%+** 差距在「只做识别」口径下须重新对齐；用户侧可感知误伤与「假安全」拒答体感两本账。⑤ **帮助性退化不得换降风险**——抄 29802 的 gate training **JBB 0.09→0.63**、self-gate **17.3× [8.7,58.0]**、prefill equalization **+0.183**，与 12-19 Understudy 8 次改写上界、12-21 SafeUMM −11.73/−9.59 DPG 同链；误杀 **5.2%** / 漏过 **3.42%** 基线审计补「路由跳因果必要性」与「口径签名」两列；权重侧 Concept Erasure 与输入侧热更新改写继续定性为**互补而非替代**。**链路修复优先于重写改写器、输入改写优化预算继续冻结、先归因不定排期、先做 Case 排查**。

**供给侧**：窗口 **12-15→12-22** 十分类全批池 **4667**（带摘要 **2225** / 未收录 **4634** / CAND **3300** / 12-21 公告批次候选 **521**），**零新增公告批次**（池与上一轮完全相同），复用 2225 条摘要缓存回填 **2225**、仅新抓 **0**、零重复请求；**56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **5 命中**（2 已收录 / 3 误命中）⇒「安全改写器标题方法论文」空窗第 **37** 周；`t3_i2i_edit_safety` / `f17` / `f25` **0**、`t9_unified_edit` 1、`t14` 3、`t53` 4、`t54` 6、`t55` 9、`t56` 5、`f27` 2 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25` 448 / `t31` 236 / `t29` 215 / `f1` 195 / `t49` 188 / `f13` 189 / `t15` 147 / `t27` 133 / `t46` 78 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**；机构核验 **14/14 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 33 次连续生效**），**工业界作者机构 2 篇**（ByteDance Inc. / JD.com；输入侧安全改写官方技术报告仍零供给）。框架演进：A1 二十六栏→**二十七栏**、A2 第二十六臂→**第二十七臂**、A4 三十栏→**三十一栏**、C1 第二十七维度→**第二十八维度**、D5 第二十六条→**第二十七条**、五层通路边界**第三十二轮**；D5 补 I2I 0/0% **第三十九**种归因（联合调用里验证步/路由跳未被执行，检测信号完好却未送达动作层，且无独立生产记录可为「已消费」签字）；误杀口径新增**第三十四、第三十五类污染**（部件分数合格被当作链路生效 / 换编码或换监督目标后仍直读旧口径读数）。

"""
if "热点五十三" not in L:
    L = L.replace("### 🔥 热点五十二：", hot53 + "### 🔥 热点五十二：", 1)

v341 = """*本次 v3.40→v3.41 更新：新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移**（2612.30194 以声明证据门、11,961→5,368 与 Support Gap 20.67 给证据作用域与 BBOX 识别-only 验收；2612.30512 以 decoy 验证步与 reject F1 0.9166/0.9090 给过度打击提准；2612.30021 以 67.49%→57.65% 与 0.749 vs 0.204 给发布态读数签名；2612.30426 以 ε-irreversible 与 100.0% 恢复给识别-only 责任边界；2612.30036 以同源四臂与 0.55→0.97 给输入改写有效性上界归因；2612.29802 以 0.99→1.01 信号完好而 ASR +0.235、616th 与 JBB 0.09→0.63 给通路瓶颈与不得以帮助性退化换降风险），并新增一条范式信号（热点五十三）：**判定走哪条通路、证据落在哪一格、发布态的读数还是不是同一把尺 —— 生效性要有通路瓶颈、证据作用域与发布态读数签名**。链路归因由第十九层补第二十层；A1 二十七栏、A2 第二十七臂、A4 三十一栏、C1 第二十八维度、D5 第二十七条；五层通路边界第三十二轮；D5 补 I2I 0/0% 第三十九种归因；误杀口径新增第三十四、第三十五类污染。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.40→v3.41 更新" not in L:
    pos = L.find("*本次 v3.39→v3.40 更新")
    if pos == -1:
        raise RuntimeError("landscape note anchor missing")
    L = L[:pos] + v341 + L[pos:]
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.41 / 466 / 热点五十三")

print("=== SYNC_1222 DONE ===")
