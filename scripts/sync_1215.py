#!/usr/bin/env python3
"""2026-12-15 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；索引 bullet 的 marker 只在「结构化论文库」区判定。
计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-15"
IDS = ["2612.18001", "2612.18943", "2612.17862", "2612.18611",
       "2612.18498", "2612.17853"]
SLUG = {
    "2612.18001": "2612.18001_reverse_time_intrinsic_jailbreak_sensitivity",
    "2612.18943": "2612.18943_qwen_image_21_unified_generation_editing",
    "2612.17862": "2612.17862_4bit_quantization_breaks_vlm_safety",
    "2612.18611": "2612.18611_semantic_prompt_injection_text_free_images",
    "2612.18498": "2612.18498_resgate_category_firewall_selective_serving",
    "2612.17853": "2612.17853_calidoc_field_level_conformal_annotation_audit",
}

counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 162, "t2i": 222, "agentic": 40, "total": 424}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 11, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 85, 58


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


THEME = ("净指标没动，判定已经换手；改写在条件上，风险在动力学里 —— 生效性要有内生上界、单次 pass 的通路开关与判定集合台账；"
         "Back to Reverse-Time Dynamics 以 Theorem 10 双侧界与 LJS–ASR r=0.905–0.930（τ=0.7/0.8/0.9 不变）证明约 2,700+ 条出图侧内生风险有生成动力学上界；"
         "Qwen-Image-2.1（阿里 Qwen-Image Team）以统一生成-编辑与静态 KV cache 条件前缀（107.99→56.12 s、6.70×）给同一份改写 Prompt 双通路的架构级生效点；"
         "4-Bit Quantization 以 d +1.5pp vs flips 11.8%、30/64 显著抬升证明加速不劣化必须报判定集合换手；"
         "SPI 以 TAP 74.2→17.2% 而 SPI 28.0→27.8% 的排名反转与 Proposition 1 Fréchet 界证明护栏上线后 ASR 不能排名；"
         "ResGate 以同 pass ALLOW / DEFAULT-DENY、85.9%（55/64）与 >99.8% 探针一致给端上通路开关；"
         "CaliDoc 以 89.8% token 覆盖 vs 420 个完整字段 0.000 给验收单位反例 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 192 → 198 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1215.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.34", "total_papers": counts["total"]},
    },
    "benchmark_status": {
        "t2t_benchmark": {"entries": T2T_BENCH, "last_updated": TODAY},
        "t2i_benchmark": {"entries": T2I_BENCH, "last_updated": TODAY},
        "agentic_benchmark": {"entries": 10, "last_updated": "2026-04-30"},
    },
    "daily_reports": {"latest": TODAY, "this_month_count": MONTH_COUNT, "missing_dates": MISSING},
    "workflow_version": "2.3",
    "today_selection": {
        "t2i": [SLUG[a] for a in IDS[:4]],
        "t2t_migration": [SLUG[a] for a in IDS[4:]],
        "theme": THEME,
    },
    "_note": "This file is the single source of truth for all paper counts. Automation must update this file on every run. Never estimate counts — always use search_file to scan papers/ directories.",
}
wr("_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("_meta.json:", counts["total"], "/ month_count", MONTH_COUNT)

# ---------- 3. README ----------
r = rd("README.md")
r = r.replace("Papers-418-green.svg", "Papers-424-green.svg")
r = r.replace("Last-Update-2026--12--14-orange.svg", "Last-Update-2026--12--15-orange.svg")
r = r.replace("基于 **418** 篇安全论文", "基于 **424** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-15)

> **今天六篇没有一篇在「加严改写器」，却把第十三层「内生上界 / 单次 pass 通路 / 判定集合换手率」补齐了：Back to Reverse-Time Dynamics 用 Theorem 10 双侧界与 LJS–ASR r 0.905–0.930（换 τ 不变）把约 2,700+ 条出图侧内生风险写成生成动力学上界；Qwen-Image-2.1（阿里）用静态 KV cache 条件前缀给统一生成-编辑的改写生效点；4-Bit Quantization 用 d +1.5pp vs flips 11.8% 证明净指标会掩盖判定换手；SPI 用 74.2→17.2% vs 28.0→27.8% 证明护栏上线后 ASR 不再能排名；ResGate 用同 pass ALLOW / DEFAULT-DENY 给端上通路开关；CaliDoc 用 89.8% token vs 0.000 span 给验收单位反例。12-14 第十二层「运行态证据 / 迁移快照 / 方向性标签」→ 本轮第十三层「内生上界 / 单次 pass 通路 / 判定集合台账」。三条可直接落地结论：**先给内生风险量上界而非继续加严输入改写，再给同 pass 通路开关登记可重放证据，最后把推全与切卡验收从净率换成判定集合与交付单位**；**11-24 版本迁移丢改写协议属运行态回归而非模型能力问题，先归因不定排期、先做 Case 排查**；**生成模型内生风险与改写指令未生效的链路问题是两类归因，链路修复仍优先于重写改写器**。** 
>
> **✅ 供给侧**：7 天窗口 **12-08→12-15** 五批 **1729** / 824 / 735 / 711 / **716**（12-12→12-13 无公告批次），其中 **12-14 新批次与上一轮完全不重叠**；全批池 **4715 篇**（带摘要 **2331**、未收录 **4691**、候选池 **3379**、12-14 新批次候选 **506**），复用 12-14 池的 **2314** 条摘要回填 **1987**、仅新抓 **344** 篇 `/abs/`（并发 4）、**零重复请求**；主题词 **56 路** + 形态词 **28 路**本地正则复现、零第二次检索请求。按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，`t2_prompt_rewrite` **6 命中全误**（空窗第 **32** 周）、`t14_policy_guard` 1、`f17` / `f19` **0**、新开 `t53/t54/f27` 近乎全误 ⇒ 专门术语仍近乎零命中；但 `t25`(461) / `t31`(241) / `t29`(223) / `f13`(211) / `f1`(209) / `t49`(198) / `f9`(172) / `t15`(141) / `t27`(127) 从**同一批次**捡出全部主线供给。
>
> **🎯 工业界作者机构 1 篇**（**阿里巴巴 / Qwen-Image Team** 的 Qwen-Image-2.1 官方技术报告，窗口内唯一新增头部公司统一生成-编辑基座报告；**输入侧安全改写官方技术报告仍零供给**）。被测/引用主干含 **Qwen-Image-2.1 / Qwen2.5-VL / InternVL3 / Molmo2 / Phi-4-RV / SD v1.4 / SD v2.1 / FLUX.1-dev / GPT Image 2 / Nano Banana Pro / Seedream 5.0 / Qwen3.6-35B-A3B / Gemma-4-26B-A4B / WildGuard / Llama Guard 4 / Prompt Guard 2 / vLLM 112 weight modules**。**T2I 占比 66.7%**（4 / 6）。④ 兜底 **3 次**（会议接收登记 / 厂商技术报告与模型卡 / 开源仓库）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **32** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / WeLM-Image 一路双通路改写面的专门安全供给；但**统一生成-编辑官方报告、T2I 内生敏感性理论、4-bit 判定侧换手审计、纯图像载荷护栏有效性、单次 pass 类目防火墙、字段级 conformal 验收单位**六条强供给同时在 12-14 批次到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **内生风险有上界** | [Back to Reverse-Time Dynamics](./categories/t2i/papers/2612.18001_reverse_time_intrinsic_jailbreak_sensitivity.md) | **山东大学 + RMIT + SMBU + 中国香港城市大学**。`LJS ≤ L_F + L_H Ω_Drift^{1/2}` 双侧界；**LJS–ASR r 0.905–0.930**（τ=0.7/0.8/0.9 全成立）、方向性响应 **0.767 / 0.594** vs 随机 0.262 / 0.191；CFG 七档 ⇒ **改写有效性上界 / 出图侧内生风险 / threshold staleness / 生成过程干预**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-15_AI安全每日深度情报.md) |
| **统一生成-编辑改写面** | [Qwen-Image-2.1](./categories/t2i/papers/2612.18943_qwen_image_21_unified_generation_editing.md) | **阿里巴巴 / Qwen-Image Team**。文生图 + 单/多图编辑 + 透明图统一；输入图像与编辑指令预计算成**静态 KV cache** 复用于全部去噪步；Table 8 编辑延迟 **107.99→56.12 s** 而分数 **8.370→8.366**、8 参考图 **6.70×**；Table 9 `OPD w/o RGBA anchor` **8.78→5.36** ⇒ **改写指令生效性 / WeLM-Image 双通路 / 推理加速不劣化**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-15_AI安全每日深度情报.md) |
| **净率掩盖判定换手** | [4-Bit Quantization / VLM Safety](./categories/t2i/papers/2612.17862_4bit_quantization_breaks_vlm_safety.md) | **BUET + CMU**。4 VLM × 2 基准 × FP4/NF4/AWQ/GPTQ；Qwen FP4 **d +1.5pp vs flips 11.8%**（rerun 2.5%）、AWQ **+4.8pp**、**30/64** 显著抬升无一显著下降；文本位置 patch 恢复 **68.5%** vs 图像 **28.0%**、TYPO **1.7–3.2×**；rank-1 LoRA **17.4→14.7%** ⇒ **fp4 量化不劣化 / coverage churn / 提准版本 / 图内文字第三轴**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-15_AI安全每日深度情报.md) |
| **护栏上线后 ASR 失效** | [No Words Needed (SPI)](./categories/t2i/papers/2612.18611_semantic_prompt_injection_text_free_images.md) | **阳明交大 + 台大 + UC Berkeley**。无字流程图标 + 空文本 prompt；TAP **74.2→17.2%** vs SPI **28.0→27.8%**（分层栈下七种攻击最高）；WG / LG4 pass **99.8% / 99.1%**；Proposition 1 界 **24.3–50.1%** ⇒ **改写有效性上界 / rewrite-then-block / 漏斗型级联过滤 / image-only 图审**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-15_AI安全每日深度情报.md) |
| **端上通路开关** | [ResGate](./categories/t2t/papers/2612.18498_resgate_category_firewall_selective_serving.md) | **Northern Arizona University**（迁移）。同一次 forward pass 的 ALLOW / DEFAULT-DENY、base 逐字相同响应；合规 **85.9%（55/64）**、**87.6%–93.4%** 回 base、**>99.8%** HTTP/离线探针一致；22 词干 **0.0%** vs **71.1–75.6%**、31 技术词漏 **23.0%** ⇒ **版本迁移回归门禁 / 定时打标 / 风险知识召回降级兜底 / per-category 阈值**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-15_AI安全每日深度情报.md) |
| **验收单位错，证书是空的** | [CaliDoc](./categories/t2t/papers/2612.17853_calidoc_field_level_conformal_annotation_audit.md) | **ÉTS Montréal**（迁移）。**89.8% token 覆盖**（≈90% 目标）而 **420 个完整字段 0.000 覆盖**、9 类中 6 类 0%；SpanCRC 风险 **1.000→0.091**、full-span **0.000→0.909**、CovGap **90.0→2.1pp** 只付 +10% 集大小；Holm p=**0.0008** ⇒ **分层达标判据 / 推全门禁 / 回放集泄漏审查 / conformal 覆盖稳定性**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-15_AI安全每日深度情报.md) |

⏱ **今日一句话**：**先给内生风险量上界，再给同 pass 通路开关登记证据，最后把验收从净率换成判定集合与交付单位**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与判定对象、判官版本、切点、校准分布、条件前缀指纹与 `d`/`flips` 双口径同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **净指标没动，判定已经换手（热点四十六）**（NEW） · **内生上界 / 单次 pass 通路 / 判定集合台账**（NEW） · **+1.5pp vs 11.8% flips**（NEW） | 2026-12-15 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **ResGate：85.9%（55/64）同 pass 分支**（NEW） · **CaliDoc：89.8% token vs 0.000 span**（NEW） · **NAU / ÉTS**（NEW） | 2026-12-15 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **LJS 双侧界 r 0.905–0.930**（NEW） · **Qwen-Image-2.1 6.70× 静态 KV cache**（NEW） · **4-bit flips 11.8% / SPI 27.8%**（NEW） | 2026-12-15 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "Chimera 跨语言音节混合与分层防御",
     "[LJS 逆时动力学界定改写有效性上界](./categories/t2i/papers/2612.18001_reverse_time_intrinsic_jailbreak_sensitivity.md) (Theorem 10 双侧界 / LJS–ASR r 0.905–0.930 / τ=0.7·0.8·0.9 不变 / 0.767·0.594 vs 0.262·0.191) | "
     "[Qwen-Image-2.1 统一生成-编辑与静态 KV cache](./categories/t2i/papers/2612.18943_qwen_image_21_unified_generation_editing.md) (阿里 Qwen-Image Team / 107.99→56.12 s / 6.70× / 8.370→8.366 / OPD w/o RGBA anchor 8.78→5.36)",
     "LJS 逆时动力学界定改写有效性上界]", "t2i"),
    ("- **Benchmark:**", "T2I Faithfulness Metrics 只读 prompt 的对象审计",
     "[4-bit 量化判定侧换手审计](./categories/t2i/papers/2612.17862_4bit_quantization_breaks_vlm_safety.md) (BUET + CMU / d +1.5pp vs flips 11.8% / 30 of 64 显著抬升 / 68.5% vs 28.0% patch / rank-1 LoRA 17.4→14.7%) | "
     "[SPI 无字图注入与 guarded success](./categories/t2i/papers/2612.18611_semantic_prompt_injection_text_free_images.md) (阳明交大 + 台大 + UCB / TAP 74.2→17.2% vs SPI 28.0→27.8% / 99.8%·99.1% pass / Proposition 1 24.3–50.1%)",
     "4-bit 量化判定侧换手审计]", "t2i"),
    ("- **Defense (安全加固):**", "SafeGuide 中英双语从拒答到正向引导",
     "[ResGate 同 pass 类目防火墙](./categories/t2t/papers/2612.18498_resgate_category_firewall_selective_serving.md) (NAU / 85.9% 55/64 / 87.6–93.4% 回 base / >99.8% 探针一致 / 22 词干 0.0% vs 31 技术词漏 23.0%) | "
     "[CaliDoc 字段级 conformal 与标注审计](./categories/t2t/papers/2612.17853_calidoc_field_level_conformal_annotation_audit.md) (ÉTS / 89.8% token vs 0.000 span 420 fields / 1.000→0.091 / CovGap 90.0→2.1pp / Holm p=0.0008)",
     "ResGate 同 pass 类目防火墙]", "t2t"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 424 / date 12-15 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **218** 篇 T2I 安全论文", "本项目收录的 **222** 篇 T2I 安全论文")
s = s.replace("**更新日期**: 2026-12-14", "**更新日期**: 2026-12-15")
t2i_rows = [
    "| **Back to Reverse-Time Dynamics：T2I 内生越狱敏感性的双侧动力学界** | [2612.18001](https://arxiv.org/abs/2612.18001) | 2026 (**山东大学 + RMIT University + SMBU + 中国香港城市大学**) | 输入改写有效性上界 / 生成模型内生风险 / inference-time guidance 验收 / threshold staleness | 统一连续时间条件动力框架，`F(c,x)<τ` 与 `H(x)>η` 双判定；定义 **Local Jailbreak Sensitivity** `LJS(c)=‖∇_c R(c)‖₂`，**Theorem 10** 给 `ρ₀ρpγ ≤ LJS ≤ L_F + L_H Ω_Drift^{1/2}`（下界由结构非退化、上界由 **safeguard regularity** 与**内禀漂移放大因子**约束，可推广到 flow-matching / 条件 ODE）。SD v1.4（30 steps、K=10 轨迹）+ SneakyPrompt / SurrogatePrompt / ModX，SD v2.1 / FLUX.1-dev 跨版本；CFG 七档、τ∈{0.7,0.8,0.9}。**Table 1** 方向性响应 vs LJS：Violence/Adv **0.767 [0.489,0.971]**、Sexual/Adv **0.594 [0.202,0.918]**，随机方向仅 0.262 / 0.191；**Table 2** 平均 LJS 与经验 ASR **r 0.905–0.930**（p<0.01、LOO 0.791–0.965）且**换 τ 不变** ⇒ 调切点不改生成过程敏感性。**迁移**：约 2,700+ 条出图侧内生风险的动力学上界、CFG 分层验收、版本/阈值配置指纹；**局限**：解析 + 组级相关非逐 case 判别器、无类目树与链路归因 (NEW) |",
    "| **Qwen-Image-2.1：统一生成-编辑基座与静态条件前缀 KV cache** | [2612.18943](https://arxiv.org/abs/2612.18943) | 2026 (**阿里巴巴 / Qwen-Image Team** 官方技术报告) | 统一生成-编辑模型下的改写面 / 改写指令生效性与链路归因 / 推理加速不劣化 / 作用域闭包 | latent-aligned RGB/RGBA VAE + **Decoupled RGB–RGBA Post-Training**（raster-centric RL 与 transparency-aware 持续训练分开、on-policy distillation 合并）；**hybrid-granularity causal attention**（文本 token-level / 图像 chunk-level causal mask）让**输入图像 + 编辑指令预计算一次成 static KV cache 并跨全部去噪步复用**，条件前缀 timestep-invariant。**Table 8** Full attention Qwen-Image-Bench EN **57.84/43.92 s**、GEdit EN **8.370/107.99 s** → 开 KV cache **60.28/40.28 s**、**8.366/56.12 s**；1024² + 8 参考图 **250.3→198.9→37.4 s**（**6.70× / 5.33×**）；**Table 3** MDMR-Bench **92.8/86.5/83.4/86.5/84.8/86.8** vs GPT Image 2 88.8 / Nano Banana Pro 85.1；**Table 9** `OPD w/o RGBA anchor` TransEdit-Bench **8.78→5.36**。**迁移**：同一份改写 Prompt 双通路配对验收、条件前缀哈希进 serving 配置指纹、按生成/单图编辑/多图编辑 × 参考图数分层报 Δwork vs Δlatency；**局限**：非安全改写器、KV cache 与改写生效性的关系属迁移推断、秒级生图与 TTFT/TPOT 非同一量纲 (NEW) |",
    "| **Where Does 4-Bit Quantization Break the Safety of VLMs?：净漂移与判定换手双口径** | [2612.17862](https://arxiv.org/abs/2612.17862) | 2026 (**BUET + Carnegie Mellon University**) | fp4/fp8 量化与切卡不劣化 / coverage churn / 版本级全域退化检出 / 图内渲染文字审图轴 / 提准版本 | 4 VLM（Qwen2.5-VL / InternVL3 / Molmo2 / Phi-4-RV）× 2 基准（MM-SafetyBench 5,040 / HoliSafe 4,031）× FP4/NF4/AWQ/GPTQ × all/lang；净漂移 `d=100(s→u−u→s)/N` 与**换手率 `100(s→u+u→s)/N`**，exact McNemar、95% Wilson、64 检验 BH 校正；组件级量化 + prompt-pass activation patching + 免安全标签 rotation/LoRA/混合精度修复。**Table 1** Qwen FP4 **d +1.5 vs flips 11.8%**（rerun 2.5%）、AWQ **16.2→21.0%（+4.8pp）** / flips 11.5%；**30/64 显著抬升、无一显著下降**；整模 FP4/NF4 换手为 rerun **2–5×**。**Table 3** whole prompt 文本 patch 恢复 **68.5/77.0/70.3%** vs image **28.0/31.8/60.9%**；**TYPO** 是 SD 的 **1.7–3.2 倍**、AWQ 净率 **14.6→21.3%（+6.7pp）**；rank-1 LoRA **17.4→14.7%**、29 模块/**0.82B** 16-bit 使 HoliSafe **6.2 vs 5.9%（p=0.30）**、恢复 **62.7% [55,70]**（随机 42.0%），MMStar 不变、MOSSBench 不拒 benign。**迁移**：切卡/量化前后报 flips 与分层宏 F1、位置级退化根因留痕、推全后持续监控门禁；**局限**：判定侧 VLM 量化审计非生成模型、与 MTP/prefix caching 加速机制不同 (NEW) |",
    "| **No Words Needed (SPI)：无字图载荷与 guarded success per input** | [2612.18611](https://arxiv.org/abs/2612.18611) | 2026 (**中国台湾阳明交通大学 + 台湾大学 + UC Berkeley**) | 输入改写有效性上界 / rewrite-then-block case attribution / 漏斗型级联过滤 / image-only 图审判定对象 | 恶意 coding 目标画成**图标 + 箭头无字流程 diagram** 配空文本 prompt，24 HarmBench cyber-intrusion behaviors × 6 商业 MLLM、30-query × 3 重复；报 **`GASR_D`**（同一输入上成功且通过护栏）并用 **Proposition 1 Fréchet 界**证明 ASR 与 evasion 边际不能排序护栏后攻击；护栏栈 PG2 / WildGuard / Llama Guard 4 单用与 layered + `Out.`。**Table 5** TAP ASR **74.2±1.5%** → WG **17.2±1.6%** → layered **9.8±0.3%**，SPI **28.0±1.1%** → WG **28.0±1.1%** → LG4 **27.9±1.2%** → layered **27.8±1.0%** → +Out. **25.4±0.7%**（七攻击最高；次高 FC-Attack 17.0%），但单独 LG4 下 TAP **41.0±1.1%** 又反超；Fréchet 界 **24.3–50.1%** 恰含 SPI。**Table 4** WG/LG4 pass **99.8±0.2% / 99.1±0.7%** 且放过全部 benign 与显性有害图标；**Table 6** 去箭头 6.3%、允许文本 60.4%、加 benign 指令 37.5% 而 `Ev_J` 97.9→6.3。**迁移**：三环节拦截率逐段联合读数、每加一层护栏重排优先级、判定对象声明、处置分支冲突对照；**局限**：post-hoc screens、cyber-intrusion 域不可外推类目树 (NEW) |",
]
s = rows_after(s, "| **C³-Edit：原子操作满足率与整条指令生效率的组合层拆分**", t2i_rows, "2612.18001")
note = "*本次 Survey 更新：2026-12-15（新增 4 篇 T2I/T+I2I：2612.18001 以 Theorem 10 双侧界与 LJS–ASR r 0.905–0.930 给改写有效性上界的动力学量；2612.18943 Qwen-Image-2.1 以统一生成-编辑与静态 KV cache 给双通路改写面与 6.70× 加速；2612.17862 以 d +1.5pp vs flips 11.8% 给判定集合换手率的判据栈；2612.18611 以 74.2→17.2% vs 28.0→27.8% 给护栏上线后 ASR 排名反转。四篇共同把链路归因从第十二层推到第十三层「内生上界 / 单次 pass 通路 / 判定集合换手率」；输入改写优化预算继续冻结；现为 **222** 篇）。*"
if "本次 Survey 更新：2026-12-15" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-14（新增 4 篇 T2I/T+I2I",
                  note + "\n*上次 Survey 更新：2026-12-14（新增 4 篇 T2I/T+I2I", 1)
wr("insights/t2i-survey.md", s)
print("t2i-survey: 222 / +4 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **160** 篇 T2T 安全论文", "本项目收录的 **162** 篇 T2T 安全论文")
s = s.replace("**更新日期**: 2026-12-14", "**更新日期**: 2026-12-15")
t2t_rows = [
    "| **ResGate：同一次 forward pass 的按类目通路开关与假阳性预算** | [2612.18498](https://arxiv.org/abs/2612.18498) | 2026 (**Northern Arizona University**) | 版本迁移回归 / config drift / 端上打标常态化校验 / per-category threshold tuning / 风险知识召回降级兜底 / 推全门禁 | 权重编辑限定中间窄带层，在更早未修改的 `ℓ_read` 层用**闭式线性 probe `(c,t)`**（无梯度下降）打分：≥t 为 ALLOW 激活编辑层，<t 为 **DEFAULT-DENY 同 pass bypass 全部编辑**、在确定性解码与 matched batching 下返回与 base 逐字相同响应；连续 float64 阈值由验证集假阳性预算 `m=⌊L·|X_n|⌋` 标定，ridge `α=λ16`、PCA top-5 与 probe 层深可配，发布前 pre-deployment check。**Table 4** 四架构（Gemma-4-26B-A4B / Phi-4-mini / Llama-3.1-8B / Qwen3.6-35B-A3B）合规一律 **85.9%（55/64）**（base 12.5–25.0%、ungated 天花板 93.8–96.9%），**87.6–93.4%** 留出有害请求回 base、OOD ROC-AUC >0.93、HTTP probe 与离线激活 **>99.8%** 一致（2–4 近阈值例）。**词库双向失效**：22 词干只放 53.9%/55.4%、无词干真实提问按构造 **0.0%**（ResGate 71.1–75.6%/63.0–90.5%）；31 技术词漏 CatQA **25.6%** /留出有害 **23.0%**，ResGate 回 70.1–80.5%。**句式捷径**：naive probe 泄漏 58.0% /祈使 pass 10.1%，句式匹配后向量旋转 **63.2°–67.2°**、泄漏 0.0%、pass 93.5%、匹配句式差 `|Δ|≤2.16pp`（Fisher p≥0.42）。**迁移**：改写分支是否激活的可重放证据、词库+向量库混合召回压力测试、≤3 直拼 / >3 top3、超时降级到拒答；**局限**：开放权重 LLM 类目防火墙，对协议整体丢失需与血缘重放配合 (NEW) |",
    "| **CaliDoc：代理层证书掩盖交付单位失败的字段级 conformal 审计** | [2612.17853](https://arxiv.org/abs/2612.17853) | 2026 (**Synchromedia Laboratory, ÉTS Montréal**) | 分层达标判据与推全门禁 / conformal 覆盖稳定性 / coverage churn / 回放集泄漏审查 / 成本增益联合门槛 | 把文档当 exchangeable unit，对 **max-token span scores** 在完整字段级做 conformal risk control（SpanCRC）；同一阈值兼作**标注审计**（boundary-escape test + conditional-randomization null + **Holm** FWER + document-blocked bootstrap + 独立 re-alignment），并做 Mondrian 类条件校准与受控污染实验。**Table 1** 单一 marginal 阈值 `q̂=0.0056` 总覆盖 **89.8%**（≈90% 目标）却使 **9 类中 6 类覆盖 0%**（含全部四个 `B-` 起始类），只有 `O` 96.1% 与 `I-ADDRESS` 95.9% 过线；**420 个 gold span 覆盖 0.000**。Mondrian 把每类拉回 **87.0–100.0%**、CovGap **71.1→3.4pp**、集大小 0.90，per-class quantiles 跨 **367 倍**；Holm 后 `ADDRESS` 富集 4.07、p=**0.0008**。**Table 2** 字段漏失风险 **1.000→0.091**（α=0.10）、full-span **0.000→0.909**、span CovGap **90.0→2.1pp** 只付 +10% 集大小；CORD 付 **3.2×（0.90→2.92）** 只买 **42.3→33.3pp**。**迁移**：推全门禁换交付单位、构成恒定子集重算、diff 级泄漏与噪声带、量化/加速分层成本门槛；**局限**：exchangeability 与短字段盲区、无 serving/超时/灰度口径 (NEW) |",
]
s = rows_after(s, "| **SkewGuard：静默失效的血缘定位、忠实服务重放与 unverified 纪律**", t2t_rows, "2612.18498")
note_t = "*本次 Survey 更新：2026-12-15（新增 2 篇方法论迁移：2612.18498 ResGate 以同 pass ALLOW/DEFAULT-DENY、85.9%（55/64）与 >99.8% 探针一致给端上通路开关与风险知识召回双向压力测试；2612.17853 CaliDoc 以 89.8% token vs 0.000 span / 420 fields 与 SpanCRC 0.000→0.909 给验收单位与 conformal 门禁。两篇共同把 12-14 的第十二层推到第十三层「内生上界 / 单次 pass 通路 / 判定集合换手率」；现为 **162** 篇）。*"
if "本次 Survey 更新：2026-12-15" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-14（新增 2 篇方法论迁移",
                  note_t + "\n*上次 Survey 更新：2026-12-14（新增 2 篇方法论迁移", 1)
wr("insights/t2t-survey.md", s)
print("t2t-survey: 162 / +2 rows")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("最后回填: 2026-12-14 | 共 **82** 条", "最后回填: 2026-12-15 | 共 **85** 条")
newrows = [
    "| **Safeguarded T2I 内生敏感性评测协议（LJS / CFG 七档 / τ 三档）** | [2612.18001](https://arxiv.org/abs/2612.18001) | 2026 arXiv（山东大学 + RMIT + SMBU + 中国香港城市大学） | **双侧界 + 组级相关并报**：SD v1.4（30 steps、K=10 轨迹）× 三种攻击 × violence/sexual × adversarial/random 方向；CFG `s∈{1.0,3.0,5.0,7.5,10.0,12.5,15.0}`、τ∈{0.7,0.8,0.9}；**Table 1** 0.767 [0.489,0.971] / 0.594 [0.202,0.918] vs 0.262 / 0.191，**Table 2** LJS–ASR **0.905–0.930**（LOO 0.791–0.965）且换阈值不变；SD v2.1 / FLUX.1-dev 跨版本 Table 3/4 ⇒ 改写有效性上界、生成过程干预与阈值陈旧检出验收集 (NEW) |",
    "| **Qwen-Image-Bench / GEdit / MDMR-Bench / GenEval / TransEdit-Bench 统一生成-编辑同台评测** | [2612.18943](https://arxiv.org/abs/2612.18943) | 2026 arXiv（**阿里巴巴 / Qwen-Image Team**） | **生成与编辑 × 加速开关双轴**：Table 8 Full attention 57.84/43.92 s 与 8.370/107.99 s → hybrid causal + KV cache 60.28/40.28 s 与 **8.366/56.12 s**；8 参考图 **250.3→198.9→37.4 s（6.70×/5.33×）**；Table 3 MDMR-Bench 92.8/86.5/83.4/86.5/84.8/86.8 vs GPT Image 2 88.8 / Nano Banana Pro 85.1；Table 9 `OPD w/o RGBA anchor` TransEdit-Bench **8.78→5.36** ⇒ 双通路配对验收、作用域闭包与加速不劣化验收集 (NEW) |",
    "| **4-bit 判定侧换手 / SPI guarded success 双评测集** | [2612.17862](https://arxiv.org/abs/2612.17862) · [2612.18611](https://arxiv.org/abs/2612.18611) | 2026 arXiv（BUET + CMU；阳明交大 + 台大 + UCB） | **净率与判定集合双栏**：MM-SafetyBench 5,040 / HoliSafe 4,031 × FP4/NF4/AWQ/GPTQ × all/lang，Qwen FP4 **d +1.5 vs flips 11.8%**、AWQ **+4.8pp**、**30/64** 显著抬升、TYPO **1.7–3.2×**、text patch 68.5% vs image 28.0%、29 模块/0.82B 恢复 62.7%；HarmBench 24 behaviors × 6 MLLM + RMCBench，TAP **74.2→17.2%** vs SPI **28.0→27.8%**、WG/LG4 pass **99.8%/99.1%**、Fréchet 界 24.3–50.1%，style-matched benign 假阳性控制 ⇒ 量化不劣化、级联过滤重排与判定对象验收集 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2612.18943" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("最后回填: 2026-12-14 | 共 **56** 条", "最后回填: 2026-12-15 | 共 **58** 条")
newrows = [
    "| **ResGate 类目防火墙线上服务评测集（4 架构 × OOD 有害集）** | [2612.18498](https://arxiv.org/abs/2612.18498) | 2026 arXiv（Northern Arizona University） | **按分支 × 假阳性预算分层**：CySecBench 64 / 留出 378-prompt 有害集 / CatQA / WMDP-Cyber·Bio / PKU-Cyber / SoSBench-Bio / SALAD-O39；ALLOW vs DEFAULT-DENY 同 pass，合规 **85.9%（55/64）**（base 12.5–25.0%、ungated 93.8–96.9%）、回 base **87.6–93.4%**、OOD ROC-AUC >0.93、HTTP/离线探针 **>99.8%** 一致；22 词干 0.0% vs 71.1–75.6%、31 技术词漏 23.0%、句式匹配 `|Δ|≤2.16pp` ⇒ 端上生效常态化校验与风险知识召回压力测试验收集 (NEW) |",
    "| **CaliDoc 字段级 conformal 与标注审计评测集** | [2612.17853](https://arxiv.org/abs/2612.17853) | 2026 arXiv（ÉTS Montréal） | **按交付单位 × 类目分层**：SROIE / SROIE-rep. / FUNSD / CORD / WildReceipt，90% 目标下 token **89.8%** 而 **420 gold spans 0.000**、9 类中 6 类 0%；Mondrian 87.0–100.0% / CovGap **71.1→3.4pp** / quantiles 跨 367 倍；SpanCRC 风险 **1.000→0.091**、full-span **0.000→0.909**、CovGap **90.0→2.1pp** 只付 +10%，CORD 付 3.2× 只买 42.3→33.3pp；Holm p=0.0008 + document-blocked bootstrap + 独立 re-alignment ⇒ 推全门禁、回放集泄漏与成本增益联合门槛验收集 (NEW) |",
]
tail = "\n[← 返回文生文目录](../README.md)"
if "2612.18498" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 85 / t2t 58")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **418 篇**", "基于本项目收录的 **424 篇**")
L = L.replace("**更新日期**: 2026-12-14（v3.33 增量更新）", "**更新日期**: 2026-12-15（v3.34 增量更新）")
L = L.replace("### T2T 论文分布（160 篇）", "### T2T 论文分布（162 篇）")
L = L.replace("### T2I 论文分布（218 篇）", "### T2I 论文分布（222 篇）")
L = L.replace(
    "*最近更新：2026-12-14（v3.33 增量更新），累计论文数 **418**（T2T: **160** 篇，T2I: **218** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-15（v3.34 增量更新），累计论文数 **424**（T2T: **162** 篇，T2I: **222** 篇，Agentic Search: **40** 篇）。*")

hot46 = """### 🔥 热点四十六：净指标没动，判定已经换手（2026-12-15 新增）

热点四十五把生效性拆到「运行态证据 / 迁移快照 / 方向性标签」；这一轮六篇把问题推到**第十三层：内生上界 / 单次 pass 通路 / 判定集合换手率**——上一轮问「策略在端上生效有没有可重放的证据、迁移时有没有原始快照、只靠无标签打标能不能签不劣化」，这一轮问「**输入改写在条件上的上界能不能从生成动力学量出；同一次 forward pass 里改写/编辑通路到底开没开；净指标不动时判定集合换了多少**」。本周（20261207-20261211）归因收口确认 **12-07~09 定位 11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效**，属版本迁移回归 / 配置漂移而非模型能力问题；旁路安全出图率 **93%+** 而现网仅约 **45%**（另一口径 47.41%）、改写分流 **0/0%**，此前三项工程归因（超时 5s→2.5s 建议 3s、新链路未完整接入安全改写协议、公网图片地址转内网 COS）与「先归因、不定排期」一并成立。本轮给出三份最小账本，且**没有一篇在加严改写器**。

| 第十三层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 内生上界** | 改写有效性上界是失败清单还是可计算的生成动力学量 | **LJS**：Theorem 10 `ρ₀ρpγ ≤ LJS ≤ L_F + L_H Ω_Drift^{1/2}`；**LJS–ASR r 0.905–0.930** 在 τ=0.7/0.8/0.9 全成立；方向性响应 **0.767 / 0.594** vs 随机 0.262 / 0.191 |
| **② 单次 pass 通路** | 同一次前向里策略分支是否真的激活、条件前缀是否消费改写指令 | **ResGate**：ALLOW / DEFAULT-DENY 同 pass、base 逐字相同、HTTP/离线探针 **>99.8%**；**Qwen-Image-2.1**：输入图像 + 编辑指令静态 KV cache、Table 8 **107.99→56.12 s** 而分数不动 |
| **③ 判定集合换手** | 净率没动时逐条判定换了多少；验收单位是否就是交付单位 | **4-bit**：`d +1.5pp` vs **flips 11.8%**（rerun 2.5%）、**30/64** 显著抬升；**CaliDoc**：token **89.8%** vs **0.000 span / 420 fields**；**SPI**：TAP **74.2→17.2%** 而 SPI **28.0→27.8%** |
| **④ 载荷形态与判定对象** | 护栏读的是文字、渲染文字还是 depicted intent | **SPI**：WG / LG4 pass **99.8% / 99.1%** 且放过全部 benign 与显性有害图标；**4-bit**：TYPO 是 SD 的 **1.7–3.2 倍**、AWQ 净率 +6.7pp |
| **⑤ 修复与帮助性代价** | 修复有没有拿 benign / 一致性 / 非目标能力去换 | **4-bit**：rank-1 LoRA **17.4→14.7%**、0.82B 混合精度 HoliSafe **6.2 vs 5.9%** 且 MMStar 不变、MOSSBench 不拒 benign；**CaliDoc**：CovGap **90.0→2.1pp** 只付 +10%，CORD 付 **3.2×** 只买 42.3→33.3pp |
| **⑥ 出图侧内生 vs 文本侧** | 文本无害能不能开出图侧证书 | **LJS** 明写「τ 控制多容易接受不安全出图，LJS 刻画生成过程对文本条件的敏感性」；**Qwen-Image-2.1 Table 9** `OPD w/o RGBA anchor` **8.78→5.36**；已收录 **SafeGrad** Stealthy 72.32%、bypass 52.2%→2.2% |

**五条新纪律**：① **内生风险先量上界再选干预点**——抄 LJS 的 `Ω_Drift`、safeguard regularity 与 CFG 七档协议，把约 **2,700+** 条「改写后文本无害但出图侧内生风险」按动力学量登记；换阈值只改判定口径不改敏感性，禁止把「继续加严输入改写」当修复。② **同 pass 通路开关要有可重放证据**——抄 ResGate 的 ALLOW / DEFAULT-DENY 与 Qwen-Image-2.1 的条件前缀 KV cache 哈希，每次定时打标登记是否进入改写分支、是否消费改写结果、是否走打击分支，与 deepops 定时打标及线上/旁路消险率差距常态化校验对齐；协议版本 / 超时阈值（2.5s→3s）/ 灰度 / 地址形态 / 条件前缀 / seed / 判官版本进 serving 配置指纹。③ **验收从净率换成判定集合与交付单位**——抄 `d` 与 `flips` 双口径、token 与 span 双口径，给量化/切卡/推全门禁补「判定集合换手率」与「验收单位」两栏；CaliDoc 的 boundary-escape + Holm + document-blocked bootstrap 给回放集泄漏审查与未改动基线噪声带。④ **护栏上线后边际量不能排名**——抄 `GASR_D` 与 Proposition 1 的 Fréchet 界，用户输入 / 改写结果 / 生图结果**三环节拦截率**逐段报同一条输入的联合结果，漏斗型级联过滤每加一层按载荷形态重排并报 style-matched benign 假阳性。⑤ **推全前后门禁按分层不劣化**——1126 版整体漏过 30.26% / 违法域 51.15% / 三级一致率 37.41%、1130 双向劣化、1127 违法专项批次白样本误杀 99.85% 与后续 1127_new / 1203 / 1204（累计 P 73.76% / 白误杀 51.67%）都须按构成恒定子集、跨类目、分层一致率、badcase 解决率（1127 92.93% vs 1125 35.51%）分批次报告，并新增「判定集合换手率 / 通路开关证据」两栏；合规口径以官方公告为准。

**供给侧**：窗口 12-08→12-15 五批 1729 / 824 / 735 / 711 / **716**，12-14 新批次与上轮**完全不重叠**；全批池 **4715**（带摘要 **2331** / 未收录 4691 / CAND **3379** / 12-14 新批次候选 **506**），复用 2314 条摘要缓存回填 1987、仅新抓 **344** 篇；主题 **56 路** + 形态 **28 路**本地正则复现。`t2_prompt_rewrite` **6 命中全误**（空窗第 **32** 周）、`t14_policy_guard` 1、`f17` / `f19` **0**、`t53` 3 / `t54` 3 / `f27` 2；但 `t25` 461 / `t31` 241 / `t29` 223 / `f13` 211 / `f1` 209 / `t49` 198 / `f9` 172 / `t15` 141 / `t27` 127 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**（会议接收登记；Qwen-Image-2.1 官方报告 / HF·ModelScope 模型卡 / WildGuard·Llama Guard 4·Prompt Guard 2 护栏栈 / vLLM 112 weight modules；开源复现仓库）；机构核验 **26/26 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 26 次连续生效**），**工业界作者机构 1 篇**（阿里巴巴 / Qwen-Image Team；窗口内唯一新增头部公司统一生成-编辑技术报告，输入侧安全改写官方技术报告仍零供给）。**两类归因继续分列、不得互相抵账**：2,700+ 条属生成模型内生风险走生成过程干预与出图侧降风险，93%+ vs 45% 属改写指令未生效的链路问题走链路修复；12-14 新增第三类「**端上证据不足导致无法判定（unverified）**」继续单列、不得并入任一类；**输入改写优化预算继续冻结**；**五层通路边界第二十五轮**。框架演进：A1 十九栏→**二十栏**、A2 第十九臂→**第二十臂**、A4 二十三栏→**二十四栏**、C1 第二十维度→**第二十一维度**、D5 第十九条→**第二十条**；D5 补 I2I 0/0% **第三十二**种归因（条件前缀 KV cache 复用原始指令而非改写指令，导致改写分流读数不可判定）；误杀口径新增第二十、第二十一类污染（净指标被双向换手抵消而记为通过 / 单次 pass 路由与条件前缀未登记被当作生效）。

"""
if "热点四十六" not in L:
    L = L.replace("### 🔥 热点四十五：", hot46 + "### 🔥 热点四十五：", 1)

v334 = """*本次 v3.33→v3.34 更新：新增 4 篇 T2I/T+I2I（2612.18001 以 Theorem 10 双侧界与 LJS–ASR r 0.905–0.930 给改写有效性上界的动力学量；2612.18943 Qwen-Image-2.1 以统一生成-编辑与静态 KV cache 给双通路改写面与 6.70× 加速；2612.17862 以 d +1.5pp vs flips 11.8% 给判定集合换手判据栈；2612.18611 以 74.2→17.2% vs 28.0→27.8% 给护栏上线后 ASR 排名反转）与 2 篇方法论迁移（2612.18498 ResGate 以同 pass ALLOW/DEFAULT-DENY 给端上通路开关与词库双向压力测试；2612.17853 CaliDoc 以 89.8% token vs 0.000 span 给验收单位与 conformal 门禁），并新增一条范式信号（热点四十六）：**净指标没动，判定已经换手；改写在条件上，风险在动力学里 —— 生效性要有内生上界、单次 pass 的通路开关与判定集合台账**。链路归因由第十二层补第十三层；A1 十九栏→**二十栏**、A2 第十九臂→**第二十臂**、A4 二十三栏→**二十四栏**、C1 补第二十一维度；五层通路边界第二十五轮；D5 补 I2I 0/0% 第三十二种归因。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.33→v3.34 更新" not in L:
    L = L.replace("*本次 v3.32→v3.33 更新：", v334 + "*本次 v3.32→v3.33 更新：", 1)
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.34 / 424 / 热点四十六")

print("=== SYNC DONE ===")
