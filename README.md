# Codon Design Studio

面向异源表达的**约束感知密码子优化**工具：给定一条蛋白序列和目标宿主，求解满足多重工程约束、密码子适应度尽可能高的核酸序列，并对约束冲突给出可解释的诊断。

Codon Design Studio 是一个命令行优先的工具，算法内核与 Web 层解耦，可独立作为 Python 库、CLI 或 Web 服务使用。

## 核心思路：按约束类型分层求解

密码子优化难点不在"选高频密码子"，而在**同时满足一堆互相牵扯的工程约束**。本项目把这些约束分成两类，分别用不同手段处理：

| 约束类型 | 代表约束 | 求解方式 | 性质 |
|---|---|---|---|
| 局部模式约束 | 限制性酶切位点、同聚物、内部 SD 序列 | Aho-Corasick 自动机状态上的动态规划 | 在该约束子集下**可证明全局最优** |
| 全局聚合约束 | 全局 GC、滑窗 GC | 模拟退火（先可行、再最优两阶段） | 启发式，量化 CAI 代价 |

这个划分不是凑出来的：60 nt 滑窗的 GC 约束需要约 $2^{59}$ 量级状态，无法进入 DP；而局部模式约束天然对应有限自动机状态。**能精确的地方精确，不能精确的地方显式承认并量化差距**。

另外提供一个**独立校验器**：它不复用求解器任何检测代码，用最朴素的逐位扫描重新判定全部约束，用于交叉验证和给所有对比工具统一打分。

## 特性

- 四种宿主：*E. coli* K-12 / *E. coli* B / 酿酒酵母 / 人（Kazusa 密码子使用表）
- 约束：全局 GC、滑窗 GC、同聚物、30 种常用 II 型酶切位点、内部 SD 序列
- 输出：CDS、CAI、GC、逐窗口曲线、违规清单、GenBank/FASTA
- 可复现：固定随机种子位级一致
- 可解释：不可行时返回具体冲突项，并提示可放宽的约束
- Web 工作台：序列输入 → 约束配置 → 求解 → 可视化 → 导出 → 历史回看

## 快速开始

### 安装

```bash
pip install -e ".[dev]"
```

### 命令行

```bash
# 查看支持的宿主
codonopt hosts

# 计算一条 CDS 的 CAI
codonopt cai --host ecoli_k12 --seq ATGGCTGAACTGAAA

# 在约束下设计序列
codonopt design --host ecoli_k12 \
  --protein MKTAYIAKQRQISFVKSHFSRQ \
  --gc-min 0.40 --gc-max 0.60 --window 60

# 导出 GenBank
codonopt design --host ecoli_k12 --protein MKTAY --format genbank --out gene.gb
```

### Python 调用

```python
from codonopt import design

result = design(
    protein="MKTAYIAKQRQISFVKSHFSRQ",
    host="ecoli_k12",
    seed=42,
)
print(result.cai, result.gc, result.feasible)
print(result.nt)
```

### Web 界面

```bash
# 1. 构建前端（产物由 Flask 直接托管）
cd web && npm install && npm run build && cd ..

# 2. 启动服务
python -m server          # http://127.0.0.1:5050
```

开发模式：后端 `python -m server`，前端 `cd web && npm run dev`（5173 端口，自动代理 `/api` 到 5050）。

详细用法、参数说明与 REST API 示例见 [docs/USAGE.md](docs/USAGE.md)。

## 课程论文

配套课程论文《约束感知的密码子优化算法设计与系统实现》完整记录了约束分类、精确 DP、退火修复与对比实验的设计过程：

- [福州大学课程论文_密码子优化.docx](paper/福州大学课程论文_密码子优化.docx)（含封面与独创性声明）
- 论文图表与数据：[paper/make_figures.py](paper/make_figures.py)、[paper/stats.json](paper/stats.json)

## 对比实验结果

数据集：50 条 *E. coli* K-12 蛋白（UniProt reviewed，120–600 aa），同一约束集（全局 GC 40–60%、滑窗 60 nt GC 30–70%、同聚物 ≤5、30 种酶切位点），所有工具产物用同一独立校验器打分。

| 方法 | CAI | GC | 违规数 | 酶切位点 | 可行率 | 耗时 |
|---|---|---|---|---|---|---|
| 无约束上界（逐位取最高频） | 1.000 ± 0.000 | 57.6% | 44.1 | 3.8 | 0% | 0 ms |
| 精确 DP（仅模式约束） | 0.984 ± 0.007 | 57.8% | 36.5 | 0.0 | 18% | 6 ms |
| **本工具（DP + 退火）** | **0.966 ± 0.020** | 57.0% | **0.0** | **0.0** | **100%** | 141 ms |
| DNA Chisel | 0.963 ± 0.022 | 56.9% | 0.0 | 0.0 | 100% | 27 ms |

读法：

- 只追求 CAI 会直接违反工程约束——无约束上界 44 个违规、可行率 0%，说明"选高频密码子"远不是问题本身。
- 精确 DP 把酶切位点清零，但完全不看 GC，仍有 36 个窗口违规。
- 加上退火后才 100% 可行，代价是 CAI 从 0.984 降到 0.966，即 **约 1.8% 的适应度换全部约束满足**。
- 与 DNA Chisel 相比，CAI 略高（0.966 vs 0.963），但慢约 5 倍——差距主要来自 Python 纯实现与 ILP 求解器的工程差异，两者都远低于交互式使用可接受的上限。

原始数据：[bench/results/benchmark.csv](bench/results/benchmark.csv)；复现：

```bash
python -s bench/run_benchmark.py      # 需要 dnachisel；-s 见下方"已知限制"
```

## 支持的宿主

密码子使用频率取自 [Kazusa 密码子使用数据库](https://www.kazusa.or.jp/codon/)，见 `codonopt/data/codon_usage/`，可用 `scripts/fetch_codon_tables.py` 重新生成。

| key | 物种 |
|---|---|
| `ecoli_k12` | *Escherichia coli* K-12 |
| `ecoli_b` | *Escherichia coli* B |
| `s_cerevisiae` | *Saccharomyces cerevisiae* |
| `h_sapiens` | *Homo sapiens* |

## 项目结构

```
codonopt/            算法内核（零 Web 依赖，可独立 CLI）
  tables.py          密码子表与相对适应度
  automaton.py       Aho-Corasick 自动机
  constraints/       GC / 同聚物 / 酶切位点 / 内部 SD
  solvers/           精确 DP、模拟退火、设计流程编排
  validate.py        独立校验器
server/              Flask + SQLite，REST 接口
web/                 Vue 3 + Vite 工作台
bench/               基准数据抓取与对比实验
tests/               66 个用例（内核 + 接口）
```

## 开发与测试

```bash
pytest
ruff check codonopt server tests
```

## 已知限制

- **不做表达量预测**：本工具解决序列层面的工程约束满足，CAI 高不等于蛋白产量高（参见 Cambray et al., *Nat Biotechnol* 2018；Boël et al., *Nature* 2016）。
- 滑窗 GC 由启发式修复，不保证全局最优；模式约束部分才保证最优。
- 纯 Python 实现，长序列（>3000 nt）耗时线性增长。
- 本机若存在损坏的用户级 numpy，运行 DNA Chisel 对比脚本需加 `python -s` 禁用用户 site-packages。

## 数据来源与许可

- 密码子使用频率：Kazusa Codon Usage Database
- 基准蛋白：UniProt（reviewed，*E. coli* K-12）
- 代码与文档统一按 MIT 许可发布，详见 [LICENSE](LICENSE)
