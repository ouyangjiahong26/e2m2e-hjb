//! e2m2e-hjb 的 PyO3 扩展：HJB 结构网格求解的两个绑定，加上本扩展自带的
//! e2m2e-spice 实例的内核登记与星历缓存开关。
//!
//! 绑定实现在 [`hjb`] 模块。ABI 版本的唯一来源是同目录的 `abi-version.txt`，
//! `build.rs` 按它生成 `src/e2m2e_hjb/_rust_abi.py`，Python 装载层导入扩展时
//! 核对两者相等，不相等即报错，不静默降级。

use pyo3::prelude::*;

pub mod hjb;
pub mod spice;

/// ABI 变更日志：
/// - **v1**：自 e2m2e 迁入 `solve_hjb_py`（HJB 结构网格求解通用入口，动力学
///   标识 + 参数表）与 `solve_planar_lowthrust_hjb_py`（geo-nrho 既有签名的
///   兼容包装），签名与语义同 e2m2e ABI v43 时的形态。另含 `furnish_kernel`、
///   `unload_kernel`、`enable_ephem_cache` 与 `disable_ephem_cache`，为本扩展
///   自带的 e2m2e-spice 实例登记内核与开关星历缓存（e2m2e#879）。
const RUST_PY_ABI: u32 = parse_abi_version(include_str!("../abi-version.txt"));

/// 解析 abi-version.txt 的纯数字内容为 u32（const fn，编译期求值）。
const fn parse_abi_version(s: &str) -> u32 {
    let bytes = s.as_bytes();
    let mut result: u32 = 0;
    let mut i = 0;
    while i < bytes.len() {
        let b = bytes[i];
        if b >= b'0' && b <= b'9' {
            result = result * 10 + (b - b'0') as u32;
        }
        i += 1;
    }
    result
}

/// 返回 Rust 与 Python 约定的 ABI 版本号（编译期常量，反映此 .so 的真实状态）。
#[pyfunction]
fn _py_abi_version() -> u32 {
    RUST_PY_ABI
}

#[pymodule]
fn _integrators(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(_py_abi_version, m)?)?;
    m.add_function(wrap_pyfunction!(hjb::solve_hjb_py, m)?)?;
    m.add_function(wrap_pyfunction!(hjb::solve_planar_lowthrust_hjb_py, m)?)?;
    m.add_function(wrap_pyfunction!(spice::furnish_kernel, m)?)?;
    m.add_function(wrap_pyfunction!(spice::unload_kernel, m)?)?;
    m.add_function(wrap_pyfunction!(spice::enable_ephem_cache, m)?)?;
    m.add_function(wrap_pyfunction!(spice::disable_ephem_cache, m)?)?;
    Ok(())
}
