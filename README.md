# pyvrp VRP 求解器

这个项目使用 [pyvrp](https://pypi.org/project/pyvrp/) 求解 VRP 实例：

- **VRPLIB**：`.vrp` / `.txt`（内容为 VRPLIB）
- **Solomon VRPTW**：`.txt`（通过 `vrplib` 读取后转换为 `pyvrp.ProblemData`）

## 目录结构

- `data/`: 放你的 VRPLIB 实例文件（例如 `A-n32-k5.vrp` 或 `A-n32-k5.txt`）
- `solutions/`: 求解输出（每个实例一个 `.json`）
- `pyvrp_vrp_solver/`: 求解库代码
  - `core.py`: 结果模型与纯求解函数
  - `reader.py`: 实例读取与单文件求解入口
  - `modeling.py`: 车辆、depot、成本目标等建模逻辑
  - `discovery.py`: 实例文件发现
- `local_run.py`: 本地单实例运行入口

## 安装

建议使用虚拟环境：

```bash
cd ~/Documents/pyvrp-vrp-solver
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 运行

### CLI 方式

把实例文件放到 `data/` 后运行：

```bash
source .venv/bin/activate
python local_run.py X-n101-k25 --time-limit 10
```

查看可运行实例：

```bash
python local_run.py --list
```

如果使用 `uv`：

```bash
uv run local_run.py X-n101-k25 --time-limit 10
```

常用参数：

- `instance`: 实例文件路径，或 `data/` 下的实例名；可以省略 `.vrp` / `.txt` 后缀。除 `--list` 外必填
- `-h`, `--help`: 展示可配置参数
- `--list`: 列出 `data-dir` 下可运行的实例后退出
- `--data-dir data`: 数据目录
- `--time-limit 10`: 每个实例的时间上限（秒）
- `--seed 0`: 随机种子
- `--round-func none|round|trunc|dimacs|exact`: 读入时的可选取整/缩放
- `--display`: 打印求解过程（会更啰嗦）

输出会写到 `solutions/`，例如 `solutions/A-n32-k5.json`。

### Python Import 方式

推荐把“读文件”和“求解”分开。`solve_problem()` 是纯求解函数，只接收
`pyvrp.ProblemData` 和求解参数，不接收 `pattern`、`extensions`、输出目录等
CLI/文件系统参数。

你也可以在 Python 代码中直接调用：

```python
from pyvrp_vrp_solver import read_problem_data, solve_problem

problem = read_problem_data("data/X-n101-k25.vrp", round_func="none")
result = solve_problem(problem, time_limit_s=10.0, seed=0)

print(f"objective={result.objective}, routes={result.num_routes}")
print(f"Routes: {result.routes}")
```

如果需要按目录批量处理，可以在调用层组合文件发现、读取和求解：

```python
from pyvrp_vrp_solver import iter_instance_paths, read_problem_data, solve_problem

for path in iter_instance_paths("data", pattern="*.vrp", extensions="vrp"):
    problem = read_problem_data(path)
    result = solve_problem(problem, time_limit_s=10.0, seed=0)
    print(path.name, result.objective)
```

便利函数 `solve_instance(path, ...)` 仍然可用，但它属于读取+求解入口；
新代码优先使用 `read_problem_data()` + `solve_problem()`。

## 测试

```bash
python -m unittest discover -s tests
```

## 求解器对比

遍历 `data/` 下所有实例，分别用本地 pyvrp runner 和 `vrp-cli` 求解 100 秒。
结果写入根目录 `solver_comparison.csv`。CSV 以
`instance + solver + time_limit` 为唯一键做 upsert：已成功完成的组合会自动跳过，
失败或中断未完成的组合会在下次运行时继续求解，支持断点续跑。

```bash
uv run compare_solvers.py
```

小规模试跑：

```bash
uv run compare_solvers.py --limit 1 --time-limit 1
```

也可以单独运行本地 pyvrp runner：

```bash
uv run local_run.py C1_2_1
```

如果 `vrp-cli` 的时间参数不是 `--time-limit`，可调整：
默认 `vrp-cli` 命令等价于：

```bash
vrp-cli solve solomon data/C1_2_1.TXT --max-time=100 --max-generations=1000000
```

如果需要调整：

```bash
uv run compare_solvers.py --vrp-cli-time-flag <flag> --vrp-cli-time-style separate
```
