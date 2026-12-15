//! 本扩展自带的 `e2m2e-spice` 实例的内核登记与星历缓存开关。
//!
//! `e2m2e_hjb._integrators` 静态链接 `e2m2e-spice`，它的 native 内核池与
//! [`ephem_cache`] 是进程级静态状态，与 e2m2e 的 `e2m2e._integrators` 里那一份互不
//! 可见。`ephemeris_planar` 求解前必须经本模块把星历内核登记进本扩展的池并启用
//! 缓存，e2m2e 侧的同名调用对本扩展无效（本仓库 ADR 0001）。四个绑定的签名与
//! e2m2e 的同名绑定一致。本模块只服务 HJB 研究路径，不做实例计数与天体名注册。

use std::path::Path;

use pyo3::exceptions::PyRuntimeError;
use pyo3::prelude::*;
use pyo3::types::PyList;

/// 双登记一个内核文件到本扩展的 native 池与 CSPICE 池。
///
/// 分类按内容：`DAF/` 二进制进 native SPK 注册表，`KPL/FK`、`KPL/PCK`、
/// `KPL/LSK` 文本进对应文本池，同时 furnsh 到 CSPICE 池。任一真实错误上抛。
#[pyfunction]
pub fn furnish_kernel(path: &str) -> PyResult<()> {
    e2m2e_spice::furnish_kernel(path)
        .map_err(|e| PyRuntimeError::new_err(format!("furnish failed: {e}")))
}

/// 从本扩展的 native 三池与 CSPICE 池卸载一个内核文件（与 `furnish_kernel` 对称）。
///
/// 不按实例计数：同一路径无论登记几次，一次调用即从两侧整体移除。
#[pyfunction]
pub fn unload_kernel(path: &str) -> PyResult<()> {
    cspice_rs::data::unload(path)
        .map_err(|e| PyRuntimeError::new_err(format!("unload failed: {e:?}")))?;
    let p = Path::new(path);
    e2m2e_spice::native_spk::unload(p);
    e2m2e_spice::native_frame::unload(p);
    e2m2e_spice::native_time::unload(p);
    Ok(())
}

/// 激活本扩展的 Rust 星历预采样缓存。
///
/// 在求解前把要用到的天体状态在均匀网格上预采样、建三次样条，装入本扩展的
/// 进程级缓存。`ephemeris_planar` 求解阶段只查表，不再读内核。需在内核经
/// `furnish_kernel` 登记后调用，缓存区间须覆盖 [et0+t0, et0+tf]。
///
/// **参数**
///
/// - ``targets``: 要缓存的天体对 ``[(target, observer), ...]``，如
///   ``[("MOON", "EARTH"), ("SUN", "EARTH")]``
/// - ``frame_pairs``: 要缓存的帧旋转对 ``[(from, to), ...]``
/// - ``sxform_pairs``: 要缓存的 6x6 状态变换对，关键字参数，默认 ``None``
/// - ``et_start``, ``et_end``: 时间范围（SPICE et 秒）
/// - ``dt``: 网格步长（秒），默认 3600
#[pyfunction]
#[pyo3(signature = (targets, frame_pairs, et_start, et_end, dt=3600.0, *, sxform_pairs=None))]
pub fn enable_ephem_cache(
    targets: &Bound<'_, PyList>,
    frame_pairs: &Bound<'_, PyList>,
    et_start: f64,
    et_end: f64,
    dt: f64,
    sxform_pairs: Option<&Bound<'_, PyList>>,
) -> PyResult<()> {
    let mut bodies: Vec<(String, String)> = Vec::new();
    for item in targets.iter() {
        bodies.push(item.extract()?);
    }
    let mut frames: Vec<(String, String)> = Vec::new();
    for item in frame_pairs.iter() {
        frames.push(item.extract()?);
    }
    let mut sxforms: Vec<(String, String)> = Vec::new();
    if let Some(pairs) = sxform_pairs {
        for item in pairs.iter() {
            sxforms.push(item.extract()?);
        }
    }
    let cache = e2m2e_spice::ephem_cache::EphemCache::build(
        &bodies, &frames, &sxforms, et_start, et_end, dt,
    )
    .map_err(|e| PyRuntimeError::new_err(format!("ephem cache build: {e:?}")))?;
    e2m2e_spice::ephem_cache::enable(cache);
    Ok(())
}

/// 关闭本扩展的星历缓存。
#[pyfunction]
pub fn disable_ephem_cache() {
    e2m2e_spice::ephem_cache::disable();
}
