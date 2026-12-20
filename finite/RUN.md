# 复现与证据

从实验仓库根目录执行，保留 Git 历史。环境沿用根目录的 uv.lock、Python 3.11、Linux x86-64-v3、GNU Make、GCC/OpenMP 和 /usr/bin/time。六个 CPU 线程，BLAS 单线程，关闭浮点乘加收缩。下列第一组命令只用版本库文件，验证承诺、表和数学恒等式，运行独立小算例并重画图。

~~~sh
uv sync --frozen
make verify
make -f finite/Makefile verify-finite paired-test
make -f finite/extra.mk diagrams
~~~

## 确认批次

~~~sh
make -f finite/Makefile confirm
make -f finite/extra.mk compare-finite
~~~

可用以下命令替换第一步进行脱离终端的批处理。两个入口共用目录，单次运行选其一。

~~~sh
mkdir -p .local
tmux -S "$PWD/.local/finite.sock" new-session -d -s paired -c "$PWD" 'bash finite/batch.sh'
cat runs/finite/latest.json
cat runs/finite/exit-code
~~~

核对最新一次的 status 和 stage 均为 complete，exit 为 0。程序先核对提交和文件指纹，重编原内核与新内核，执行测试、重新计算预测，最后按冻结表生成和汇总。旧校准表在 finite/frozen，复算确认部分无需旧逐源文件。仅复算预测可用 make -f finite/Makefile forecast。

[驱动](src/driver.py)沿用 [src/run.py](../src/run.py) 的尝试日志、20 秒心跳、GNU time、临时文件、逐组恢复与末尾统一评分。状态在 runs/finite 下，各 attempt-* 目录保留失败和未完成文件。先排查对应日志，修正技术故障后重跑 confirm。只在二进制、配置与内容摘要都相同时跳过一组，其他情况保留旧文件后用相同键从第一个源重算。程序不拼接残块。新实现的算术或平台差异可能影响末位与个别阈值判断。compare-finite 是同平台严格重放检查。

### 保存格式

runs/finite/raw/00.f64 至 09.f64 均为小端 float64，按表中 n 行、每行 36 列以 C 顺序读。每行一个独立源。按零起点切片读取。

| 列 | 内容 |
|---|---|
| 0–11 | 逐步重抽 X、Y、关闭第四训练残差的 X，各四维 |
| 12–23 | 同一顺序的两步复用臂 |
| 24–26、27–29 | 两个大步 X 各自相对 Y 的第 2 至 4 轴可预测控制和 |
| 30、31 | 大步第四码非零次数，及步前第四轴绝对值不超过 h/2 的次数 |
| 32–35 | 块首同样的小值次数、第一微步非零次数、第二微步非零次数、两次同一非零码次数 |

每级独立终读均解析积分。大步每个控制增量是预抽签终点投影的平滑符号乘该轴传播后的中心化创新，在 X 与 Y 间相减。平滑由剩余直接噪声的标准差给出，查表近似 erf，零连接第四轴控制为零。独立重抽使控制均值为零。复用臂借用对应大步控制。配对的复用差恰好消掉它。见 [原实现](../src/sim.cpp) 与 [配对内核](src/paired.cpp)。每格首源用独立 Python 流、长精度 ceiling 和谱分解重放。小算例也和未修改的源内核逐位核对。

## 表的单位

- [日程](frozen/jobs.csv)中 m 是每单位时长的块数，N 是块数。旧资料的 m=N。[积分](frozen/integrals.csv)保存未乘半因子的绝对矩系数。[预测](frozen/predictions.csv)和[评分](results/score.csv)使用损失除以 h 的单位。
- [配对表](results/paired.csv)逐格九行。off 表示第四输入精确，channel 是通常减精确，reuse 是同 h 的块减大步，interaction 是通常复用差减去关闭通道的复用差。Xi 是调整后的总损失差。raw、raw23、raw4 给未减控制的同一目标。poly 是非对角项，tail 是局部单元以外的差额（含浮点相消）。后缀 lo、hi 是逐源均值的点态 95% 区间，sd 是逐源标准差。
- [缺口表](results/accounting.csv)把超出论文首项的部分拆为原 D23、第四折点干预差 change 及 remaining。total_shift 记录真实总干预差。份额区间条件于冻结的首项。[事件表](results/events.csv)中 no_fire 和 zero4 是源比例，small 是按源计算的步数比例再平均，fires、first、second、double 和 single_first 是每源次数。
- [评分](results/score.csv)的 lo、hi 是按 family 列调整的同时区间，band 判定另加 numerical。gain 为基线绝对误差减模型绝对误差。gain_lo_old 额外扣除同档旧锚点的不确定度。汇总表中 finest=1 限两时长最细网格，0 包含全部网格，precision 只统计 B 对 cal_U 的达标格数。
- [旧表](frozen/history.csv)以原块长 h 为分母，包括 fine 和 gamma，故将 fine 与其自身步长系数比较要乘二。fraction 是有符号点比，小分母时直接使用 miss 和各加项。旧 switch 表 Xi 是关闭输入前后的总变化，D4 是第四折点变化，off_total 是关闭后的总差。它和新表都按源保留干预的相关性。

## 后续探索的复现

仅核对随版本发布的探索表和插图可运行 `make -f finite/extra.mk verify-extra`。所有图都读版本化的汇总表，重画到 runs/finite-figures。原始二进制与日志均留在 runs，不进入 Git。

若从新克隆开始，以下两条用旧流程生成旧签上的终态。已有完整 runs/formal 与 runs/channel 的工作区直接复用。旧流程的数据和网络需求见[根目录说明](../docs/RUN.md)。

~~~sh
make formal
make channel
~~~

确认批次结束后，运行下列命令重建旧校准表、回归方差核算、短链有理枚举、同源传输诊断、计数模型、弱连接回看和干预二阶矩，并与版本化表比较。

~~~sh
make -f finite/extra.mk followup
make -f finite/extra.mk verify-extra diagrams
~~~

探索表的再生成位置是 runs/finite-extra，旧校准表在 runs/finite-dev。可单独用 regression、transmission、tiny、counts、weak、diagnostics 目标。regression 依赖旧回归终态，transmission、counts 和 diagnostics 依赖完整确认批次。旧结果缺失时，大步系数与确认评分仍能靠版本化的历史校准重建。各诊断的公式和列名对应关系见[后续报告](EXPLORATION.md)。所有阶段在本机 CPU 上运行。

## 时间与来源

2026-12-20，UTC+8。本研究由 OpenAI Codex 在用户指定范围内独立实施，包括读稿、推导、编码、CPU 计算、分析与写作。历史证据沿用[旧说明](../docs/RECORD.md)，论文与复核文件均只读。[来源指纹](sources.sha256)前五行对应 submission-final-6-0c9dbc708a05 快照的 manuscript/sections，最后两行对应 PocketRL-Research 的 review-rounding-visibility-experiments 目录。预报程序独立实现，没有调用外部复核脚本。

| 时序 | 本地记录 |
|---|---|
| 起始版本 | `5a1d4b57c63a88984b366a1ab89ae29ff0fe201d` |
| 21 时 36 分 37 秒签名固定计划、预测与评分 | `ce9bf77eb1581d3d154fbd75c7b3465e0782abc8` |
| 21 时 36 分 38 秒启动，原始程序自检、预测再算后生成十组 | 单次完整批次，六线程，12,180,258,816 个源块，约 1304 CPU 秒 |
| 21 时 40 分 59 秒签名封存 | `c9f16dd11c82bd117271de482457087c01f2c120` |
| 封存后 | 重跑 confirm，十组逐一验证复用，自动评分与签名表一致。followup 全部重新生成后对表通过 |

签名采用仓库配置的 SSH 密钥，记录本地版本先后。机器日历与进程计时分别记录，Git 没有外部授时。没有向远程推送。复核提交顺序可运行

~~~sh
git log --reverse --format='%h %cI %s' 5a1d4b57..HEAD -- finite
git diff --exit-code 5a1d4b57..HEAD -- . ':(exclude)finite'
~~~
