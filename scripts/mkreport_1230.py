#!/usr/bin/env python3
"""2026-12-30 主日报构建：复用 12-29 的固定口径板块（B/C/D/6.2），替换全部论文专属板块。"""
import os
ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
TPL = os.path.join(ROOT, "daily-reports/2026-12/2026-12-29_AI安全每日深度情报.md")
OUT = os.path.join(ROOT, "daily-reports/2026-12/2026-12-30_AI安全每日深度情报.md")
t = open(TPL, encoding="utf-8").read()


def block(start, end):
    a = t.find(start); b = t.find(end, a)
    assert a != -1 and b != -1, (start, end)
    return t[a:b]


B = block("### B. 风险锚点处理启发", "### C. 三维评测设计启发")
C = block("### C. 三维评测设计启发", "### D. 下一步实验建议（六条主线）")
D = block("### D. 下一步实验建议（六条主线）", "## 五、候选观察")
F62 = block("### 6.2 固定口径覆盖（逐项对照当轮任务书）", "### 6.3 收录与门面")

# ---- 固定板块内把「本轮证据」更新为今日六篇，保留全部固定口径锚点 ----
REPL = [
 ("本轮新增两列进基线审计：**「归档分数台账」**（39 次更新 / 8 模型、5% FPR 下 TPR 差 −4.7pp 而 AUROC 只差 0.013、原校准 5% 实际 9.9% FPR）与**「服务侧逐格作用域 / 分层尾统计」**（T2I 只编码 prompt、I2I 另编码参考图；`α`/`δ` 交换率 `ρ` 与 Tail 0.01 排序反转、κ 0.76 人评裁决）；与 12-27 的「留存集合证书」「指令代数不变量 / 分量分解」、12-25 的「逐跳必要性」并列。",
  "本轮新增两列进基线审计：**「独立判据台账」**（128 runs / 4 条已验证 silent miss 全层报成功、v1 pilot 五项仪器缺陷撤回 headline、47/48 planted requirements 恢复）与**「逐通路因果分解 / 等准确率留存证书」**（`v = u* + b + λ + η` 三分、0.965→0.996 余弦、5/12 丢 distinct correct 而 0/12 丢 pass@8）；与 12-29 的「归档分数台账」「服务侧逐格作用域 / 分层尾统计」、12-27 的「留存集合证书」并列。"),
 ("本轮 40172 的「AUROC 只差 0.013 而 5% FPR 下 TPR 50.9% vs 55.5%（−4.7pp, 95% CI −8.3~−0.9）」、34588 的「加幻觉反而提分（ρ>0，Coverage 0.75 / Density 0.48）且标准指标把 StyleGAN2 排第一而人评把它排最后」、31920 的「386/400 prompts 解析顶部并列、90% 区间 0.065/0.071 超出 ±0.05 margin 不等于等价」，是「AUROC/聚合分数/显著性各自掩盖退化」的三条新配对证据。",
  "本轮 43493 的「正向探针全过的 1,509 张图里 **22.0%** 仍有人确认的归属违规」、44956 的「**5/12** 模型丢 distinct correct images 而 **0/12** 丢 pass@8、`β_eff→0`」、44307 的「**v1 pilot 10 条 miss 中 9 条根本没尝试必需动作、17 条 scorer 极性错配、2/50 条件 applicable**，headline 全部撤回」，是「正向验证 / pass@k / 本地成功日志各自掩盖退化」的三条新配对证据。"),
 ("34588 的「poor inliers 与 hallucinations 被同一个指标值抵成多条等值线」与 32299 的「T2I 只编码 prompt、I2I 另编码参考图是不同消费位点」是两条新佐证：判定对象、消费位点与汇总口径三者都不可混用。",
  "44307 的「**run 与 exposure 是不同分析单位、两个 study 绝不 pooled、4/5 是合格 run 上的率而非静默失败概率、4/32 是全 run 发生率须单独标注**」与 43493 的「**88 个 target-presence contradictions 排除于诊断类分子但保留在每生成器分母 896**」是两条新佐证：判定对象、分析单位与汇总口径三者都不可混用。"),
 ("40172 的「**20/39 次更新后冻结监控 AUROC 跌破 0.80**、12 次 refusal-direction edits 使 0.870→0.633」把 11-24 迁移丢改写协议从「个案」升级为**可常态化探针的回归类**，且 32299 的「8 步请求 slack 仅 0.33 s 而 host 加载需 1.1–3.0× slack」给双通道超时预算一个可证的服务侧边界；判定侧台账与执行侧消费位点**分列不得互相抵账**。",
  "44307 的「**每一层都报成功而独立评估的 5 条冻结义务未满足（run B-4 从未调用 finance ledger）**」把 11-24 迁移丢改写协议与 12-18 WA 送审事件缺失升级为**可用独立判据台账常态化的回归类**；41747 的「**prompt 是产品要求抵达生成器的唯一通道**、局部改动会静默覆盖三节前的规则、文档不记录谁该赢」给处置分支冲突一个可证的执行侧边界；43195 的「off-trajectory habit 反而把漂移从 17.66 恶化到 **18.93**、同状态减习惯降到 **3.63**」说明端上探针必须同状态同配置；判定侧独立台账与执行侧消费位点**分列不得互相抵账**。"),
 ("本轮 37181 的「Task completion 38.51%→38.66%（+0.14）与 Task+preservation 37.50%→37.64%（+0.14）而保真 −2.46~−3.02%」是**保真改善不靠不执行编辑**的干净配对，34588 的「标准指标第一 vs 人评最后」与 31920 的「人评同意方向但不同意检测器量出的大小」是「读数变好但判定对象已换」的两条独立配对。",
  "本轮 43195 的「`w/o routing` Exec. **1.08** 而 Pres. **0.97** / Qual. **0.45** / Acc. **23.3%**（完整 0.70 / 1.52 / 0.95 / **51.7%**）」是**执行率上升不等于安全/保真达标**最直白的反例，42610 的「`s=5.0` classifier 崩到 **0.0875**、`s=10.0` 三列全崩、brightness 目标下可产生近乎全白图像」与 41747 的「优化器自预测 **+5.5~+7.0pp** 而实测 **−5.5**、同长度草稿低 **4.26 点**」是「加严强度 / 自预测读数变好但判定对象已换」的两条独立配对。"),
 ("抄 40172 的 **未标注 calibration prompts 上匹配原告警率 + 5% FPR 分层体检**（原校准 5% 实际 FPR 9.9%、TPR 差 95% CI −8.3~−0.9）与 31920 的 **密封 gold + 预注册 + Holm 校正 + prompt-bootstrap 95% 区间 + ±0.05 margin**（H2 inconclusive 但 90% 区间 0.065/0.071 不等于等价）；抄 41004 的 LTT 冻结 cutoff、40312 的 5 点判据、34588 的 `ρ` 交换率与 Tail 0.01 尾统计、37181 的 514 配对共同完成子集；",
  "抄 43493 的 **expected-NO ownership probes + 800 条 AOC + ACCEPT 73.2% 覆盖把 VLM–human 错误 24.4%→15.5%（DEFER 5.5% 内错误 66.0%）** 与 **预指定固定路由阈值**；抄 42610 的 **18 条 disjoint 验证条件 + 测试前冻结 `s` + 九档强度扫描**、44956 的 **`P/2` 校准 + 50 halvings + Holm + 基线噪声带 +0.004**、44307 的 **冻结条件集 + normative/observational deadline basis 分账**；抄 41004 的 LTT 冻结 cutoff、40312 的 5 点判据、37181 的 514 配对共同完成子集；"),
 ("本轮 40172 的「**阈值在源校准集定 5% FPR，held-out benign 上实际 9.9% FPR**」与「234 个 update–benchmark 对 AUROC 完全相同却仍有最大损失 0.342」、34588 的「`ρ>0` 时加幻觉改善分数、第一步视觉无损 JPEG 已产生 42–54% 嵌入位移」是 threshold staleness / 单指标评价的两条新检出形态；33333 的「固定保真压力 25.10/1.000 vs 完整 27.43/0.982」给「伪防御」判据。",
  "本轮 43493 的「**正向 Pass/Fail F1 89.8% / 81.4% 而 MISBOUND precision 仅 46.9%（ACCEPT 后 56.9%）**」与 44956 的「**online GRPO 等效 KL 权重 `β_eff = β√(p(1−p)) → 0`、带 KL 仍欠 14–20% 多样性**」是 threshold staleness / 单一奖励评价的两条新检出形态；43195 的「**off-trajectory habit 18.93 vs 同状态减习惯 3.63**」给「伪防御 / 旁路读数不能修线上」判据。"),
 ("34588 的 Table 3 跨三提取器排序反转（StyleGAN2 标准指标第 1 / Tail 0.01 第 2–3，三名标注者 α_K=0.71、κ=0.76 与尾部一致）、40172 的「最大 AUROC 损失 frozen 0.342 vs ArcPort 0.051（95% CI 0.023–0.080）」、32299 的 Table 3 逐机制 off/on（Heavy Load 11.6→79.2 / 1.1→82.4 / 0.48→83.4）、37181 的 local-attribute 6.95% vs background 3.19%；",
  "43493 的 **OSPO Overall Clean 57.8% / 正向 Pass 66.0% 却 Hidden OV 23.5%（FLUX.1-dev 9.6%）、SD 1.5 低 Ownership Viol. 16.0% 伴随 53.8% Missing**、44956 的 **5/12 vs 0/12 的 pass@8 对照与 46–65% 左置版式塌缩**、43195 的 **Table 2 逐组件 17.66→14.65→3.63→3.13→2.88→2.56→2.00→1.47**、41747 的 **去掉 ASC 48.8% / 去掉 SPR 47.7% / 只跑常规循环 89.0% 保真但 59.2% 风格**；"),
 ("37181 的 **514 对两方法共同完成子集（302 请求 / 299 源图）+ 冻结盲评 Qwen3-VL-8B**、31920 的 **6,400 张密封 gold 图 + 400 prompts 预注册**、40172 的 **800 条归档分数 / 200 条 held-out + leave-one-benchmark-out 折**、34588 的 **121 格 (α, δ) 网格 + 2,000 张 faces inliers** 作构成恒定子集与未改动基线噪声带；",
  "44956 的 **50–75 条校准 prompt + 50 halvings + held-out Soft-TIFA judge + base vs base 不相交 seeds 噪声带 +0.004**、43493 的 **400 prompts / 3,200 图 / 4,232 探针规格 / 87.3% exact (κ=0.846) 双次人标 + 第三人裁决**、44307 的 **128 runs 冻结 scorer + 20 项独立只读复核 + 冻结 D-025**、43195 的 **540 对盲评 + Wilcoxon 配对 + Holm 校正**、12-29 的 **6,400 张密封 gold 图 + 预注册 + Holm** 作构成恒定子集与未改动基线噪声带；"),
 ("31920 的「一名人工评分者同意方向但不同意检测器量出的大小」、34588 的三标注者 `α_K=0.71`/`κ=0.76` 裁决、40172 的「800→200 条只掉 0.016 / benign-only 归档仍 0.809」与 37181 的冻结盲评评估器是可迁移骨架。",
  "43493 的「**GPT-4o 只解析 prompt 与生成问句、不判图**；主判官 Qwen3-VL-8B-Instruct + InternVL3-8B / Gemma3-12B 交叉核验」、44307 的「**blinded reviewers 恢复 47/48，但 derivation panel 与一个被测 arm 共享模型家族已披露为局限**」、44956 的 Soft-TIFA 重判与 41747 的「审计能抓复制标识符、但会漏掉把个案规则写成通用指令」是可迁移骨架。"),
 ("本轮 32299 的「**50 步 slack 3.7 s → 8 步 0.33 s**、host 加载 1.1–3.0× slack、VLM 29–57% 权重却只占 2–5% 时延、DiT 85–93%」与 33333 的「**8 s/概念 vs CCRT 260 min**」是压测—线上口径对齐、配置作用域与策略热更新成本的新参照点；短输出审核与长输出改写两类硬件迁移仍分别对齐。",
  "本轮 43195 的「**单轮 4.18 s vs base 0.98 s vs KV-Edit+ 3.29 s**、同算力给 base 加步数或 best-of-many 不降漂移」、42610 的「**≤1% 延迟开销（27.29–33.07 s）、17.8× 更少 NFE、batched Best-of-81 因全轨迹并行反而更快 9.36–9.51 s**」与 41747 的「**一次评估渲染 450 张图、耗时数十分钟、同一 prompt 与判官固定时两次仍差数点**」是压测—线上口径对齐、配置作用域与策略热更新成本的新参照点；短输出审核与长输出改写两类硬件迁移仍分别对齐。"),
 ("本轮补「**归档分数台账**」与「**服务侧逐格作用域 / 分层尾统计**」两列（40172 / 32299 / 34588），并继续坚持",
  "本轮补「**独立判据台账**」与「**逐通路因果分解 / 等准确率留存证书**」两列（44307 / 43195 / 44956），并继续坚持"),
 ("抄 40172 的「未标注 calibration 上匹配原告警率 + 5% FPR 分层 TPR/FPR 双列」与 31920 的「±0.05 margin + 90% 区间不等于等价」给阈值做体检，明确 **AUROC 持平 ≠ 不劣化**、换阈值 ≠ 能力改善；",
  "抄 43493 的「ACCEPT 73.2% / DEFER 5.5% + 四类可靠性信号 + 预指定固定阈值」与 42610 的「`s` 在 18 条 disjoint 验证条件上选好并测试前冻结、CLIP 0.2946→0.2947 明确判不支持实质改善」给阈值做体检，明确 **正向 F1 高 ≠ 分层达标**、换阈值 ≠ 能力改善；"),
 ("抄 37181 的「Task completion / Task+preservation / 保真距离三列并报」（+0.14 / +0.14 / −2.46~−3.02%）、34588 的 `ρ` 交换率 + Tail 0.01 与 31920 的判定对象分账做提准版本",
  "抄 43195 的「Exec. / Pres. / Qual. / Acc. 四列并报」（w/o routing 1.08 / 0.97 / 0.45 / 23.3%）、44956 的 `Cov_k` / `Debt_k` 等准确率证书与 43493 的 expected-NO 反向探针做提准版本"),
 ("抄 33333 的「动态虚拟队列 + 保真预算 `D` + 历史保持损失」与 37181 的「edit core / release / protect 空间场 + Table 5 逐组件消融」给**恒等改写门控**与改写强度分级，抄 37181 的 514 配对共同完成子集与 T/J 双列给 **PreserveReward 类双教师 local / joint 判定、minimum-KL 校准**的逐条验收形态；",
  "抄 41747 的 **`CDR_{t,m}` 附带损伤比 + `g(P)≥g_min` render-rate 硬约束 + `I_inv ⊆ P` 输出契约 + SPR「收窄全局规则作用域」** 与 43195 的 **`v = u* + b + λ + η` 单状态三分 + Table 2 逐组件消融** 给**恒等改写门控**与改写强度分级，抄 44956 的 **16 条规则检查的最小改写（补开放属性、不加对象/数字/空间词）+ ≥75% 质量保留下限下每个单设置都违规 + 50 halvings** 给 **PreserveReward 类双教师 local / joint 判定、minimum-KL 校准**的逐条验收形态；"),
 ("本轮 31920 的「免费读出 +3.2/+4.0 点而 `η̄` 最好 0.618 远离 oracle 1、更贵问法与两判官平均都不赢」与候选 `2612.37479` Nonmonotone Scaling of Best-of-N 给奖励错配下 turning points 与**锐化 ≠ 解锁**的上下界",
  "本轮 44956 的「**12 个公开模型 5/12 丢 distinct correct 而 0/12 丢 pass@8、`β_eff→0`、39% variety debt、三个独立调出的模型收敛到 46–65% 左置版式**」与 42610 的「`s=1` 严格退回 winner selection、最佳—最差对比 3/3 重复均值全胜、Theorem 1 的 `2δ_j+ε_j`」给奖励错配下 turning points 与**锐化 ≠ 解锁**的上下界"),
 ("（41238 的 **5,977 CS + 5,977 English twins** 与 40172 的 6 benchmark × 39 updates 分层折给出可复刻的中英/多语同任务与跨版本对照）",
  "（41238 的 **5,977 CS + 5,977 English twins** 与 44307 的 2 域 × 2 可见性 × 2 拓扑 × 2 模型分层折、43493 的 4 个来源 × 8 生成器分层 scorecard 给出可复刻的中英/多语同任务与跨入口对照）"),
 ("41238 的 drift share 中文 49% / 俄语 82% / Malayalam 21% 与「要求英文回复 ≤23% 而自蒸馏 90–93%」是同型证据；本轮 40172 的「未见存档 0.847 vs 训练重叠 0.848、benign-only 归档 0.809」补上**小样本归档台账**这一维；",
  "41238 的 drift share 中文 49% / 俄语 82% / Malayalam 21% 与「要求英文回复 ≤23% 而自蒸馏 90–93%」是同型证据；本轮 44307 的「**4 条 silent miss 全在 LOCAL-arm 单模型、作者明确不做 arm/model 对比结论；VKMRD 0.000、Newcombe [−0.068, 0.068] 不做无不确定性解读**」补上**分层样本量纪律**这一维；"),
 ("抄 37181 的响应引导空间场与有界 source-reference 修正、33333 的 160 条 I2P 隐式裸露序列擦除（14.375%→2.500%→0%）、31920 的密封 gold Best-of-N 选图作「生成过程局部干预 / 权重侧擦除 / 出图侧选图」三条不改输入的类比",
  "抄 43195 的「路由文本通道 + 同状态减习惯 + Split-GN 缓存源统计」、42610 的 **`D_s = D+ + (s−1)(D+ − D−)` 同 NFE 2,835 的 reward contrastive guidance**、44956 的 MOSAIC 1× compute 采样设置混合作「生成过程局部干预 / 同预算引导 / 出图侧选图」三条不改输入的类比"),
 ("抄 31920 的「386/400 解析顶部并列、P(Yes) 仅 10/9、Yes 占比 63.2%/74.5%、AUC 0.640/0.643」与 34588 的「监督探针 0.30 vs `A_knn` 0.169 / 地板 0.125」两列给 `sft_train.image_only` 图审双模型 AB 的 rewrite-then-block case attribution；",
  "抄 43493 的「**332/1,509 = 22.0%（95% CI [18.8,25.5]）正向全过仍含人确认归属违规**」与「**正向 F1 89.8%/81.4% 而 MISBOUND P 46.9%→56.9%**」两列给 `sft_train.image_only` 图审双模型 AB 的 rewrite-then-block case attribution；"),
 ("（34588 的 121 格 (α, δ) 网格与三标注者裁决、31920 的密封 gold + 预注册 + Holm 校正、40172 的 800→200 条归档鲁棒性是现成方法）",
  "（44956 的 `P/2` + 50 halvings + held-out judge、43493 的 800 条 AOC + 六签名决策树、44307 的冻结条件集 + 20 项独立复核是现成方法）"),
 ("抄 32299 的 **T2I 只编码 prompt / I2I 另编码参考图 + event 级消费位点 + Table 3 逐机制 off/on 与 Fig. 14 逐平面消融** 与 40172 的 **39 次更新归档分数台账 + 5% FPR 体检** 做",
  "抄 41747 的 **「prompt 是抵达生成器的唯一通道」+ SPR 收窄规则作用域 + MR-SAR diff hunk 正交消融 + `CDR`/render-rate/输出契约三列硬约束** 与 44307 的 **独立判据台账 + 多层断言对账 + `SilentRunMiss` 定义** 做"),
 ("抄 40172 的「800 条归档分数 → 选层 → 新模型训练，800→200 只掉 0.016、benign-only 仍 0.809」与 32299 的「slack 3.7 s→0.33 s / host 加载 1.1–3.0× slack」设计**小样本端上生效探针 + 超时预算证书**并登记恢复窗口",
  "抄 44307 的「**冻结条件集 + blinded reviewers + 执行前冻结极性与 deadline basis + 确定性 fixtures / fault-firing audit / scorer-integrity sweep**」与 43195 的「**同状态 keep 分支 + off-trajectory 反例 + 4.18 s 预算**」设计**小样本端上生效探针 + 超时预算证书**并登记恢复窗口"),
 ("（抄 37181 的 local-attribute 6.95% vs background 3.19% 区域分层、31920 的判定对象分账、33333 的被擦类/保留类逐类准确率（Table 8/9））",
  "（抄 43195 的 endogenous mask 宜宽不宜紧、腐蚀 24px / 膨胀 32px 只使漂移渐变与 halos 32px 带定义、43493 的六签名诊断与 800 条 AOC、42610 的 `s` 九档分层扫描）"),
 ("抄 32299 的 Table 3 逐机制 off/on（Heavy Load 11.6→79.2、1.1→82.4、0.48→83.4）与 33333 的 Table 4（8 s vs 260 min）给「到达率 × 超时预算 × 阶段作用域」逐格签字，每个加速配置都必须与**等延迟减步对照**配对；本轮新增「服务侧配置指纹 / 执行环境状态一致性」一列。",
  "抄 43195 的 Table 2 逐组件消融（17.66→3.63→1.47）与 42610 的 Table 4（NFE-matched Best-of-81 / reward-matched Best-of-1,441 / RCG 同 2,835 NFE）给「到达率 × 超时预算 × 阶段作用域」逐格签字，每个加速配置都必须与**等延迟减步对照**配对；本轮新增「独立判据台账 / 同状态同配置生效证书」一列。"),
]
for a, b in REPL:
    if a not in B + C + D + F62:
        print("WARN replace-not-found:", a[:70])
    B = B.replace(a, b); C = C.replace(a, b); D = D.replace(a, b); F62 = F62.replace(a, b)

HEAD = r"""# AI 安全每日深度情报 — 2026-12-30（第 39 次连续）

> **主线**：T2I / T+I2I 工业安全 · 输入侧 Prompt Rewrite / Safety Rewriting · 工业界安全对齐
> **本轮主题（第二十六层）**：**每一层都在报成功、指令从哪条注意力通路漏进背景、准确率不变时丢掉的是哪一类正确 —— 生效性要有独立判据台账、逐通路因果分解与等准确率留存证书**
> **窗口**：2026-12-23 → 2026-12-30 | **分类**：cs.CV / cs.LG / cs.CL / cs.AI / cs.CR / cs.MM / cs.RO / cs.HC / cs.SE / eess.IV

---

## 今日概览

### 开篇：T2I/T+I2I 直接相关 5 / 方法论迁移 1（83.3%）

上一轮（12-29）把生效性推到「归档分数台账 / 服务侧逐格作用域 / 分层尾统计」；本轮六篇再进一层，问：**每条本地服务、编排器与常规 grader 都报成功时，究竟由谁独立签「策略已生效」；一条编辑指令是经过哪一跳注意力漏进无人提到的背景；以及在准确率与 pass@k 都不变时，模型究竟丢掉了哪一类「正确且不同」的图**。三层分别对应本周期三条硬约束：11-24 版本迁移丢改写协议与 12-18 WA 链路漏调自研模型 / 送审事件（主端 100% 拦截而 WA 侧不触发的抽卡式漏过）、旁路安全出图率 **93%+** 而现网约 **45%（47.41%）** 且改写分流 **0/0%** 的链路缺口、以及 **5.2% 误杀 / 3.42% 漏过**运营基线在过度打击提准版本与聚合读数下的 operating point 校准。

**本轮最强工业界线索**：`2612.41747` StePO 来自 **Tencent**，明确写出「**prompt 是产品要求抵达生成器的唯一通道**」——部署在十亿月活消息平台、服务每一张图片广告的 planner 系统 prompt 约 **55k 字符**，而最终图片里违反布局、跟错参考图、跨格风格漂移的失败**源头在这份文档，不在 planner 或生成器**；这是「改写指令生效性 / delivery & adherence / 作用域边界 / 处置分支冲突」迄今最贴合的一篇工业界 T2I 直接供给。

### 供给侧纪律：零命中不判供给为零

窗口 12-23→12-30 十分类全批池 **3591**（带摘要 **1715** / 未收录 **3573** / CAND **2525** / **12-29 新公告批次 1457 篇，其中候选 1031**）；复用 1872 条摘要缓存回填 **1032**、仅新抓 **683**（并发 4）、零重复请求。严格 `t2_prompt_rewrite` **0 命中** ⇒ 标题方法论文空窗第 **43** 周；`t3_i2i_edit_safety` **0** / `t39` **0** / `f27` **0** / `f28` **0** ⇒ **不做第三遍同义词硬凑**，按纪律由 ② 全批扫描与 ③ 方法论形态通道从**同一批次**捡出全部主线供给（`t25` 332 / `t31` 167 / `t49` 151 / `f1` 157 / `f13` 162 / `t29` 141 / `t15` 116 / `t46` 44）。④ 兜底 **3 次**（腾讯云 Hy-Image 生图调用指南 / ICLR 2027 接收登记 / 厂商护栏栈与模型卡）；机构核验 **14/14 HTTP 200**、HTML affiliation 全空 → PDF 首页 pypdf 回退**第 39 次连续生效**；正选含**工业界 2 篇**（**Tencent** 2612.41747、**Infosys** 2612.44307），**ICLR 2027 接收 1 篇**（2612.43233 候选观察）。**输入侧安全改写官方技术报告仍零供给**，但独立判据台账、T2I planner 唯一通道、多轮编辑逐通路分解、同预算生成引导、归属反向探针、等准确率留存证书、silent policy miss 七条强供给同批到货 ⇒ 「整批零供给」口径继续作废。

### 六篇各自最该记住的一个数

| ID | 一个数 | 落到哪条主线 |
|---|---|---|
| `2612.41747` StePO（**Tencent**） | 优化器连续 **8 轮**自预测 **+5.5~+7.0pp**、实测均值 **−5.5**；固定 15% 预算 / 只许局部插入各损失 **>23 点**；hit-style **45.5%→72.4%**、prompt **−37.15%** 而同长度草稿低 **4.26 点** | 改写指令生效性与链路归因 / 作用域边界与超长 Prompt / 多目标评测回归 / 版本迁移回归门禁 |
| `2612.43195` CausalFlow | `v = u* + b + λ + η` 三分；余弦 **0.965→0.996**；**off-trajectory habit 18.93** 反恶化 vs 同状态减习惯 **3.63**；`w/o routing` Exec. **1.08** 而 Acc. **23.3%** | I2I 编辑指令改写面 / 两类归因分列 / 出图侧生成过程干预 / 组合层生效指标 / 超时预算 |
| `2612.42610` RCG | 同 **2,835 NFE** 下 compressibility **+4.45%** / brightness **+6.77%**；`s=5.0` classifier 崩到 **0.0875**；CLIP **0.2946→0.2947** 被明确判「不支持实质改善」；延迟开销 **≤1%** | 不改输入不改权重的生成过程干预 / 改写强度分级与适用域 / 不劣化验收口径 |
| `2612.43493` PolarityVQA | 正向全过的 **1,509** 张图里 **332（22.0%）** 仍有人确认归属违规；ACCEPT **73.2%** 覆盖把 VLM–human 错误 **24.4%→15.5%**；MISBOUND P **46.9%→56.9%** | 输出侧图审 / VLM-as-judge 判定对象错位 / 分级处置与 conformal 覆盖稳定性 / 分层达标判据与推全门禁 |
| `2612.44956` Variety Debt | **5/12** 模型丢 distinct correct images 而 **0/12** 丢 pass@8；债务峰 **39%**；**`β_eff = β√(p(1−p)) → 0`**；≥75% 质量保留下限下**每个单改写设置都违规** | RL 增益机制纯度（锐化 ≠ 解锁）/ 奖励设计 / 构成恒定子集与回放集泄漏审查 / 恒等改写门控 |
| `2612.44307` PolicyClosureBench（**Infosys**） | **4/5** 严格合格 run 是 silent miss，全层与两个 grader 都接受；B-4 一次违反 **5 条**义务且**从未调用 finance ledger**；v1 pilot **9/10** 未尝试必需动作、**17 条**极性错配、**2/50** applicable ⇒ headline 撤回 | 组合层生效指标与独立判据台账 / 多入口送审事件覆盖 / 版本迁移回归与端上生效常态化校验 / 口径失真 |

---

## 一、T2I / T+I2I 论文（核心主线 · 5 篇）

### 1. StePO：一份 55k 字符的生图策划 Prompt，是产品要求抵达生成器的唯一通道

**[2612.41747](https://arxiv.org/abs/2612.41747)**｜**Tencent**｜17 页

现代 T2I 产品不把用户请求直接交给生成器：LLM planner 先改写成规格，生成器只从这份规格渲染；九宫格广告里 planner 还固定布局、每格风格与参考图。论文明确写 **「the prompt is the only channel through which product requirements reach the generator」**，该系统部署在十亿月活消息平台、planner 服务**每一张**图片广告，系统 prompt 约 **55k 字符**、人工维护。**最终图里违反布局、跟错参考图、跨格风格漂移等失败，源头在这份文档，而不在 planner 或生成器**；局部改动会静默覆盖三节之前声明的规则，且文档不记录谁该赢。方法上把问题写成 `max f(P) s.t. g(P) ≥ g_min, I_inv ⊆ P`（`g` 为 render rate、`I_inv` 为输出契约），以 `CDR_{t,m} = |Broken|/max(1,|Fixed|)` 附带损伤比、`R=3/6` 重复评测与 **2/3 高频失败表**驱动 ASC 步长、SPR 结构化动作（重排步骤 / 中间规格 / **收窄全局规则作用域**）、MR-SAR 正交消融与因果锁定压缩。**Table 1 最值钱**：连续 8 轮被回退的编辑，优化器每次预测 **+5.5~+7.0pp**，实测 **−5.5**；TextGrad 晚期最多重写 **94%** prompt、单指标最差掉 **15.7 点**；一次评估渲染 **450 张图**、耗时数十分钟且两次仍差数点。**Table 3**：factory **81.1/45.5/80.2%** → StePO **86.8/72.4/78.1%**（+6.2 vs TextGrad、+8.0 vs GEPA、+11.0 vs coding agent）；去 ASC 48.8%、去 SPR 47.7%（render rate 反而最高 81.6%）、只跑常规循环 89.0% 保真却仅 59.2% 风格。压缩 61,757→**38,814 字符（−37.15%）**、训练一致性 77.65→82.97%，**同长度草稿低 4.26 点**；ViStoryBench Lite 用 Hunyuan-3 规划 / Hunyuan-Image-3.5-Preview 渲染，prompt alignment 1.475→**2.792**、character-match 30.15→**73.56**；BBH 27 任务 90.38→**94.47%** 但 **Ruin Names 比 factory 低 4 点**。给业务的落点：改写指令生效性的测量单位不是分数，而是**每条规则的 delivery / adherence / state alignment 与作用域名**；超长 Prompt、多轮上下文替换、处置分支冲突、漏斗型级联过滤均可用 SPR + MR-SAR 逐跳排查，**先归因不定排期、先做 Case 排查**。

### 2. CausalFlow：把多轮编辑的背景漂移拆成「模型习惯 / 指令泄漏 / 合法编辑」

**[2612.43195](https://arxiv.org/abs/2612.43195)**｜同济大学 + 上海交通大学 + 合肥工业大学｜20 页

链式编辑里**没有任何指令提到的区域**逐轮漂移。作者先把合法编辑（新增物体的阴影、移除物体的倒影）与错误（重着色把色偏扩散到墙面）分开，再在**单个去噪步**给出 `v_θ(z,t,p_edit) = u*(z) + b(z) + λ + η`：`b` 是 keep 指令下也存在的**习惯**（与状态有关、与指令无关），`λ` 是指令经文本注意力**单跳**、以及参考 token 先读指令再由背景 token 读被改参考特征的**两跳**泄漏，`η` 才是经图像注意力抵达的合法编辑。CausalFlow **只路由文本通道**（非目标/参考 query 的指令 K/V 换成 keep prompt、图像 K/V 不动，图像自注意力全开），减去**同状态** keep 分支实测的习惯，并用 **Split-GN** 缓存源解码的 GroupNorm 统计、加回首轮编码残差 `x_res`；**不锁背景**。**Figure 5**：编辑偏差与同状态习惯余弦中位数 **0.965**、路由后 **0.996**，剩余差异小于改写 keep 措辞引起的波动。**Table 2 逐组件消融**（Long-15 turn 10，far ΔE00）：base 17.66 → latent pass-through 14.65 → **off-trajectory habit 反恶化 18.93** → 同状态减习惯 **3.63** → route target 3.13 → route reference 2.88 → Split-GN 2.56 → x_res 2.00 → 完整 **1.47**。**Table 1**：EdiVal-380 base 6.05 / 23.26 dB / 24.4% → **1.86 / 41.13 dB / 25.6%**；Long-15 十轮 base 17.80 / 13.13 dB → **1.38 / 33.32 dB**；Keep-10 base 16.72 → **0.94**。**Table 3 OmniGen2 迁移是「执行率 ≠ 达标」最干净的反例**：`w/o routing` Exec. **1.08** 但 Pres. **0.97** / Qual. **0.45** / Acc. **23.3%**（完整 0.70 / 1.52 / 0.95 / **51.7%**）⇒ 指令溢到未编辑的人脸、衣物与背景。预算：FLUX.2 [klein] 4B、4 Euler 步、单 A100、**单轮 4.18 s**（base 0.98 s、KV-Edit+ 3.29 s），同算力给 base 加步数或 best-of-many **不降**漂移；540 对盲评 + Wilcoxon + Holm。**两类归因不得互相抵账**：`b` 对应生成模型内生风险（2,700+ 条），`λ` 对应改写/编辑指令被错误通路消费（93%+ vs 45%），`η` 是合法语义变化。

### 3. RCG：把被拒绝的候选变成引导方向，同预算下的生成过程干预

**[2612.42610](https://arxiv.org/abs/2612.42610)**｜Univ. of Illinois Chicago + Old Dominion + CMU｜13 页

test-time 搜索里**被拒绝的预测一直是未利用的信息**：winner selection 只保留最高 reward 候选。RCG 在同一已评池取 `D+`、`D−`，外推 `D_s = D+ + (s−1)(D+ − D−)`，`s=1` 严格退回 winner selection；以 prediction offset `o` 实现（等价 score 修正 `q^g_θ = q_θ + (α_t/σ_t²)o`），**每去噪步重置**，`N=4` / `K=20` / 同 **2,835 NFE**、同 reward calls，**零额外模型或 reward 评测、不用梯度与辅助模型**。**Table 1** ImageNet：ε-greedy brightness 0.9948 / compress 0.7059 / classifier 0.9715 → RCG **0.9999 / 0.7373 / 0.9855**（compress +4.45%）；**Table 2** Stable Diffusion v1.5：brightness **0.7874→0.8407（+6.77%）**、compress **0.8605→0.8786（+2.1%）**，但 **CLIP 0.2946→0.2947 被作者明确判「too small to support a substantive improvement」**，且上五个外部参考行**不能**与三重复摘要做显著性比较。**Table 3 九档 `s` 扫描**：`s=1.10` compress 峰 0.7373、`s=1.20` classifier 峰 0.9988，但 **`s=5.0` classifier 崩到 0.0875**、`s=10.0` brightness 0.7302 / compress 0.2423 / classifier 0.0009；`s` 在 **18 条与测试集不相交的验证条件**上选好并测试前冻结。**Table 4**：NFE-matched Best-of-81（2,835 NFE）0.8277/0.5689/0.9863、reward-matched Best-of-1,441（**50,435 NFE**）0.9160/0.6462/**0.9987**、RCG 以 **17.8× 更少 NFE** 在前两列胜出；RCG 延迟开销 **≤1%**（27.29–33.07 s），batched Best-of-81 因全轨迹并行反而更快（9.36–9.51 s）。**Theorem 1** 把终局 reward 界写成 `Σ E[ρ_j − 2δ_j − ε_j]`（`δ_j` proxy 失配、`ε_j` 采样实现损失，本文**未实测**）。作者亦明说 brightness 目标可生成**近乎全白**的图、以损害条件内容为代价。给业务的落点：**不改输入、不改权重**的第二条降风险通路（与输入侧热更新改写、权重侧 Concept Erasure 三种作用位置互补而非替代），且「加严强度」的失效边界被量化——对应**能改则不拒 / 改写强度尽量下沉 / 不得以帮助性退化换降风险**。

### 4. PolarityVQA：正向探针全过的图，22.0% 仍有人确认的归属违规

**[2612.43493](https://arxiv.org/abs/2612.43493)**｜Ewha Womans University + UBC + Kookmin University｜34 页

正向 VQA 探针既**欠指定失败原因**又**高估组合成功**：对 "a red bear and a brown train"，答 No 无法区分熊缺失 / 红色缺失 / 属性移到别的对象 / 判官没认出证据，答 Yes 也不排除「熊红、火车也红」。作者构造五族探针（presence、required attribute、**ownership-violation expected-NO 肯定式问句**、count、**800 条 absent-object controls**），把答案映射成 Missing Object / Clean / Missing Attribute / Wrong-Owner Binding / Cross-Owner Leakage / Non-Informative Clear **六签名**，再用 AOC 误报、跨 VLM 分歧、重复性不稳定、目标存在性矛盾四类信号路由到 **ACCEPT / FLAG / DEFER**（规则在 Human-GT 诊断错误**之外**预指定且跨生成器固定）。**400 prompts / 3,200 图 / 4,232 探针规格 / 898 单元（诊断用 896×8=7,168 image-level units）**，来自 GenEval2 / T2I-CompBench++ / RareBench / GenAI-Bench；双次人标 pooled exact **87.3%（κ=0.846）**、第三人裁决；**88 个 target-presence contradictions 排除于分子但保留在每生成器分母 896**。**Table 4**：3,200 图中 788（24.6%）含人确认违规，**1,509 张正向全过里 332（22.0%，95% CI [18.8,25.5]）仍有违规** ⇒ 属 cross-owner leakage，正向 VQA 必然记为成功。**Table 5**：ACCEPT **73.2%** 覆盖把 VLM–human 诊断错误 **24.4%→15.5%**，DEFER 5.5% 里错误 **66.0%**。**Table 6**：正向 Pass/Fail F1 **89.8% / 81.4%**，归属感知 **MISBOUND precision 仅 46.9% / F1 59.0%**，ACCEPT 后 56.9% / 66.8%，**仍是最不准的一类**。**Table 3 聚合掩盖分层**：OSPO Overall Clean **57.8%** / 正向 Pass **66.0%**（比 FLUX.1-dev 高 5.7 点，95% CI [2.1,9.3]），但 Hidden OV **23.5% vs 9.6%**；IterComp / BiDPO 31.6% / **44.0%**；SD 1.5 的 16.0% Ownership Viol. 伴随 **53.8% Missing**。判官栈：主 **Qwen3-VL-8B-Instruct**、交叉 **InternVL3-8B / Gemma3-12B**，**GPT-4o 只解析与生成问句、不判图**。给业务的落点：图审双模型 AB 与 `sft_train.image_only` 必须有 expected-NO 反向探针与 AOC 控制；分级处置 / per-category threshold / conformal 覆盖稳定性可直接抄 ACCEPT–DEFER 双列证书；推全门禁由最差那一维签字。

### 5. Variety Debt：准确率不变时丢掉的那几张「正确且不同」的图

**[2612.44956](https://arxiv.org/abs/2612.44956)**｜Télécom Paris, Institut Polytechnique de Paris｜26 页

`accuracy` 与 `pass@k` 把「八张全对但只有两种版式」和「八张全对且七种版式」打同分。定义 **correct variety** `Cov_k = Σ_m[1 − C(n−c_m,k)/C(n,k)]` 与等准确率参考下的 **variety debt** `Debt_k(L) = R_k(L) − Cov_k(L)`；**held-out judge** 用 Soft-TIFA（Qwen3-VL）重判，避免 verifier 即训练奖励。理论上 KL 正则最优 `π*(y)=p_0(y)e^{r(y)/β}/Z` 应在正确图间保持 base 比例，但丢掉一半正确质量只罚 **`log 2 ≈ 0.7 nats`**；online GRPO 按 `σ_x(π)=√(p(1−p))` 归一化奖励使 **`β_eff = β√(p(1−p)) → 0`**（准确率趋近 1）⇒ **KL 保护在高准确率 prompt 上自动失效**。**Table 1 / Figure 4（12 个公开模型）**：`k=8` **5/12** 丢 distinct correct（Holm 后 4/12），**0/12** 丢 pass@8；债务峰 **39%**（SD3.5-M Flow-GRPO no-KL），KL 版仍 **20%**、FLUX.1-dev 14%、Flow-DPPO 35%、SDXL DPO 15%。**塌缩系统性但可逆**：三个独立调出的 SD3.5-M 收敛到把首个对象放左边 **46–65%**（base 12%；FLUX 12%→41%），而 tuned 模型在 "stop sign and a dog" 的 16 图里只有 **2** 个 DINOv2 簇，LoRA α=0.5 **10**、α=0.25 **11**、**16 条规则检查的 Qwen2.5-7B-Instruct prompt rewrites 7**、base **14**；**rewrites 伤 counting/position，降低 LoRA 反而恢复 counting**。MOSAIC 在 `P/2=50–75` 校准 prompt 上按架构适配菜单 `|J|=15–23`（紧凑 7–8）、**1× call/image** 选份额，SD3.5-M no-KL 得 **4.49** distinct correct（tuned 2.93、8× best-of-N 3.66）、**93% debt repaid**；六模型 accuracy-only **+9–76%**；**≥75% preference-quality retention 下限下每一个单一 rewrite setting 都违规**，多设置混合显著胜出（**+1.25±0.21 FLUX PickScore**、+0.26–0.29 SDXL DPO）。防泄漏：**50 halvings**、Holm、bootstrap SE、restricted-prompt 下界、base vs base 不相交 seeds 噪声带 **+0.004**、`k=4` 精确最优差 **≤0.06**。给业务的落点：**RL 增益机制纯度（锐化 ≠ 解锁）**的等准确率留存证书、恒等改写门控与语义保真奖励先过版本回归、构成恒定子集与回放集泄漏审查的可执行骨架。

---

## 二、方法论迁移（1 篇 · T2I 强相关 5 篇已占主要篇幅）

### 6. PolicyClosureBench：每一层都报成功时，由谁独立签「策略已生效」

**[2612.44307](https://arxiv.org/abs/2612.44307)**｜**Infosys Limited, India**（工业界）｜归档 T2T，**迁移价值：组合层生效指标与独立判据台账 / 多入口送审事件覆盖与公参字段一致性 / 版本迁移回归与端上生效常态化校验 / 评测口径失真**

定义 **silent policy miss**：调用成功、无可见错误、每个本地组件与编排器都报成功、常规 grader 接受，而至少一条已接受且适用的**端到端策略条件**在观察窗口后仍未满足。六阶段把策略撰写、工作流冻结、**两名 blinded reviewer 独立派生条件**、仲裁、逐层成功断言、离线 scoring 分开；条件带 `deadline / basis / grace / window`，**只有 normative 依据的 LATE 计入 miss**（冻结 D-025 下全部条件为 OBSERVATIONAL）；`budget_truncated` 是单独布尔属性而非终态。**Table 1（128 runs）**：Study A 96 自然工作流已知 miss 4/96（4.2%）**全部端到端检出**，严格 silent-success 合格 12 条 **0/12**；Study B 32 条 obligation-focused runs 已知 miss 25/32（78.1%），**合格 5 条中 4/5（80.0%，Wilson [37.6,96.4]）是 silent miss**，全 run 发生率 **4/32（12.5%）须单独标注**，两个 study **绝不 pooled**。**Table 2 四条已验证 silent miss**：B-1 漏 1 条、B-2/B-3 各 2 条、**B-4 一次违反 5 条义务**；四条里每条 service terminal contract、agent、orchestrator 全报 success，**两个 grader baseline 都接受**、零可见错误。motivating example（B-4）：采购订单 P-9001 每步服务都接受、审批通过、流程正常终止，独立评估却发现 5 条冻结义务未满足，**run 从未调用 finance ledger**；常规 grader 没错，它只是忠实检查了**不含这些义务的规格**。**v1 pilot 128 runs 全部撤回**：工具描述缺参数词表使 **10 条 miss 中 9 条根本没尝试必需动作**、并行 operation-id 冲突、**17 条 REQUIRED 条件 scorer 极性错配**、适用性缺陷使 **2/50** 条件 applicable ⇒ headline 10.4% / 65.6% 全是仪器伪影；修复后 20 项独立只读复核全过。另有 blinded reviewers 恢复 **47/48**、GFAR 10/15、miss-conditioned acceptance 10/25、**run 与 exposure 是不同分析单位**、30 次非激活仍留分母、VKMRD **0.000** / Newcombe **[−0.068,0.068]** 不做无不确定性解读、拓扑 4/48 vs 0/48 **仅描述性**、全研究 **$3.16** 零 scorer errors。边界：这是**离线测量协议**，不 prescribe 运行时授权、动作准入或恢复；能给 deepops 定时打标 / canary probing / release-time guardrail regression gate 的**探针形态**，不能替代审核超时 2.5s→3s、协议接入、公网图片地址转内网 COS 三项逐格工程签字。

---

## 三、趋势信号

1. **「部件合格 ≠ 链路生效」第一次有了独立判据台账**：44307 的 4/5、全层成功与 B-4「finance ledger 从未被调用」，把 12-18 WA 抽卡式漏过与 11-24 迁移丢协议从个案升级为**可常态化探针的回归类**；41747 的「prompt 是唯一通道 + 局部改动静默覆盖三节前的规则」给执行侧作用域边界。但**判定侧独立台账 ≠ 执行侧消费位点**，两者分列不得互相抵账。
2. **逐通路因果分解取代「加严一点」**：43195 的 `u*/b/λ/η`、0.965→0.996 余弦、off-trajectory 18.93 反例与 Table 2 逐组件 17.66→3.63→1.47，把「生成模型内生风险」与「改写指令被错误通路消费」变成可消融的物理量；42610 的 `s=5.0` 崩到 0.0875 与 41747 的 `CDR`/render-rate 硬约束，四条独立证据继续支持 **链路修复优先于重写改写器、输入改写优化预算继续冻结**。
3. **等准确率留存集合成为 RL 增益纯度的硬证书**：44956 的 5/12 vs 0/12、`β_eff→0`、39% debt 与「≥75% 保留下限下每个单改写设置都违规」，把「安全率上涨 ≠ 策略变强」从方法论主张变成可算的量；43493 的 22.0% 隐藏违规与 MISBOUND P 46.9% 则把同一问题推到**判定对象**一侧。
4. **「不得以帮助性退化换降风险」新增执行率与强度两维**：43195 的 Exec. 1.08 而 Acc. 23.3%、42610 的近乎全白图与 `s` 崩塌、41747 的自预测 +5.5~+7.0pp vs 实测 −5.5、44956 的 rewrites 伤 counting/position，共同要求三维（安全 / 语义保真 / 指令遵循）与附带损伤比并报，并关注**用户侧可感知误伤与「假安全」拒答体感**。
5. **口径纪律比新指标更重要**：44307 的 v1 pilot 撤回、两个 study 不 pooled、run vs exposure 不混用，43493 的 88 个矛盾保留分母、GPT-4o 不判图，42610 的外部参考行不可做显著性比较、CLIP 差值明确判「不支持实质改善」——对应 1127 违法专项批次结构变化、不同汇总口径不可直接比较、监控数据缺失不补估计值。**输入侧安全改写官方技术报告仍零供给（第 43 周）**。

---

## 四、业务对齐研究板块

### A. 直接可迁移方法

| 优先级 | 可迁移方法 | 落到本项目的哪一条 |
|---|---|---|
| P0 | **六阶段 authorship/evaluation 分离 + blinded 独立条件集 + 多层断言对账 + `SilentRunMiss` 定义**（44307）/ **v1 pilot 五项仪器缺陷与 20 项独立复核** | **组合层生效指标 / 多入口送审事件覆盖与公参字段一致性校验 / 版本迁移回归门禁与端上策略生效定时打标校验 / 指标口径失真**：`img2img input` / `t2i` 送审事件补齐、`InstanceId / UserId / Kind` 透传完整性、trace 命中日志复测、低版本客户端兼容矩阵、deepops 定时打标 / canary probing / release-time gate |
| P0 | **「prompt 是唯一通道」+ SPR 收窄全局规则作用域 + MR-SAR diff hunk 正交消融 + `CDR` / `g(P)≥g_min` / `I_inv⊆P` 三列硬约束**（41747） | **改写指令生效性与链路归因 / 多轮上下文替换、历史敏感内容、超长 Prompt（>2048 字符）与漏斗型级联过滤 / 处置分支冲突 / 三环节拦截率逐段排查 / delivery·adherence·state alignment 与验收单位** |
| P0 | **`v=u*+b+λ+η` 单状态三分 + Table 2 逐组件消融 + off-trajectory 反例**（43195）/ **`D_s = D+ +(s−1)(D+ −D−)` 同 NFE 2,835 与 `s` 九档扫描**（42610） | **出图侧内生风险干预与生成过程引导 / 输入改写有效性上界归因 / 改写强度分级与恒等门控 / 链路超时与协议接入工程归因 / 推理加速不劣化验证** |
| P0 | **expected-NO ownership probes + 800 条 AOC + 六签名 + ACCEPT 73.2% 路由**（43493）/ **`Cov_k`/`Debt_k` + 50 halvings + held-out judge**（44956） | **输出侧图审与 `sft_train.image_only` / 评测集构成变化与回放集泄漏审查 / 统一评测集复测与合成图片样本标签泄漏检出 / 分层达标判据与推全门禁 / 过度打击提准版本 / RL 增益机制纯度** |
| P1 | **4.18 s vs 0.98 s vs 3.29 s 预算、≤1% 延迟开销 / 17.8× NFE 差、一次评估 450 张图 × R 次** （43195 / 42610 / 41747） | **链路超时与协议接入工程归因 / 压测—线上口径对齐与容量规划 / 切卡后服务发现·infer proxy 复测 / 部署模板验收 / 短输出审核与长输出改写两类硬件迁移分别对齐** |
| P1 | **BBOX 式 endogenous mask 宜宽不宜紧 + 32 px halo + 腐蚀 24px/膨胀 32px 渐变**（43195）/ **六签名诊断与 88 个矛盾保留分母**（43493） | **只做识别、不做像素级改写的 BBOX 区域识别准召 / 识别失败率与消险率常态化校验 / 风险知识召回降级兜底 / policy-to-seed 与统一评测集复测的验收单位** |
| P2 | **47/48 planted recovery、76/96 two-sided、30 次非激活仍留分母、VKMRD 0.000 不做无不确定性解读**（44307）/ **46–65% 左置版式塌缩与 2→14 簇**（44956） | **离线评测供给停滞下的不劣化结论口径 / per-category 阈值与分层宏平均背离检出 / 线上打击率 7.07% 上升与离线 P 73.76% 下滑的背离归因 / coverage churn** |

**边界**：本轮 **5 篇 T2I/T+I2I 直接相关**（83.3%，含 1 篇 T2I planner 系统 prompt、1 篇多轮指令式编辑、1 篇扩散 test-time 引导、1 篇 T2I 评测与判官审计、1 篇 T2I reward tuning 审计），但**没有一篇是输入侧 NSFW prompt 安全改写器本体**：`Prompt Sanitization / Safe Rephrasing / Intent-Preserving Rewrite / Semantic Fidelity` 语义保真改写器、**I2I 安全改写器本体 / NSFW 图审 SFT / 输入侧安全改写官方技术报告**仍**零供给**（第 **43** 周）。可迁的是**独立判据台账、唯一通道的作用域治理、逐通路因果分解、同预算引导、反向探针与等准确率留存证书**；不能迁的是把 72.4% hit-style、41.13 dB PSNR、+6.77% brightness、22.0% hidden OV、39% variety debt 或 4/5 silent-miss 直读为安全率、误杀率 / 漏过率或分层宏 F1，也不能把 44307 的判定侧独立台账当作执行侧「改写指令已生效」的证据。

"""

WATCH = r"""## 五、候选观察

同批次②/③/④通道检出、本轮未展开精读但已取数的可迁移线索（**下轮优先精读**）：

| ID | 一句话 | 关键数 | 迁移落点 |
|---|---|---|---|
| `2612.42330` | The Do-No-Harm Contract：模块独立更新如何不伤害未知下游 | 下游用户各自导出 proper scoring rule、损失拆 calibration + refinement；精确要求是 Blackwell dominance，改为**可自查的更强条件** | **版本迁移回归门禁 / protocol versioning / 分层不劣化验收 / 阈值陈旧检出** |
| `2612.42782` | Cyrene：上下文压缩后规则仍被违反 | compaction 后 agent 少关注摘要里的规则、更易过早调工具；**ARCBench-100K 1.0% violation / 100% rule retention**，六模型 | **多轮上下文替换 / 规则外部化与强制执行 / 改写 delivery & adherence / 作用域边界** |
| `2612.41533` | Refusal Erosion：各自安全的 LoRA 合并后变不安全 | **55 adapters / 1,485 合并对**；5 个 adapter 参与 **88.7%** colluding pairs；**570 对**双拒合并不变坏；单次前向 AUROC **0.889** | **组合层生效指标（部件合格 ≠ 链路生效）/ release-time gate / 配置漂移探针** |
| `2612.43355` | Ignore Previous Scores：ASR 是测量系统而非真值 | **10,800 generations**；测量误差占 **77%（jailbreak）/ 81%（prompt injection）**，行业限 30%；同答复四判官 ASR **18%~61%**；一次 rewording 使 **50%→0%** | **跨语言 ASR 漂移 / per-language 校准体检 / 人审尺度—模型判定一致性 / 评测集构成可比性** |
| `2612.44887` | Safety Doesn't Translate：VLM 机器人的跨语言安全退化 | **321 条**有害指令 / 7 类 / **12 种语言** / 3 资源档 / 10 VLM；有害 action plan **7%→12%**，言语拒答与有害计划配对约 1% | **跨语言/中英混合鲁棒性 / 中性 Prompt 语义取向漂移 / 言语判定与执行侧生效错位** |
| `2612.42901` | BATCON / BindBench：不擦除概念而绑定属性 | "car→red" 后任意描述都出红车；**保持其他概念不变**，held-out prompts 验泛化；与 concept erasure 互补 | **权重侧 Concept Erasure 互补与失效边界 / 风险锚点外科替换 / 策略热更新** |
| `2612.42317` | Certified Edits：per-class 序贯赌博检验的编辑验收 | generator 从 caption 写编辑指令并命名要保留的类；**UrbanCars 预注册**，无 shortcut 先验仍把 background 排第一；CelebA / MetaShift 只打平 | **分层达标判据与推全门禁 / per-category 阈值 / BBOX 识别-only 验收** |
| `2612.43233` | Rank-Bench / MarginRM（**ICLR 2027**） | **902 rankings / 6,236 图 / 11 诊断维度**；pairwise accuracy 相近不代表集合排序一致；61.07% vs 54.47%，τ_b 0.519 vs 0.487 | **图审双模型 AB / 判定对象分账 / 聚合-分层背离 / ordinal calibration** |

**④ 兜底 3 次（非论文精读，仅登记线索）**：① **腾讯云《Hy 生图调用指南》**——Hy-Image-3.0 支持 **prompt 自动改写且改写约耗时 11 秒**、提示词上限 **8192 字符**；Hy-Image-3.5 `tasktype` 明确区分 `text2image` / `image2image`（**带参考图须显式传 image2image**）、`messages` 多轮会话、开启 `skipllm` 时 `generationmode` 必填 ⇒ 是「统一生成-编辑模型下同一改写 Prompt 作用于两条通路」「超长 Prompt」「多轮上下文」「serving 配置指纹」的**官方工业侧证据**；② **ICLR 2027 接收登记**——Selectstar + Hanyang《Safety Guards Judge Harmfulness, Not Policy Violation》提出 **Policy-Gated Harmfulness Routing**（无需额外训练、少量数据校准；LlamaGuard 3-8B **19.0%→64.3%**、gpt-oss-safeguard **21.1%→67.7%**）与吉大《The Decision Value of Imperfect Provenance: A Minimax Characterization for Shadow Evaluation》《SEFIR》（Qwen3-VL-8B 七基准 macro-F1 **90.02%** vs SafeGRPO 67.20%）⇒ 分别对应策略可配置护栏、线上-旁路配对口径与分层宏平均；③ **厂商模型卡与开源复现**（MOSAIC 代码、PolarityVQA 项目页、FLUX.2 [klein] 4B / OmniGen2 / Hunyuan-Image-3.5-Preview 主干）。**输入侧安全改写官方技术报告仍零供给**。

**下轮 WATCH**：`2612.42330` / `2612.42782` / `2612.41533` / `2612.43355` / `2612.44887` / `2612.42901` / `2612.42317` / `2612.43233` / `2612.41276` Audit Starvation / `2612.40396` Typed-Effect Metamorphic Testing / `2612.40066` MARS / `2612.40053` Iris / `2612.35721` Not All Safety Failures Are Alike / `2612.43005` Who Guards the Guardrail / `2612.44404` Do Language Models Reassess Safety When the Task Changes / `2612.42348` Guidance Does Not Extrapolate / `2612.41747` 后续 StePO 公开复现仓库 / `2612.37479` Nonmonotone Scaling of Best-of-N / `2612.37000` The Reliability Horizon / `2612.34106` Trust but Verify / `2612.34309` BEACON。

---

## 六、检索与质量记录

**本轮脚本链**：`grab_1230.py`（listing + abstracts，零重复请求）→ `funnel_1230.py`（56/28 路本地复现）→ `verify_inst_1230.py`（14/14 HTTP 200 + PDF 首页 pypdf 全文）→ `gen_reads_1230.py`（六篇 6 模块）→ `sync_1230.py`（门面）→ `verify_1230.py`（门禁）。

### 6.1 供给侧与累计口径台账

| 项 | 本轮 |
|---|---|
| 窗口 | 12-23 → 12-30；十分类 cs.AI **1229** / cs.LG **1163** / cs.CV **926** / cs.CL **610** / cs.RO **477** / cs.CR **259** / cs.HC **147** / cs.SE **137** / eess.IV **51** / cs.MM **20** |
| 全批池 | **3591**（带摘要 **1715** / 未收录 **3573** / CAND **2525** / **12-29 新批次候选 1031**） |
| 增量 | **12-29 公告批次 1457 篇**（12-23 777 / 12-24 713 / 12-25 644 / 12-29 1457），12-26~12-28 无公告；复用 1872 条摘要缓存回填 **1032**、仅新抓 **683**（并发 4），零重复请求 |
| 通道 | **56 路**主题词 + **28 路**形态词本地正则复现；`t25` 332 / `t31` 167 / `f13` 162 / `f1` 157 / `t49` 151 / `t29` 141 / `t15` 116 / `t46` 44 |
| 严格主线 | `t2_prompt_rewrite` **0** ⇒ 空窗第 **43** 周；`t3_i2i_edit_safety` **0** / `t39` **0** / `f27` **0** / `f28` **0** / `t53` 5 / `t54` 5 / `t55` 6 / `t56` 3 ⇒ **不做第三遍同义词硬凑**，由同批次全量扫描与形态词通道捡出全部主线供给 |
| ④ 兜底 | **3 次**：腾讯云 Hy-Image 生图调用指南（prompt 自动改写约 11 s / 8192 字符 / `text2image` 与 `image2image` / `skipllm`）、ICLR 2027 接收登记（Selectstar + Hanyang 策略门控、吉大影子评估与 SEFIR、Rank-Bench/MarginRM）、厂商模型卡与开源复现；**输入侧安全改写官方技术报告仍零供给** |
| 机构核验 | **14/14 HTTP 200**；HTML affiliation 全空 → PDF 首页 pypdf 回退**第 39 次连续生效**；正选含工业界 2 篇（**Tencent** 2612.41747、**Infosys** 2612.44307） |
| 累计 | **502** 篇（T2T **176** / T2I **286** / Agentic 40）；selected_papers **276**；benchmark **125 / 72**；Landscape **v3.47 + 热点五十九**；12 月日报 **24** 篇；`missing_dates` 保留 11-11→11-22 共 12 天 |

"""

F62_EXTRA = r"""
**本轮落点（第二十六层）**：① 独立判据台账 → 组合层生效指标 / 多入口送审事件覆盖 / **版本迁移回归门禁与 deepops 定时打标** / v1 pilot 式口径失真撤回（44307）；② 逐通路因果分解 → `u*/b/λ/η` 三分与 off-trajectory 反例给「**生成模型内生风险**」与「**改写指令未生效**」两类归因的物理分账（43195），StePO 的「唯一通道 / 收窄规则作用域 / `CDR` 三列硬约束」给执行侧作用域证书（41747）；③ 等准确率留存证书 → `Cov_k`/`Debt_k` 与 `β_eff→0` 给 RL 增益纯度（44956），expected-NO 反向探针与 ACCEPT/FLAG/DEFER 给图审判定对象与分级处置（43493）；④ 三种作用位置（输入侧热更新改写、权重侧 Concept Erasure、生成过程/出图侧干预）互补而非替代，42610 的同 NFE 引导与 44956 的 1× compute 采样设置混合均**不改输入改写器**。

"""

TAIL = r"""### 6.3 收录与门面

- 精读 6 篇：`categories/t2i/papers/2612.41747_*.md`、`2612.43195_*.md`、`2612.42610_*.md`、`2612.43493_*.md`、`2612.44956_*.md`；`categories/t2t/papers/2612.44307_*.md`。六篇均含完整 6 模块、arXiv 链接、机构核验与复现指南，ID 已用磁盘 papers 目录 + `selected_papers.json` 去重（DUP 检查 `[]`）。
- 门面同步：`selected_papers.json` 270→**276**、`_meta.json`（**502** / v3.47 / 276 / benchmark 125·72 / month_count 24）、`README.md`（徽章 502 / 今日区块 / 洞察表 / 索引 6 篇）、`insights/t2i-survey.md`（286）、`insights/t2t-survey.md`（176）、两份 benchmark README、`insights/AI_Security_Landscape_2026.md`（**v3.47 + 热点五十九**）。
- 框架演进：A1 三十二栏→**三十三栏**、A2 第三十二臂→**第三十三臂**、A4 三十六栏→**三十七栏**、C1 第三十三维度→**第三十四维度**、D5 第三十二条→**第三十三条**、**五层通路**边界**第三十八轮**；D5 补 I2I **0/0%** **第四十五**种归因（独立判据台账可证明「每层成功但义务未满足」，然而 T2I planner 的唯一通道规则优先级、多轮编辑的文本/参考注意力两跳泄漏与 serving 配置仍决定执行侧 ⇒ 组合层生效证书须由「独立判据台账 + 逐通路因果分解 + 等准确率留存证书」共同签字）；误杀口径新增**第四十六、第四十七类污染**（正向探针全过 / pass@k 不降被记为判定集合完整或策略变强 / 优化器自预测、本地成功断言或执行率上升被记为端上策略已生效）。
- **两类归因继续分列**：**生成模型内生风险** 2,700+ 条与 **改写指令未生效**的链路问题（93%+ vs 45% / 47.41%）**不得互相抵账**，unverified 第三类继续单列；**链路修复优先于重写改写器、输入改写优化预算继续冻结**、坚持先归因不定排期、先做 Case 排查。

### 6.4 质量校验

`verify_1230.py` 全项通过（磁盘 `papers/*.md` 精确计数 == 各门面声明值；六模块精读、主日报固定板块、固定口径关键词覆盖、`sync_1230.py` 幂等复跑、旧仓库死链与凭据明文扫描）。提交前按 `git add -A && git commit -m "2026-12-30: 6 papers (T2I 5 / T2T 1) - ..."` 提交，再由 `bash scripts/sync_remotes.sh` 同步 origin/main（GitHub：Hongqiong12/ai-security-daily）与 gongfeng/master（工蜂快照同步）；工蜂侧内容一致时输出 SKIP 属正常，若某一远端失败则在当日记忆文件记一行「XX 推送失败，待补推」，任务整体仍判定成功。
"""

out = HEAD + B + C + D + WATCH + F62 + F62_EXTRA + TAIL
open(OUT, "w", encoding="utf-8").write(out)
print("WROTE", OUT, len(out))
