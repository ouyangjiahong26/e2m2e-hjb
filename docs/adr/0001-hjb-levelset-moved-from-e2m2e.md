# ADR 0001: 自 e2m2e 迁入 HJB 与水平集能力，独立仓库维护

**状态**：已采纳（已实施）
**日期**：2026-12-15
**相关**：e2m2e 的 ADR 0032（HJB 动力学 crate 与通用绑定入口）、ADR 0033（值函数结果文件约定与查询接口）、ADR 0034（平面全星历 Hamiltonian 范围）、ADR 0081（截面投影光压不保留）、ADR 0088（迁出决策）、e2m2e#879

## 背景

e2m2e 的产品定位是地月空间任务算法工具集。HJB 与水平集工具链属于研究级能力：没有 Facade、MCP、CLI 或 sidecar 入口，e2m2e 包内没有实现调用方，只有两组测试与一个研究脚本使用。`e2m2e-levelset` 派生自 Ian M. Mitchell 的 ToolboxLS，按 ACM 非商业许可授权，`e2m2e-integrators` 无条件静态链接它，使 e2m2e 的每个 wheel 都含非商业代码（e2m2e 的 ADR 0085 决策 1 以例外条款处理）。e2m2e 的范围审计把这一项列为候选 C6，维护者于 2026-12-14 决定把这部分能力迁到独立研究仓库，让主仓库 wheel 回到纯 Apache-2.0（e2m2e 的 ADR 0088）。

## 决策

1. 本仓库承接 `e2m2e-levelset`、`e2m2e-hjb-dynamics` 两个 crate、由 e2m2e 的 `hjb.rs` 改成的独立 PyO3 扩展 crate `e2m2e-hjb-bindings`（模块 `e2m2e_hjb._integrators`）、Python 包 `e2m2e_hjb`（`integrators` 装载层与 `levelset.value_function_gradient`）、两组验收测试、研究脚本 `scripts/research_hjb_srp_section.py`、研究计划 `docs/plans/hjb-srp-section-projection.md` 与范围记录 `.out-of-scope/hjb-srp-section-projection.md`。
2. 许可：仓库整体按 Apache-2.0 授权，`e2m2e-levelset` 及其编译输出沿用 ToolboxLS 的 ACM 非商业条款，写在 `LICENSE` 顶部、`NOTICE`、`pyproject.toml` 的 `license-files` 与 README。本仓库不向 PyPI 发布 wheel，使用方从源码构建。
3. 对 e2m2e 的依赖：Rust 侧 `e2m2e-forces` 与 `e2m2e-spice` 经 git 提交号固定（`Cargo.toml` 的 workspace 依赖），不复制其源码。Python 侧依赖 `e2m2e` 的星历缓存开关、内核管理、常数与异常基类。`EphemCache` 的加速度查表与覆盖区间能力留在 e2m2e。
4. 接口不变：`solve_hjb_py` 与 `solve_planar_lowthrust_hjb_py` 的签名与语义同 e2m2e ABI v43 时的形态，`value_function_gradient` 与 `ValueFunctionQueryError` 的接口不变。本仓库的 ABI 从 1 起独立编号，唯一来源是 `crates/e2m2e-hjb-bindings/abi-version.txt`，`build.rs` 按它生成 `src/e2m2e_hjb/_rust_abi.py`，装载层核对两者相等，不相等即报错并提示 `make dev`。
5. 独立扩展自带一份 `e2m2e-spice` 实例。它的 native 内核池与 `EphemCache` 是进程级静态状态，与 `e2m2e._integrators` 里的那份互不可见，因此扩展另含四个薄绑定 `furnish_kernel`、`unload_kernel`、`enable_ephem_cache` 与 `disable_ephem_cache`，签名同 e2m2e 的同名绑定。`ephemeris_planar` 求解前经它们把星历内核与闰秒内核登记进本扩展并启用缓存。e2m2e 侧的 `SPICEManager` 与 `enable_ephem_cache` 对本扩展无效。四个绑定不做实例计数与天体名注册，只服务 HJB 研究路径。
6. 沿用的 e2m2e 决策：ADR 0032 决策 2、3、5（动力学经 `Hamiltonian` trait 注入、通用绑定入口、状态语义与网格维度上限），ADR 0033 决策 3、4（值函数结果文件的元数据约定、梯度查询接口在 Python 算法层且时间插值必选），ADR 0034 决策 1 到 4（平面全星历脉动会合系 Hamiltonian 的范围与星历缓存注入），ADR 0081 全部（截面投影光压不保留，诊断开关只用于复现）。这些决策在本仓库继续有效，需要修订时在本仓库另开 ADR。
7. 本仓库不提供 CLI、MCP、sidecar 与 catalog 入口。

## 理由

1. 许可边界是迁出的直接原因。只要 levelset 留在 e2m2e 的扩展里，主仓库 wheel 就不是 OSI 意义上的自由软件。把两者分到两个仓库后，e2m2e 的 wheel 不含非商业代码，本仓库如实声明例外，不需要重写 ToolboxLS 内核。
2. 研究能力与任务工具集的边界由调用证据划定。两个绑定与值函数查询在 e2m2e 包内没有实现调用方，迁出不改变任何任务工具的行为。e2m2e 的 `design_orbit`、`propagate_orbit` 与站保路径都不经过这里。
3. 经 git 提交号依赖 e2m2e 的 crate，而不是复制 `CompiledForce`、`EphemCache` 与力模型源码，避免两份实现漂移。提交号不会被重指，升级时改 `rev` 并重新生成 `Cargo.lock`。
4. 独立 ABI 编号让两个绑定的变更只影响本仓库。它们在 e2m2e 里随 110 个符号共用一个版本戳，任何无关绑定变更都要一起 bump。
5. 装载层复用 e2m2e 的 `RustExtensionUnavailableError` 与 `make dev` 提示，使两个仓库对扩展缺失、ABI 不一致与符号缺失的报错形态一致。
6. 独立扩展是独立许可边界的必要代价。只有把编译输出分到另一个 wheel，e2m2e 的 wheel 才能脱离 ACM 条款。代价是同一进程里两份 `e2m2e-spice` 状态。Rust 没有跨共享对象的进程单例，不改两个求解绑定的签名，就用四个薄绑定让调用方显式登记内核与开关缓存，并在文档写明。

## 后果

- e2m2e 侧删除两个 crate、`hjb` 绑定模块、`e2m2e.algorithm.levelset`、两组测试、研究脚本与文档，ABI 升到 44，`LICENSE`、`NOTICE`、`pyproject.toml` 与各语言 README 删除 ACM 例外（e2m2e 的 ADR 0088）。
- 本仓库的构建需要 CSPICE 编译包与 libclang（同 e2m2e），`make setup` 下载 CSPICE。星历内核不入库，测试与脚本经 `SPICE_KERNEL_DIR` 取 e2m2e 仓库的 `kernels/`。
- `ephemeris_planar` 的调用方要维护两套内核登记：e2m2e 侧一份（UTC 到 ET 换算、常规星历查询），本扩展一份（星历缓存预采样）。漏掉任一侧都会在预采样或求解时报明确的错误，不会静默出错。
- 升级 e2m2e 依赖时改 `Cargo.toml` 的 `rev` 并重新生成 `Cargo.lock`，e2m2e 侧对 `EphemCache` 或 `CompiledForce` 的接口变更会在编译期暴露。
- 商业使用本仓库仍需取得 ToolboxLS 原作者授权，或替换 `e2m2e-levelset` 内核。
