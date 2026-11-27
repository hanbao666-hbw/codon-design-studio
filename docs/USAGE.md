# 使用说明

本文档覆盖安装、命令行、Python API、Web 界面、REST 接口、约束语义与常见问题。

## 1. 安装

```bash
# 算法内核 + 命令行（必需）
pip install -e .

# 开发依赖（测试、对比实验）
pip install -e ".[dev]"

# Web 后端依赖
pip install -r server/requirements.txt

# 前端依赖
cd web && npm install
```

要求 Python ≥ 3.10、Node ≥ 18。若在国内网络下安装缓慢，可加
`-i https://pypi.tuna.tsinghua.edu.cn/simple`。

## 2. 命令行

安装后提供 `codonopt` 命令；未安装时可以用 `python -m codonopt.cli` 等价调用。

### 2.1 `codonopt hosts`

列出随包分发的宿主及其 key。

```bash
$ codonopt hosts
ecoli_k12      Escherichia coli K-12
ecoli_b        Escherichia coli B
s_cerevisiae   Saccharomyces cerevisiae
h_sapiens      Homo sapiens
```

### 2.2 `codonopt cai`

计算密码子适应指数（Sharp & Li, 1987）。只统计多密码子氨基酸，终止密码子与 M/W 不计入。

```bash
codonopt cai --host ecoli_k12 --seq ATGGCTGAA
```

### 2.3 `codonopt design`

在约束下求解 CDS。

| 参数 | 默认值 | 说明 |
|---|---|---|
| `--protein` | 必填 | 单字母氨基酸序列，可带末尾 `*` |
| `--host` | `ecoli_k12` | 宿主 key |
| `--gc-min` / `--gc-max` | 0.40 / 0.60 | 全局 GC 区间 |
| `--window` | 60 | 滑窗长度（nt） |
| `--window-min` / `--window-max` | 0.30 / 0.70 | 滑窗 GC 区间 |
| `--max-run` | 5 | 同聚物最大连续长度 |
| `--no-gc` | 关 | 关闭全局 GC 约束 |
| `--no-window` | 关 | 关闭滑窗 GC 约束（短序列建议） |
| `--no-restriction` | 关 | 关闭酶切位点规避 |
| `--no-stop` | 关 | 不追加终止密码子 |
| `--seed` | 0 | 随机种子，相同种子结果位级一致 |
| `--iterations` | 4000 | 退火迭代上限 |
| `--format` | `json` | `json` / `fasta` / `genbank` |
| `--out` | 无 | 输出文件路径；不填则打印到标准输出 |

示例：

```bash
codonopt design --host ecoli_k12 --protein MKTAYIAKQR --format fasta
codonopt design --host h_sapiens --protein MKTAY --gc-min 0.45 --gc-max 0.55 --out gene.gb --format genbank
```

退出码：

| 码 | 含义 |
|---|---|
| 0 | 成功且全部约束满足 |
| 1 | 输入非法（残基、碱基、未知宿主） |
| 2 | 设计完成但仍有违规（JSON 的 `violations` 非空） |
| 3 | 在给定模式约束下不可行 |

### 2.4 `codonopt validate`

校验一条已有序列是否满足约束与翻译一致性，输出 JSON 报告。

```bash
codonopt validate --host ecoli_k12 --nt ATGGCTGAA --protein MKA
```

### 2.5 重新生成密码子表

```bash
python scripts/fetch_codon_tables.py
```

从 Kazusa 数据库拉取四个宿主的频率表，写入 `codonopt/data/codon_usage/`。

## 3. Python API

### 3.1 一行调用

```python
from codonopt import design

result = design(
    protein="MKTAYIAKQRQISFVKSHFSRQ",
    host="ecoli_k12",
    seed=42,
)
print(result.cai, result.gc, result.feasible, len(result.violations))
print(result.nt)
```

`DesignResult` 字段：`nt`、`protein`、`host`、`cai`、`gc`、`feasible`、`violations`、
`score`、`iterations`、`report`；`as_dict()` 可直接序列化为 JSON。

### 3.2 自定义约束

```python
from codonopt import GlobalGC, WindowGC, Homopolymer, restriction_sites, design

constraints = [
    GlobalGC(0.45, 0.52),
    WindowGC(window=45, low=0.35, high=0.65),
    Homopolymer(4),
    restriction_sites(["EcoRI", "BamHI", "XhoI"]),   # 只避开三种酶
]
result = design("MKTAYIAKQR", constraints=constraints, seed=7)
```

### 3.3 校验与指标

```python
from codonopt import cai, validate_design, load_host

host = load_host("ecoli_k12")
print(cai("ATGGCTGAA", host))
report = validate_design("ATGGCTGAATAA", "MKA", host, constraints)
print(report.ok, report.as_dict())
```

### 3.4 单独使用精确 DP

```python
from codonopt.automaton import AhoCorasick
from codonopt.solvers.dp import solve

automaton = AhoCorasick(["GAATTC", "GGATCC", "AAAAA"])
codons = solve("MKTAY", load_host("ecoli_k12"), automaton)
```

## 4. Web 界面

```bash
cd web && npm run build && cd ..
python -m server          # http://127.0.0.1:5050
```

操作流程：

1. 在左侧粘贴蛋白序列，或点「载入示例」。
2. 选择宿主，调整全局 GC、滑窗 GC、同聚物上限。
3. 点「开始设计」。求解在 0.1 秒量级完成。
4. 右侧查看 CAI / GC / 长度 / 状态四张指标卡与 GC 滑窗曲线。
5. 序列区按密码子相对适应度着色：绿色（≥0.9）、橙色（0.55–0.9）、红色（<0.55）。
6. 复制或下载 FASTA。
7. 页面下方「最近设计」可回看历史结果（存于 SQLite）。

前端开发模式：

```bash
python -m server          # 终端 1
cd web && npm run dev     # 终端 2，http://127.0.0.1:5173
```

Vite 会把 `/api` 代理到 5050，无需额外配置 CORS。

## 5. REST 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | 健康检查 |
| GET | `/api/hosts` | 宿主列表，含每个密码子的相对适应度 |
| POST | `/api/design` | 提交设计任务 |
| POST | `/api/validate` | 校验已有序列 |
| GET | `/api/history?limit=20` | 历史记录 |
| GET | `/api/history/{id}` | 单条历史详情 |

请求示例：

```bash
curl -X POST http://127.0.0.1:5050/api/design \
  -H "Content-Type: application/json" \
  -d '{"protein":"MKTAYIAKQR","host":"ecoli_k12","gc_min":0.4,"gc_max":0.6}'
```

响应字段与 `DesignResult.as_dict()` 一致，另含 `id` 与回显的 `params`。

错误约定：`400` 输入非法（`kind: invalid_input`）、`409` 约束不可行（`kind: infeasible`）、`404` 记录不存在。

## 6. 约束语义与调参建议

- **全局 GC**：整条 CDS 的 GC 比例。重组表达常设 40–60%。
- **滑窗 GC**：逐位（步长 1 nt）滑动的窗口 GC，防止局部 GC 突变影响转录/翻译。短序列（< 窗口长度）不会检测。
- **同聚物**：连续相同碱基长度上限，默认 5，用于降低合成难度与滑动错配风险。
- **酶切位点**：默认覆盖 30 种常用 II 型酶，可通过 Python API 自定义子集。
- **内部 SD 序列**：*E. coli* 内部核糖体结合位点类似序列，默认关闭以免过度约束短序列，需要时用 `internal_sd_sites()` 显式加入。

遇到 `InfeasibleError` 或可行率不理想时，按以下顺序放宽：

1. 放宽滑窗区间（`--window-min` / `--window-max`）；
2. 放宽全局 GC（`--gc-min` / `--gc-max`）；
3. 减少禁用酶切位点（Python API 传入自定义酶列表）；
4. 提高同聚物上限（`--max-run`）；
5. 短序列直接 `--no-window`。

注意：约束越紧，CAI 代价越大。若目标是高表达，建议全局 GC 保留 40–60%，滑窗放宽到 25–75%。

## 7. 常见问题

**Q：`ImportError: DLL load failed while importing _multiarray_umath`**
用户级 site-packages 中存在损坏的 numpy，遮蔽了可用的安装。运行对比实验时加 `-s`：
`python -s bench/run_benchmark.py`。这只影响依赖 numpy 的 DNA Chisel，不影响本工具。

**Q：5050 端口被占用**
修改 `server/__main__.py` 与 `server/app.py` 末尾的端口，并同步修改 `web/vite.config.js` 的代理目标。

**Q：结果每次不一样**
传入相同的 `--seed`（Web 端为「随机种子」）即可位级复现。

**Q：设计的序列 CAI 很高但约束没满足**
检查退出码是否为 2，并查看 `violations` 字段。CAI 上界（逐位取最高频）通常会违反约束，不能直接使用。

**Q：能不能预测表达量**
不能。本工具只解决序列层面的工程约束满足。CAI 高不等于产量高，相关证据见 Cambray et al. (2018) 与 Boël et al. (2016)。

**Q：长序列很慢**
当前为纯 Python 实现，复杂度对长度线性。300 残基约 0.1 秒，3000 残基约数秒。可先降低 `--iterations`。
