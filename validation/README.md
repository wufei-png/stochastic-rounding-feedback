# 第七稿的有限步检验

这部分从本库 3d536e4 出发，2026-12-21 在本机 CPU 完成。研究问题是能否在没有离散终态时判断误差。共同阈值下的均方、两条边缘律的距离、独立末读训练损失的差、固定微步长的复用代价之差是不同对象。下文仅对前者和两个损失问题评分。未估计高维最优运输。OpenAI Codex 参与重推、审查、选例、代码实现、执行、分析和稿件修订。此目录属于本地研究材料。

## 从哪个量开始

- [独立重算](audit.py)和[结果](audit.txt)按格点平方插值评估旧原始记录，比较 24 格三方案及 10 格两方案。另以有理数验证两步反例。[短链](short.py)和[精确值](short.txt)给表 1，直接交叠同一阈值在两微步的读码区间。
- [理论](DERIVATION.md)给普通末读折点的条件方差项、任意复用次数的穿越漂移、三维反例和局部替换。一般阶 h 定理固定 Nh=τ 且每个末端格点坐标在终时收到直接噪声。四维零连接只有同刷新间隔之差可延用漂移公式。不能由此算出完整 Γ 的 h 次项。
- 每个方案 X 用真实训练状态读残差，Y 用相应 Euler 参考读残差并保留状态漂移。L 是独立大步、P 是复用块、F 是独立微步，各列是独立末读积分后 X 减 Y。论文中分别记为 ξ_L、ξ_B、ξ_F。same=P−L，change=L−F，Gamma=P−F=same+change。dx、dy 是两条链各自的复用成本。控制变量只用在重抽方案，块借 L 的控制。dx−dy 逐源等于 rawGamma，控制调整后相应的恒等式是 Gamma=same+change。旧的十格没有 F。
- [有理数穿越复核](crossing.py)固定其他坐标的码，按阈值区间递归切分。945 块、8370 个读码期望，R 取 1、2、3、4、7、13、32，五种速度符号组合均通过。多维同时穿越仍须证明中的双窗概率界。此项在两轮之后完成。
- [事后包围](ENCLOSURE.md)由同签均方恒等式和 [Goldstein 定理 2.1](https://arxiv.org/pdf/0710.3262v1) 给离散 Y 预测一个有限步误差界。[实现](enclosure.py)及[数值](enclosure.csv)仅用输入，不改原预测。标量小例精确枚举 N≤8，N=65536 时数值界已可用于 5% 判断。两批 61 格均不足以给 5% 保证。没有作向外舍入的区间算术。

## 证据次序

| 阶段 | 本库版本 | 内容 |
|---|---|---|
| 独立初判、对照后推导 | 8becadb、be680bf | 旧原始数据，反例，理论与数值方案 |
| 第一轮 | 6e8e36e → 2aa1950 → 42d25c4 → c848e8b | [规则](PLAN.md)、[预报](frozen/predictions.csv)、核及评分、[收据](results/receipt.json) |
| 修订有限步预测 | 5b747c9 | [开发诊断](v2/development.csv)、[试算](v2/pilot.txt)、[再留出规则](v2/PLAN.md) |
| 第二轮 | f7e3e36 → 4951b63 → 9e2dd28 | [预报及评分](v2/frozen/predictions.csv)、绑定批次、[收据](v2/results/receipt.json) |
| 封存后 | 215d41e、07d2b15 | 包围界、[第二轮诊断](v2/diagnosis.csv)、独立重算和重建脚本 |

均为本地 Git 提交。可查父链、签名、收据的启动版本和 UTC 时间，未向外登记时间戳。每轮 frozen 含 jobs.csv、problems.json 和 predictions.csv。验证内核只在相应预测提交之后运行。v1 的终态在 v2 规则形成之前已知。v2 的代码副本沿用 v1 的部分注释，实际配置以 second.py 及 27 行日程为准。v2/PLAN.md 开头的“各模型”指渐近、独立背景和局部三个非零预报。v1 恒零对照在小门槛只判对 5/18。

## 结果与限制

- 受控组 16 格中，独立大步 L/h 的 20% 带外 5 格，事先的 χ>1/2 警报捕获全部，另报错 6 格。只看 N<1024 捕获 3 格，误报 1 格。警报组中局部替换把 MAE 从 .01626 降至 .00520，改进下界 .00806，积分敏感性下界 .00351。未警报组下界为负。局部 Γ/h 的全组 MAE .00428，独立背景 .02375。middle、N=64 中同 h 的符号预测正确，Γ 却判错。
- 第一批自然问题 18 格，Γ 的等权 MAE 按百万分之一标准化目标计，零 468.0、漂移 314.4、独立背景 46.8、局部 56.7。局部未达到胜过独立背景的预设标准。粗档 P、L 的末态形状残差在这批相近，故第二轮只修改损失预报，用矩估计 same，局部法估计 change。
- 新三任务 27 格，零 391.2、漂移 823.5、独立 211.9、局部 77.8、矩 83.1、混合 102.0。混合相对局部节省 −24.2，区间 [−82.0,14.4]，未过双对照标准。相对独立节省 109.9 [34.8,155.3]，允许积分误差后下界 −136.8。Energy 22 号格混合预报 −210，实测 +496 [370,623]，两残差相差约 435。矩传播在 9 格截去过小于 −1e−12 的特征值，代入均值和投影可能引入偏差。
- 以 ±1e−4 分类，第一批三种非零预报同为 18/18，第二批 23 格可判，局部和矩按点预报均为 23/23。局部积分 ±3 SE 可改变其中两格。±.001 时第一批局部漏判 Power 19 号格。第二批 27 格仅 3 格超过容差。命中分类不能证明幅度准确。第二批局部的 ±20% 带内 6、带外 1、未决 20。
- 同步 RMS 只评重抽大步。连续首项在第二批 Abalone 的 4 个粗格超差，另 1 格未决。两个离散算法在 45 个自然格均通过 5%，迭代闭合未达到优于离散 Y 的标准。数值证据限于固定的 6 个回归目标、给定坐标和网格。没有估计任务总体上的成功率、样本外回归误差或计算加速比。

区间按每个组内每个量分别作 Bonferroni 95% 双侧大样本 t 区间。先逐源配对，再估计均值，RMS 变换两端。误差改善界依同一观测区间上的最小与最大绝对误差差，积分 ±3 SE 为另列的敏感性。均未涵盖近似偏差、跨目标多重性或数据抽样。全部结果见 [v1](results/score.csv)、[v2](v2/results/score.csv)、[汇总](summary.txt)。对应的 outcomes.csv 保存原量及区间，differences.csv 是逐格改进，summary.csv 是组内均值和判据，audit.csv 是每格首源长精度终态与独立谱控制复核，raw.csv 为配置、内核和逐源文件 SHA-256。

## 六个固定目标的来源

使用 UCI Machine Learning Repository 的原始压缩包，原条目标注 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。v1 用 Tüfekci 与 Kaya 的 [Combined Cycle Power Plant](https://doi.org/10.24432/C5002N)、Yeh 的 [Real Estate Valuation](https://doi.org/10.24432/C5J30W)、Cortez 等的 [Wine Quality](https://doi.org/10.24432/C56S3T)。v2 用 Nash 等的 [Abalone](https://doi.org/10.24432/C55C7W)、Quinlan 的 [Auto MPG](https://doi.org/10.24432/C5859H)、Tsanas 与 Xifara 的 [Energy Efficiency](https://doi.org/10.24432/C51307)。表、列、响应、删行、标准化和岭项见两份计划。缓存为 data/raw/v7-*.zip 与 v7b-*.zip，不入版本库。两个 problems.json 固定压缩包、成员、取列后数表散列及数值目标。仅用目标即可重新生成预测和终态。归档更新而摘要不符时输入步骤会中止，不能把新压缩包当成本次数据。

## 重建

在保留历史的本库根目录执行。原环境为 Ubuntu x86-64-v3、GCC 11.4、Python 3.11.14、uv.lock、GNU Make、GNU time、6 个 OpenMP 线程、单线程 BLAS。下列脚本只在 runs/、build/ 和缓存中写工作文件，不会重封存。

~~~sh
uv sync --frozen
bash validation/replay.sh verify
bash validation/replay.sh full
~~~

verify 只读版本化输入，复核预测承诺及表摘要，运行有理短链与穿越复核、汇总、包围和作图。full 依次做 verify、inputs、forecasts、endpoints、compare，各步也可以分别运行。inputs 若无缓存会取 UCI 公共压缩包。无网且无压缩包可略去 inputs，后三步从已封存的矩阵开始。forecasts 将重新生成的两张预报表与冻结表逐字节比较。endpoints 复用 finite/src/driver.py 的调度方式，保留 20 秒心跳、attempt-* 日志、分格临时文件和摘要。只在配置、可执行文件、内容三者匹配时复用既有逐源文件。compare 核对两组各六张结果表、两次样本形状诊断，并用 [recheck.py](recheck.py) 独立重算全部 1037 组均值和区间。GCC、标准正态实现、BLAS 或浮点求值变化可能导致逐字节重放不合。不要用 seal 脚本覆盖已记录的结果。

每格原始数据在 runs/validation/raw/ 或 runs/validation2/raw/。按零起点 id 取两位十进制文件名，每源小端 float64 共 6d+3 个，依次为大步 X,Y、块 X,Y、细步 X,Y，两个重抽差的控制、大步的可预测方差和。对应 .json 记录摘要。图由 [figure.py](figure.py) 读取第二轮封存表，在 runs/validation2/figure.pdf 生成。另可复核旧实验，先依 [旧入口](../README.md) 和 [有限步说明](../finite/RUN.md) 重建 runs/formal/raw 及 runs/finite/raw，再执行下列命令。

~~~sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python validation/audit.py | cmp - validation/audit.txt
PYTHONPATH=src:finite/extra:validation/src OPENBLAS_NUM_THREADS=1 .venv/bin/python validation/v2/moment.py | cmp - validation/v2/pilot.txt
~~~
