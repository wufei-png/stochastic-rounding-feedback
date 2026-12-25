# 哪些误差能揭示随机舍入中的状态反馈？

[**下载 48 页英文作者稿**](https://github.com/wufei-png/stochastic-rounding-feedback/releases/download/v1.1.2/Which-Errors-Reveal-State-Feedback-in-Stochastic-Rounding.pdf) · [在线阅读](paper/v7/Which-Errors-Reveal-State-Feedback-in-Stochastic-Rounding.pdf) · [稿源与排版](paper/README.md) · [图表和证据](evidence/index.md#figures-and-tables) · [复现指南](reproduce/README.md) · [English](README.md)

**[Fei Wu](https://orcid.org/0009-0008-1508-7635) · 上海交通大学，中国 · 第七版作者稿**。[复现包 v1.1.2](https://doi.org/10.5281/zenodo.25635206) · [权利与数据说明](evidence/data.md#scope-of-the-release)

**2026 年 12 月 26 日发布 [v1.1.2](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.1.2)。** 本版按实际科研支持更新署名，并在第 47 页感谢上海交通大学课题组的讨论和计算资源支持。12 月 25 日的署名说明已由本版取代。数学结论、实验、资助与利益冲突声明、AI 披露和页数均未改变。[版本与校验值](paper/README.md#identify-the-version)

## 先看四步

训练时每两步共用一组随机阈值，比每步重抽多付出多少损失？X 在自己的当前状态上计算舍入残差。简化模型 Y 沿更新前的无噪声离散轨道取残差，漂移项仍用自己的状态。固定四次更新的步长为 1/16，保留训练历史，只改变最后怎样读出状态。

| 末次读法 | X 的复用代价 | Y 的复用代价 | 预测误差 Γ，按 X 减 Y |
|---|---:|---:|---:|
| 直接读取储存态 | +0.002149 | +0.002121 | +0.000028 |
| 用独立新签再舍入 | +0.003663 | +0.004666 | −0.001004 |

复用代价始终为正。Y 从低估变成了高估。用 Python 3.10 以上运行 `python3 examples/four_steps.py`，看两组输出中的 **B − F**。另一个比较 **B − L** 把基线改成两次独立大步，保持抽签间隔相同。精确枚举见[第 5–6 页和表 1](paper/v7/manuscript/sections/model.tex)。

## 带着三个问题看图

| 位置 | 图回答的问题 | 需要保留的限制 |
|---|---|---|
| [图 1，第 16 页](paper/v7/manuscript/figures/geometry.pdf) | 同签路径能看见的差异，换一种耦合或换成损失还能看见多少？ | 固定二次模型、有限正极限时长、以训练目标评价时，三个观测量在 $h^{3/4}$ 阶系数可能非零的最低维数依次为 1、3、4。图中有限步法向距离给出联合运输下界。 |
| [图 2，第 31 页](paper/v7/manuscript/figures/weak-link.pdf) | 微弱输入下，渐近首项在有限网格上够准吗？ | 24 个配置中首项都低估了独立大步损失差和复用代价误差。离散实验只到 $c=4$。 |
| [图 3，第 39 页](paper/v7/manuscript/figures/validation.pdf) | 同签均方根误差预测准确，能否据此判断复用代价？ | 图示第二轮 27 个配置。两轮共 45 个回归配置、33 种不同大步设置，离散 Y 的 RMS 预测通过 5% 标准。混合损失预测未通过主要比较。 |

**摘要中的例子见图 2(a)。** 每步重抽阈值，固定 65,536 步，将 $c$ 从 0 提至 1，独立大步的损失差估计值下降 57.67%，与首项预测的比值却从 1.69 升到 13.6。图 2(b) 对应复用代价的预测误差。表格命令也核对这组摘要数字。

[表 2–4](paper/v7/manuscript/sections/validation.tex)依次在第 37、38、40 页。小容差下有 4 个区间跨界，局部法判对另 23 个，但只有 6 个区间完全落入预测值的 20% 幅度带。第 41 页红酒例的 0.001 是事后选择的额外损失预算，预设容差约束的是预测误差。见[研究脉络](RESEARCH.md)、[初批实验中文记录](docs/CHINESE.md)、[有限步修正](finite/README.md)和[两轮验证](validation/README.md)。

## 从空目录复核

```bash
git clone --branch v1.1.2 https://github.com/wufei-png/stochastic-rounding-feedback.git
cd stochastic-rounding-feedback
git -c gpg.ssh.allowedSignersFile="$PWD/reproduce/allowed_signers" verify-tag v1.1.2 v1.1.1 v1.1.0 v1.0.0
git -c gpg.ssh.allowedSignersFile="$PWD/reproduce/allowed_signers" verify-commit HEAD
(cd paper/v7 && sha256sum -c SHA256SUMS)
python3 examples/four_steps.py
bash reproduce/run tables | cmp - evidence/numbers.txt
uv sync --frozen --python 3.11.14
bash reproduce/run paper-figures
bash reproduce/run papers
```

- 表格检查只需标准 Python 和常用命令行工具。三图重绘需要完整 Git 克隆，脚本从签名标签 [v1.0.0](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.0.0) 读取原表。下载的源码压缩包不含 Git 对象，可另取 Release 中带四个签名标签的 Git 包。
- 编译只用随附的三张矢量图。另需 TeX Live 和 Poppler。脚本单独从 APT 官方取得两件排版文件，也可指定 `APT_ZIP`。重建检查 48 页的文本及渲染。核对原件请使用下载文件的 SHA-256，编译时间会影响字节。
- `bash reproduce/run figures` 同时核对原研究的八张 PNG 和旧版图 1。旧图 1 与新版图 3 共用第二轮数据，版式不同。第 47 页指向产生这些数据的 v1.0.0，原 42 页稿和历史结果仍保留在那里。
- `bash reproduce/run check` 核对保存的证据，`bash reproduce/run full` 从数据入口重放四批计算。见[依赖与步骤](reproduce/README.md)和[核验范围](evidence/acceptance.md)。[v1.1.2 收据](https://github.com/wufei-png/stochastic-rounding-feedback/releases/download/v1.1.2/reproduction.json)记录冻结稿复验。四批数值实验沿用[前次重放收据](https://github.com/wufei-png/stochastic-rounding-feedback/releases/download/v1.1.0/reproduction.json)，本次没有重跑模拟或增加样本。

v1.1.2 的 48 页作者稿（609,251 字节）`Which-Errors-Reveal-State-Feedback-in-Stochastic-Rounding.pdf` 的 SHA-256 为 `faac6558b4e53caecb7843bf6ccdc56889651ec354f3aafd14c1dac089c35018`。

引用[论文](https://github.com/wufei-png/stochastic-rounding-feedback/blob/v1.1.2/paper/v7/Which-Errors-Reveal-State-Feedback-in-Stochastic-Rounding.pdf)请注明 Fei Wu、英文题名和第七稿 v1.1.2。[复现软件 v1.1.2](https://doi.org/10.5281/zenodo.25635206) 单独引用，该 DOI 仅标识软件归档。[BibTeX](CITATION.bib) · [CFF](CITATION.cff) · [作者的 AI 使用说明](paper/v7/manuscript/sections/ai-note.tex)
