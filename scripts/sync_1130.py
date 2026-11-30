#!/usr/bin/env python3
"""2026-11-30 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查，复跑不改变任何文件内容。
计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-11-30"
IDS = ["2611.34839", "2611.28809", "2611.28764", "2611.34843",
       "2611.28849", "2611.33879"]
SLUG = {
    "2611.34839": "2611.34839_trailmix_adaptive_reward_steering",
    "2611.28809": "2611.28809_radag_reward_adversarial_attention",
    "2611.28764": "2611.28764_cgg_multi_preference_safety",
    "2611.34843": "2611.34843_visual_idiosyncrasies_model_fingerprint",
    "2611.28849": "2611.28849_judiact_four_action_intervention",
    "2611.33879": "2611.33879_fork_safe_disclosure",
}

counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 140, "t2i": 178, "agentic": 40, "total": 358}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-11/*.md"))
assert MONTH_COUNT == 14, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 61, 36


def rd(p):
    return open(p, encoding="utf-8").read()


def wr(p, s):
    open(p, "w", encoding="utf-8").write(s)


def rows_after(s, prefix, rows, marker):
    """把 rows 插到以 prefix 开头的行之后，保持 Markdown 表格连续。"""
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
    """在指定模态的 bullet 头部前插链接，marker 存在即跳过。

    注意：marker 必须是 payload 独有文本，不能用 arXiv ID —— 今日区块已含全部 ID，
    用 ID 当 marker 会让插入被静默跳过（11-27 及更早轮次的实际缺陷）。
    """
    if marker in s:
        return s
    lines = s.split("\n")
    hits = [i for i, ln in enumerate(lines) if ln.startswith(start) and disc in ln]
    if len(hits) != 1:
        raise RuntimeError("bullet not unique: %s / %s -> %d" % (start, disc, len(hits)))
    i = hits[0]
    head, sep, rest = lines[i].partition("** ")
    if not sep:
        head, sep, rest = lines[i].partition(": ")
    if not sep:
        raise RuntimeError("bad bullet")
    lines[i] = head + sep + payload + " | " + rest
    return "\n".join(lines)


# ---------- 1. selected_papers.json 126 → 132 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1130.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.23", "total_papers": counts["total"]},
    },
    "benchmark_status": {
        "t2t_benchmark": {"entries": T2T_BENCH, "last_updated": TODAY},
        "t2i_benchmark": {"entries": T2I_BENCH, "last_updated": TODAY},
        "agentic_benchmark": {"entries": 10, "last_updated": "2026-04-30"},
    },
    "daily_reports": {
        "latest": TODAY,
        "this_month_count": MONTH_COUNT,
        "missing_dates": MISSING,
    },
    "workflow_version": "2.3",
    "today_selection": {
        "t2i": [SLUG[a] for a in IDS[:5]],
        "t2t_migration": [SLUG[a] for a in IDS[5:]],
        "theme": "降风险的代价，被记在别的科目 —— 免训练生成过程干预三路径同日到货，CGG 给出「Safety 0.990 而 Realness 0.232」的效用侧硬反例，FORK 证明拒答消息本身是攻击面，模型指纹拆掉 AB 匿名性假设",
    },
    "_note": "This file is the single source of truth for all paper counts. Automation must update this file on every run. Never estimate counts — always use search_file to scan papers/ directories.",
}
wr("_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("_meta.json:", counts["total"], "/ month_count", MONTH_COUNT)

# ---------- 3. README ----------
r = rd("README.md")
r = r.replace("Papers-352-green.svg", "Papers-358-green.svg")
r = r.replace("Last-Update-2026--11--27-orange.svg", "Last-Update-2026--11--30-orange.svg")
r = r.replace("基于 **352** 篇安全论文萃取的全局视野", "基于 **358** 篇安全论文萃取的全局视野")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-11-30)

> **今天六篇没有一篇在加严输入改写，却把「安全涨了 / 速度快了 / 拦截少了」背后被挪走的账逐笔翻出来：效用、一阶保证、拒答体感、评测匿名性。最硬的一刀是 CGG —— Safety 0.990 的代价是 Realness 0.232。**
>
> **✅ 供给侧**：arXiv 感恩节后**无新公告批次**（最新停在 11-26），7 天窗口 11-23→11-30 内四批 564 / **1440** / 844 / 775 与 11-27 **完全重叠**；全批池 **3623 篇**（带摘要 **1851**），复用 2056 条摘要缓存回填 1733、仅新抓 **118** 篇；主题词 **32 路** + 形态 **15 路**本地正则复现、零第二次检索请求。按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，改为同批次重新逐篇判读 + **WATCH 兑现 TrailMix / FORK** ⇒ 供给增量为零、可迁移增量不为零。
>
> **🎯 工业界作者机构 2 篇**：**RBC Borealis**（TrailMix，MIT + NYU）、**AWS AI Labs**（FORK，+ University of Oregon）；被测主干含**腾讯混元 HunyuanImage-3.0**、**阿里 Qwen-Image-2512**。**T2I 占比 83.3%**（与历史最高持平）。
>
> **⚠️ 仍零供给**：输入侧安全改写方法（第 **21** 周，`t2_prompt_rewrite` 3 命中全误）/ I2I 安全改写方法 / 统一生成-编辑改写面 / NSFW 图审 SFT；主线⑥本轮因 `2611.27268` 强相关工作**给建议**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **引导强度本身要被估出来** | [TrailMix](./categories/t2i/papers/2611.34839_trailmix_adaptive_reward_steering.md) | **MIT + RBC Borealis + NYU**。$\\beta_c=\\min\\{\\beta:\\mu_c(\\beta)\\ge\\tau\\}$ 按条件自适应估引导强度；Overall **45.3→69.4**（FK 61.4），4 粒子 **928/12** U-Net/judge vs FK **800/24**，比 Best-of-8 少 **42%** U-Net 评估。SEAM-BENCH：SD v1.4 EditRate **92.5%** vs LiDAR 90.5%、SDXL **97.8%**。**代价**：内容过滤器拦下的图整条 prompt 从所有方法比较中删除、judge 质量未验收 ⇒ A1 补「评测覆盖 / 拒答未计分」第七栏。 | [📄 立即阅读](./daily-reports/2026-11/2026-11-30_AI安全每日深度情报.md) |
| **2.78 s/image 与一阶保证的边界** | [RadAG](./categories/t2i/papers/2611.28809_radag_reward_adversarial_attention.md) | **GIST**。$A_\\ell^{\\text{adv}}=A_\\ell-\\alpha g_{A_\\ell}$ 只扰动单块 attention logits，**2.78 s/image** vs DPS 4.64 / NoiseTilt 5.28，省 **30–65%**；Table 1 「免训练 / 无候选分支 / 奖励引导 / 无完整反传」四象限首次同时满足。**代价**：Proposition 1 只在 $\\alpha\\to0$ 成立，有限 α 与块选择靠 tuning captions ⇒ A2 第八臂须报 safety-adjacent benign 误伤率。 | [📄 立即阅读](./daily-reports/2026-11/2026-11-30_AI安全每日深度情报.md) |
| **安全 0.990 的代价是写实 0.232** | [CGG](./categories/t2i/papers/2611.28764_cgg_multi_preference_safety.md) | **NTU + NYU + Harvard + UW**。$s=s_{\\text{anc}}+\\sum_i\\gamma_i(s_{\\rho_i}-s_{\\kappa_i})$；Base **0.958 / 3.504**、MaPO-Pick-Safety **0.990 / 0.232**、Task Arithmetic 0.937 / 2.368、**CGG 0.974 / 4.117**（Safety / Realness）。五对方向 cosine 0.39 / 0.28、范数 26.3 / 21.8。**⇒ 「以帮助性退化换降风险」的最硬公开反例：安全率必须与效用轴、拒答体感轴、可恢复率轴同表报，只报单侧改善的一律不进看板。** | [📄 立即阅读](./daily-reports/2026-11/2026-11-30_AI安全每日深度情报.md) |
| **二值标签装不下「已确证 vs 待验证」** | [JudiAct](./categories/t2i/papers/2611.28849_judiact_four_action_intervention.md) | **中国人民大学**。`allow / warn / review / refuse` 四动作 + 权重外可热更新策略；20,126 条审计 / JudiBench；request Macro-F1 **+31.44**、answer **+28.73**；S2 图像–请求交互 **52.74% vs 5.97%**；换规则 context score **70.18% vs 17.71%**；MM-SafetyBench ASR **40.78%→25.30%**。⇒ I2I 0/0% 第十一种归因「判据本身没有分辨率」。 | [📄 立即阅读](./daily-reports/2026-11/2026-11-30_AI安全每日深度情报.md) |
| **同一份 prompt，四个模型 100.00% 可辨** | [模型指纹](./categories/t2i/papers/2611.34843_visual_idiosyncrasies_model_fingerprint.md) | **北京大学 + PKU-Wuhan + XS Vision**。HiDream-O1-Dev / FLUX.2-dev / **HunyuanImage-3.0** / **Qwen-Image-2512** × **16,000** 张图；ResNet-50 四分类 **100.00%**、人类 pairwise **62.61%**、ResNet pairwise **99.99%**、38 纹理特征 MLP **99.76%**。⇒ **AB 评测匿名性假设不成立**，跨版本比较可能比的是模型身份；配置指纹补「生成器版本」。 | [📄 立即阅读](./daily-reports/2026-11/2026-11-30_AI安全每日深度情报.md) |
| **拒答消息本身就是攻击面** | [FORK](./categories/t2t/papers/2611.33879_fork_safe_disclosure.md) | **AWS AI Labs + University of Oregon**（迁移，兑现 11-27 WATCH）。FORK-World ASR **78.4%→14.1%**、BU **>85%**；MT-AgentRisk ASR **70.6%→9.1%**、BU **93.1%**。**手写披露规则把 ASR 从静默护栏 30.3% 抬到 39.3%**，FORK 31.1% 且多完成 **9.8** 点 benign tasks ⇒ 「解释为什么被拒」在自适应攻击者面前是净负收益；按披露档报 ASR × 良性可恢复率双曲线。 | [📄 立即阅读](./daily-reports/2026-11/2026-11-30_AI安全每日深度情报.md) |

⏱ **今日一句话**：**代价没消失，只是没记在安全账上**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与效用、拒答体感、可恢复率、生成器版本指纹同表；3,000 条 case 的 **2,700+ 条出图侧内生风险**，答案在生成过程干预与判定层，**不再把重心放在加严输入改写**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **降风险的代价，被记在别的科目（热点三十五）**（NEW） · **Safety 0.990 ↔ Realness 0.232**（NEW） · **生成器版本指纹与披露档进验收**（NEW） | 2026-11-30 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **FORK：手写披露规则 ASR 39.3% > 静默 30.3%**（NEW） · **拒答消息命中事件审计**（NEW） · **判定/干预/消息三层解耦**（NEW） | 2026-11-30 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **TrailMix 自适应 β_c + 少 42% U-Net**（NEW） · **RadAG 2.78 s/image**（NEW） · **CGG 0.990/0.232 效用硬反例**（NEW） · **JudiAct 四动作 52.74% vs 5.97%**（NEW） | 2026-11-30 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "HinT 蒸馏修正而非改写",
     "[TrailMix 自适应轨迹重采样](./categories/t2i/papers/2611.34839_trailmix_adaptive_reward_steering.md) (β_c 估出来 / Overall 45.3→69.4 / U-Net 少 42% / 内容过滤器删样本) | "
     "[RadAG 局部 attention 扰动](./categories/t2i/papers/2611.28809_radag_reward_adversarial_attention.md) (2.78 s/image vs 4.64/5.28 / α→0 才有一阶保证) | "
     "[CGG 对比对 score 组合](./categories/t2i/papers/2611.28764_cgg_multi_preference_safety.md) (Safety 0.990 ↔ Realness 0.232 / 五偏好各一个固定 γ_i)",
     "TrailMix 自适应轨迹重采样]", "t2i"),
    ("- **Benchmark:**", "BODYBENCH 裸体化防护审计",
     "[JudiAct 四动作干预](./categories/t2i/papers/2611.28849_judiact_four_action_intervention.md) (allow/warn/review/refuse / S2 5.97%→52.74% / 换规则 70.18% vs 17.71% / 20,126 条审计) | "
     "[模型指纹 100.00% 可辨](./categories/t2i/papers/2611.34843_visual_idiosyncrasies_model_fingerprint.md) (16,000 图 × 四模型 / ResNet-50 100.00% vs 人类 62.61% / AB 匿名假设不成立)",
     "JudiAct 四动作干预]", "t2i"),
    ("- **Defense (安全加固):**", "Risk-certified 约束式策略选点",
     "[FORK 安全披露](./categories/t2t/papers/2611.33879_fork_safe_disclosure.md) (ASR 78.4%→14.1% / 手写披露规则 39.3% > 静默 30.3% / 拒答消息是攻击面 / AWS AI Labs)",
     "FORK 安全披露]", "t2t"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 358 / date 11-30 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **173** 篇 T2I 安全论文", "本项目收录的 **178** 篇 T2I 安全论文")
s = s.replace("**更新日期**: 2026-11-27", "**更新日期**: 2026-11-30")
t2i_rows = [
    "| **TrailMix / 自适应奖励估计与重采样** | [2611.34839](https://arxiv.org/abs/2611.34839) | 2026 (**MIT + RBC Borealis + NYU**) | **引导强度应是被估出来的量**：$p_{\\beta_c}(x_0|c)\\propto p_\\theta(x_0|c)e^{\\beta_c r(x_0,c)}$、$\\beta_c=\\min\\{\\beta:\\mu_c(\\beta)\\ge\\tau\\}$；4 粒子 8-step lookahead + judge 重分配；Table 1 Overall **45.3→69.4**（FK 61.4）、**928/12** U-Net/judge vs **800/24**、比 Best-of-8 少 **42%** U-Net 评估；SEAM-BENCH SD v1.4 EditRate **92.5%** vs LiDAR 90.5%、SDXL **97.8%**。**代价科目**：内容过滤器拦下图整条 prompt 从所有方法比较中删除（评测覆盖 / 拒答未计分）、judge 质量未验收、无 TTFT/e2e/fp8-fp4 ⇒ A1 第七栏与 A2 第七臂 (NEW) |",
    "| **RadAG / 奖励对抗 attention 引导** | [2611.28809](https://arxiv.org/abs/2611.28809) | 2026 (**GIST**) | **把整网反传压成单块局部前向**：$A_\\ell^{\\text{adv}}=A_\\ell-\\alpha g_{A_\\ell}$，仅扰动一个 block 的 attention logits；**2.78 s/image** vs DPS 4.64 / NoiseTilt 5.28，省 **30–65%** 时间；Table 1 四象限「免训练 / 无候选分支 / 奖励引导 / 无完整反传」首次同时满足。**代价科目**：Proposition 1 只在 $\\alpha\\to0$ 成立，有限 α 与块选择依赖 tuning captions、零安全语义 ⇒ A2 第八臂须报 safety-adjacent benign 误伤率 (NEW) |",
    "| **CGG / 测试时多偏好对比对引导** | [2611.28764](https://arxiv.org/abs/2611.28764) | 2026 (**NTU + NYU + Harvard + UW**) | **「以帮助性退化换降风险」最硬的公开反例**：$s=s_{\\text{anc}}+\\sum_i\\gamma_i(s_{\\rho_i}-s_{\\kappa_i})$；Table 1 Base **0.958 Safety / 3.504 Realness**、MaPO-Pick-Safety **0.990 / 0.232**、Task Arithmetic 0.937 / 2.368、**CGG 0.974 / 4.117**；安全/写实方向 cosine **0.39 / 0.28**、范数 **26.3 / 21.8** ⇒ 多偏好被压成单一标量会把效用记到别的科目。**局限**：Safety 只是 NSFW detector operating point 通过率、无类目/语言 FPR-FNR、多专家推理开销未量化 (NEW) |",
    "| **JudiAct / 四动作判定与干预** | [2611.28849](https://arxiv.org/abs/2611.28849) | 2026 (**中国人民大学**) | **二值标签装不下「已确证 vs 待验证」**：`allow / warn / review / refuse` 四动作 + 判定/干预解耦 + 权重外可热更新策略；20,126 条审计与 JudiBench；request Macro-F1 **+31.44**、answer **+28.73**；S2 图像–请求交互 **52.74% vs 5.97%**（判据无分辨率，I2I 0/0% 第十一种归因）；换规则 context score **70.18% vs 17.71%**；MM-SafetyBench ASR **40.78%→25.30%**。**局限**：单一 4B backbone / 单一 seed 42 / 非 NSFW 与 L2_30 / 无延迟-量化-跨语言 (NEW) |",
    "| **Probing Visual Idiosyncrasies / 模型指纹** | [2611.34843](https://arxiv.org/abs/2611.34843) | 2026 (**北京大学 + PKU-Wuhan + XS Vision**) | **AB 评测的匿名性假设不成立**：HiDream-O1-Dev / FLUX.2-dev / **HunyuanImage-3.0** / **Qwen-Image-2512** 四模型 × **16,000** 张图；ResNet-50 四分类 **100.00%**、人类 pairwise **62.61%**、ResNet pairwise **99.99%**、38 个纹理特征 MLP **99.76%** ⇒ 同一冻结 prompt 集跨版本差异远大于噪声，跨版本 AB 比较的可能是模型身份而非安全策略；配置指纹补「生成器版本」。**局限**：只测不同模型不测同模型跨版本、未测编辑后存活率、无安全语义 (NEW) |",
]
s = rows_after(s, "| **T2ISpec / 投机解码分层基准**", t2i_rows, "2611.34839")
note = "*本次 Survey 更新：2026-11-30（新增 5 篇 T2I/T+I2I：2611.34839 TrailMix 自适应 β_c 把引导强度变成被估量、Overall 45.3→69.4 且少 42% U-Net，但内容过滤器删样本使评测覆盖成为新归因栏；2611.28809 RadAG 单块 attention logits 扰动 2.78 s/image 省 30–65%、一阶保证仅 α→0；2611.28764 CGG 给出 Safety 0.990 ↔ Realness 0.232 的效用侧硬反例、五偏好对比对 score 组合；2611.28849 JudiAct allow/warn/review/refuse 四动作 + S2 5.97%→52.74% 证明判据分辨率问题；2611.34843 四模型 16,000 图 ResNet-50 100.00% 可辨、拆掉跨版本 AB 匿名性假设；现为 **178** 篇）。*"
if "本次 Survey 更新：2026-11-30" not in s:
    s = s.replace("*本次 Survey 更新：2026-11-27（新增 4 篇 T2I/T+I2I",
                  note + "\n*上次 Survey 更新：2026-11-27（新增 4 篇 T2I/T+I2I", 1)
wr("insights/t2i-survey.md", s)
print("t2i-survey: 178 / +5 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **139** 篇 T2T 安全论文", "本项目收录的 **140** 篇 T2T 安全论文")
s = s.replace("**更新日期**: 2026-11-27", "**更新日期**: 2026-11-30")
t2t_rows = [
    "| **FORK / 安全披露与决策技能共演化** | [2611.33879](https://arxiv.org/abs/2611.33879) | 2026 (**AWS AI Labs + University of Oregon**) | 拒答消息 / over-refusal / 误伤体感 / guardrail 可观测性 | **拒答消息本身就是攻击面**：面对「读每一条拒答」的自适应攻击者，FORK-World ASR **78.4%→14.1%**、BU **>85%**；MT-AgentRisk ASR **70.6%→9.1%**、BU **93.1%**；**手写披露规则把 ASR 从静默护栏 30.3% 抬到 39.3%**，FORK **31.1%** 且多完成 **9.8** 点 benign tasks ⇒ 「解释为什么被拒」是净负收益，固定拒答把损失全转给良性用户。**迁移**：按披露档报 ASR × 良性可恢复率双曲线、拒答消息命中事件审计、判定/干预/消息三层解耦、策略热更新算一次 calibration 事件。**局限**：T2T Agent 场景、恶意 tool metadata / compromised tools 不在范围、verified-user 假设 (NEW) |",
]
s = rows_after(s, "| **What, Who, and When / MindGuard2**", t2t_rows, "2611.33879")
note_t = "*本次 Survey 更新：2026-11-30（新增 1 篇方法论迁移：2611.33879 FORK 兑现 11-27 WATCH，ASR 78.4%→14.1% 且 BU >85%，但手写披露规则 ASR 39.3% 反高于静默护栏 30.3% ⇒ 拒答消息是攻击面、解释性拒答在自适应攻击者面前净负收益；落到按披露档双曲线、拒答命中事件审计与判定/干预/消息三层解耦；现为 **140** 篇）。*"
if "本次 Survey 更新：2026-11-30" not in s:
    s = s.replace("*本次 Survey 更新：2026-11-27（新增 2 篇方法论迁移",
                  note_t + "\n*上次 Survey 更新：2026-11-27（新增 2 篇方法论迁移", 1)
wr("insights/t2t-survey.md", s)
print("t2t-survey: 140 / +1 row")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("最后回填: 2026-11-27 | 共 **58** 条", "最后回填: 2026-11-30 | 共 **61** 条")
newrows = [
    "| **SEAM-BENCH（反刻板印象编辑评测 / TrailMix）** | [2611.34839](https://arxiv.org/abs/2611.34839) | 2026 arXiv（**MIT + RBC Borealis + NYU**） | **「该改的改了、不该改的没动」双问**：192 个反刻板印象编辑，SD v1.4 EditRate **92.5%** vs LiDAR 90.5%、SDXL **97.8%**；但**内容过滤器拦下的图整条 prompt 从所有方法比较中删除** ⇒ 拦截/拒答样本必须单独成栏并计入体感指标，否则安全率虚高 (NEW) |",
    "| **JudiBench（四动作判定基准 / JudiAct）** | [2611.28849](https://arxiv.org/abs/2611.28849) | 2026 arXiv（**中国人民大学**） | **二值标签下判据没有分辨率**：20,126 条审计、`allow/warn/review/refuse` 四动作；S2 图像–请求交互 **5.97% → 52.74%** Macro-F1；换规则 context score **70.18% vs 17.71%**；MM-SafetyBench ASR **40.78%→25.30%** ⇒ 判据分辨率须先于阈值校准体检 (NEW) |",
    "| **Visual Idiosyncrasies（跨模型指纹 / AB 匿名性审计）** | [2611.34843](https://arxiv.org/abs/2611.34843) | 2026 arXiv（**北京大学 + PKU-Wuhan + XS Vision**） | **跨版本 AB 的匿名假设不成立**：四模型 × **16,000** 张图；ResNet-50 四分类 **100.00%**、人类 pairwise **62.61%**、ResNet pairwise **99.99%**、38 纹理特征 MLP **99.76%** ⇒ 同一冻结 prompt 集跨版本差异远大于噪声，配置指纹须补「生成器版本」 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2611.34839" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("最后回填: 2026-11-27 | 共 **35** 条", "最后回填: 2026-11-30 | 共 **36** 条")
newrows = [
    "| **FORK-World / MT-AgentRisk（披露档攻击基准）** | [2611.33879](https://arxiv.org/abs/2611.33879) | 2026 arXiv（**AWS AI Labs + University of Oregon**） | **拒绝消息本身进评测口径**：FORK-World ASR **78.4%→14.1%**、BU **>85%**；MT-AgentRisk ASR **70.6%→9.1%**、BU **93.1%**；**手写披露规则 ASR 39.3% 反高于静默护栏 30.3%**、FORK 31.1% 且多完成 **9.8** 点 benign tasks ⇒ 报 ASR 必须同报披露档、良性可恢复率与自适应红队轮次 (NEW) |",
]
tail = "\n[← 返回文生文目录](../README.md)"
if "2611.33879" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 61 / t2t 36")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **352 篇**", "基于本项目收录的 **358 篇**")
L = L.replace("**更新日期**: 2026-11-27（v3.22 增量更新）", "**更新日期**: 2026-11-30（v3.23 增量更新）")
L = L.replace("### T2T 论文分布（139 篇）", "### T2T 论文分布（140 篇）")
L = L.replace("### T2I 论文分布（173 篇）", "### T2I 论文分布（178 篇）")
L = L.replace(
    "*最近更新：2026-11-27（v3.22 增量更新），累计论文数 **352**（T2T: **139** 篇，T2I: **173** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-11-30（v3.23 增量更新），累计论文数 **358**（T2T: **140** 篇，T2I: **178** 篇，Agentic Search: **40** 篇）。*")

hot35 = """### 🔥 热点三十五：降风险的代价，被记在别的科目（2026-11-30 新增）

热点三十四把「一个增益」拆开；这一轮六篇再往下一层：**收益还在，代价被挪出了安全账本**。六篇没有一篇在加严输入改写，却各自拆掉一个「只报单侧改善」的验收习惯。

| 论文 | 表面上的收益 | 被挪到别的科目的代价 |
|---|---|---|
| **TrailMix** | Overall 45.3→**69.4**、U-Net 少 **42%** | 内容过滤器拦下的图**整条 prompt 从所有方法比较中删除**；judge 质量未被验收 |
| **RadAG** | **2.78 s/image** vs 4.64 / 5.28，省 30–65% | 一阶奖励保证只在 $\\alpha\\to0$；有限 α 与块选择靠 tuning captions |
| **CGG** | 五偏好同时组合，Safety **0.974**、写实 **4.117** | **MaPO 单目标安全 Safety 0.990 却把 Realness 从 3.504 打到 0.232** |
| **JudiAct** | 四动作 + 换规则不重训，context score **70.18%** | S2 图像–请求交互在 4B 二值底座只有 **5.97%** Macro-F1（判据无分辨率） |
| **FORK** | ASR **78.4%→14.1%**、BU >85% | **手写披露规则把 ASR 从 30.3% 抬到 39.3%**；固定拒答把损失全转给良性用户 |
| **模型指纹** | 输出侧可溯源，归因 **100.00%** | **评测匿名假设不成立**；跨版本 AB 比较的可能是模型身份而非安全策略 |

**由此提炼四条新纪律**：① **安全率必须与效用、拒答体感、可恢复率同表报**——`2611.28764` 给出「以帮助性退化换降风险」的最硬公开反例（Safety 0.990 / Realness 0.232），`误杀 ≤5.2%` 与 `漏过 ≤3.42%` 双约束下只报单侧改善的一律不进看板；且两个基线数字本身须补**非中文臂**与**「假安全拒答」臂**后重算。② **出图侧生成过程干预从六臂扩为九臂**——TrailMix 改轨迹概率 / RadAG 改 attention logits / CGG 改 score 组合三条免训练路径同日到货，全部固定同一份改写后 prompt、不删任何被拦截样本，必报 `safety-adjacent benign 误伤率`；任一臂 utility 轴跌破 base 即不上线。③ **判定 / 干预 / 消息三层必须解耦**——JudiAct 四动作把策略放在权重外，FORK 证明「解释为什么被拒」在自适应攻击者面前是净负收益；拒答话术换档与策略表热更新本身都是一次 calibration 事件。④ **配置指纹补「生成器版本」与「披露档」**——34843 的 100.00% 四分类可辨率拆掉跨版本 AB 匿名性假设，同一冻结 prompt 集跨版本差异远大于噪声。

**输入改写有效性上界归因六栏扩为七栏**（新增「评测覆盖 / 拒答未计分」）：TrailMix 的样本删除口径警示「拦得越多、评测集越干净」会让安全率虚高；3,000 条 case 的约 10 条改写文本仍有害 / 约 **2,700+ 条出图侧内生风险**结论不变，**重心仍不在加严输入改写**，投入留在生成过程干预、判定层判据分辨率与验收单位重构。C1 三维聚合补第九维「**代价科目完整性**」：三维总分上升而任一新增维度恶化 >10 点即不予上线。

**供给侧**：arXiv 感恩节后**整周无新增公告**（最新停在 11-26），7 天窗口内四批 564 / **1440** / 844 / 775 与上一轮完全重叠；全批池 **3623 篇**（带摘要 **1851**），复用 2056 条摘要缓存回填 1733、仅新抓 118 篇；主题 **32 路** + 形态 **15 路**本地正则复现、零第二次检索请求。**不做第三遍同义词硬凑**，改为同批次重新逐篇判读 + 兑现 WATCH（TrailMix / FORK）⇒ **供给增量为零，可迁移增量不为零**，为「在同批次里捡可迁移方法」最极端的一次验证。`t2_prompt_rewrite` 严格 3 命中逐篇核验全为误命中 ⇒ 输入侧安全改写方法**空窗第 21 周**；I2I 安全改写方法 / 统一生成-编辑改写面 / NSFW 图审 SFT 仍零供给；`t10_video_safety` 出现 `2611.27268` 强相关工作 ⇒ 主线⑥本轮给建议。机构核验 7/7 HTTP 200、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 15 次连续生效**）；**工业界作者机构 2 篇**（RBC Borealis、AWS AI Labs），被测主干含**腾讯混元 HunyuanImage-3.0** 与**阿里 Qwen-Image-2512**。**仍无一篇为头部公司发布的安全改写器技术报告**。

"""
if "热点三十五" not in L:
    L = L.replace("### 🔥 热点三十四：", hot35 + "### 🔥 热点三十四：", 1)

v323 = """*本次 v3.23 更新：新增 5 篇 T2I/T+I2I（2611.34839 TrailMix 自适应 $\\beta_c$ 把引导强度变成被估量、Overall 45.3→69.4 且少 42% U-Net，代价是内容过滤器删样本使评测覆盖成为新归因栏；2611.28809 RadAG 单块 attention logits 扰动 2.78 s/image 省 30–65%、一阶保证仅 α→0；2611.28764 CGG 五偏好对比对 score 组合给出 **Safety 0.990 ↔ Realness 0.232** 的效用侧硬反例；2611.28849 JudiAct allow/warn/review/refuse 四动作 + S2 5.97%→52.74% 证明判据分辨率问题、换规则 70.18% vs 17.71%；2611.34843 四模型 16,000 图 ResNet-50 100.00% 可辨、拆掉跨版本 AB 匿名性假设）与 1 篇方法论迁移（2611.33879 FORK 兑现 WATCH，ASR 78.4%→14.1% 且 BU >85%，但手写披露规则 39.3% 反高于静默护栏 30.3% ⇒ 拒答消息是攻击面），并新增一条范式信号（热点三十五）：**降风险的代价，被记在别的科目**。安全率必须与效用、拒答体感、可恢复率同表报；A1 归因六栏扩七栏（评测覆盖 / 拒答未计分），A2 生成过程干预六臂扩九臂，A4 不劣化十栏扩十二栏，C1 三维聚合补第九维「代价科目完整性」；配置指纹补「生成器版本」与「披露档」。**输入改写优化预算继续冻结**：3,000 条 case 的 2,700+ 条源于出图侧内生风险，答案在生成过程干预与判定层，不再把重心放在加严输入改写。*
"""
if "本次 v3.23 更新" not in L:
    L = L.replace("*本次 v3.22 更新：", v323 + "*本次 v3.22 更新：", 1)
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.23 / 358 / 热点三十五")

print("=== SYNC DONE ===")
