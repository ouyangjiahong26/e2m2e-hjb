# e2m2e-hjb

HJB 与水平集研究工具集。本仓库承接从 e2m2e 迁出的 HJB 结构网格求解能力：ToolboxLS 水平集与 Hamilton-Jacobi 求解器内核、地月会合系与平面全星历 Hamiltonian、Python 绑定、值函数梯度查询接口、验收测试、研究脚本与研究记录（e2m2e#879，[ADR 0001](docs/adr/0001-hjb-levelset-moved-from-e2m2e.md)）。

## 包内容

- `crates/e2m2e-levelset`：ToolboxLS 1.1 移植的水平集与 HJ PDE 求解器（ACM 非商业许可，见下文“许可”）。
- `crates/e2m2e-hjb-dynamics`：原创 HJB 动力学 `PlanarDoubleIntegrator`、`Cr3bpSynodic` 与 `EphemerisPlanar`。
- `crates/e2m2e-hjb-bindings`：PyO3 扩展 `e2m2e_hjb._integrators`，暴露 `solve_hjb_py`（通用入口，动力学标识 + 参数表）与 `solve_planar_lowthrust_hjb_py`（geo-nrho 既有签名的兼容包装），以及本扩展自带的 `e2m2e-spice` 实例的内核登记与星历缓存开关（`furnish_kernel`、`unload_kernel`、`enable_ephem_cache`、`disable_ephem_cache`）。
- `src/e2m2e_hjb/`：Python 包。`e2m2e_hjb.integrators` 装载扩展并核对 ABI 版本，`e2m2e_hjb.levelset.value_function_gradient` 提供值函数网格的值与梯度查询。
- `tests/`：绑定接口约定测试、值函数梯度测试与 ABI 门禁。
- `scripts/research_hjb_srp_section.py` 与 `docs/plans/hjb-srp-section-projection.md`：平面全星历 HJB 截面投影光压研究（e2m2e 的 ADR 0081）。
- `docs/adr/`：本仓库的 ADR 与沿用的 e2m2e 决策清单。

本仓库只提供 Python 包入口，不包含 CLI、MCP、sidecar 与 catalog 适配器。

## 依赖

- e2m2e：Python 侧提供内核管理、常数与异常基类。Rust 侧的 `e2m2e-forces` 与 `e2m2e-spice` 经 `Cargo.toml` 的 git 依赖固定到提交号，不复制源码。本扩展静态链接自己的一份 `e2m2e-spice`，它的内核池与星历缓存与 `e2m2e._integrators` 里的那份互不可见：`ephemeris_planar` 求解前须经 `e2m2e_hjb.integrators.furnish_kernel` 把星历内核与闰秒内核登记进本扩展，再用 `e2m2e_hjb.integrators.enable_ephem_cache` 预采样 MOON 与 SUN 相对 EARTH 的位置并覆盖整个求解窗。e2m2e 侧的 `SPICEManager` 与 `enable_ephem_cache` 对本扩展无效。
- CSPICE 编译包与 libclang：`e2m2e-spice` 的构建链需要。`make setup` 下载 CSPICE，libclang 由 `LIBCLANG_PATH` 给出，Makefile 在 Linux 上自动探测。
- SPICE 星历内核：本仓库不分发，测试与脚本经 `SPICE_KERNEL_DIR` 取 e2m2e 仓库的 `kernels/` 目录，缺内核时相关用例跳过。

## 安装

```bash
make dev
```

`make dev` 下载 CSPICE、同步 Python 依赖（不装本项目）、以 `maturin develop` 构建安装扩展。`e2m2e` 需能从配置的包索引安装。使用本地 e2m2e 检出时，先在该仓库运行 `make dev`，再把 e2m2e 装进本仓库的 `.venv`（`uv pip install -e <e2m2e 路径>`），最后运行 `uv maturin develop --locked`。

## 使用

```python
import numpy as np

from e2m2e_hjb import solve_hjb_py

# 平面双积分器到原点小球的 HJB 求解：4 维网格，每维 9 节点。
n = 9
axes = [np.linspace(-1.0, 1.0, n, endpoint=False) + 1.0 / n for _ in range(4)]
states = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1)
terminal = (np.linalg.norm(states, axis=-1) - 0.2).ravel().tolist()
raw = solve_hjb_py(
    terminal,
    [-1.0] * 4,
    [1.0] * 4,
    [n] * 4,
    0.0,
    0.2,
    "planar_double_integrator",
    {"drift_x": 0.0, "drift_y": 0.0, "max_accel": 0.5, "fuel_weight": 0.1},
    0.5,
    1.0,
)
values = np.asarray(raw["values"]).reshape((-1, n, n, n, n))
```

`raw["times"]` 是升序时刻，`raw["values"]` 是逐快照拼接的值函数，`raw["axes"]` 是各维节点坐标，`raw["steps"]` 是实际积分步数。`cr3bp_synodic` 与 `ephemeris_planar` 的参数见 `solve_hjb_py` 的 docstring。

`ephemeris_planar` 需要先把星历内核与闰秒内核登记进本扩展并启用星历缓存：

```python
from e2m2e_hjb import integrators

integrators.furnish_kernel("<SPICE_KERNEL_DIR>/de440s.bsp")
integrators.furnish_kernel("<SPICE_KERNEL_DIR>/naif0012.tls")
integrators.enable_ephem_cache(
    [("MOON", "EARTH"), ("SUN", "EARTH")], [], et0, et0 + tf_s, 3600.0
)
try:
    raw = solve_hjb_py(terminal, minimum, maximum, shape, 0.0, tf_s, "ephemeris_planar", params, 0.5, tf_s / 50)
finally:
    integrators.disable_ephem_cache()
```

`et0` 是求解器 `t=0` 对应的 SPICE 历元秒，缓存区间须覆盖 `[et0 + t0, et0 + tf]`。

## 测试与检查

```bash
make test-rust     # cargo test --workspace --locked -- --test-threads=1
make test-python   # pytest，星历内核用例需要 SPICE_KERNEL_DIR
make check         # cargo fmt --check、clippy、ruff、tests/_meta
```

研究脚本只在本机跑，不进入默认 pytest：

```bash
SPICE_KERNEL_DIR=<e2m2e 仓库>/kernels uv run --no-sync python scripts/research_hjb_srp_section.py --quick
```

## 许可

仓库整体按 Apache License 2.0 授权，条款见 [LICENSE](LICENSE)。`crates/e2m2e-levelset` 派生自 ToolboxLS，该 crate 及其编译输出另受其中声明的 ACM 非商业许可约束，商业使用需联系原作者。第三方组件见 [NOTICE](NOTICE)。
