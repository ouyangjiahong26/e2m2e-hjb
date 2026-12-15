"""HJB 求解绑定的 Python 装载层。

``e2m2e_hjb._integrators`` 是 maturin 构建的 Rust 扩展。本模块导入它、核对 ABI
版本与符号后暴露两个 HJB 求解绑定，以及本扩展自带的 e2m2e-spice 实例的内核登记
与星历缓存开关。扩展缺失、
ABI 版本不一致或符号缺失时抛 ``RustExtensionUnavailableError``（复用 e2m2e 的
异常类型，信息含 ``make dev`` 修复指引），不静默降级。
"""

from __future__ import annotations

import importlib
from typing import Any

from e2m2e.exceptions import RustExtensionUnavailableError

from e2m2e_hjb._rust_abi import _ABI_VERSION

_EXTENSION_MODULE = "e2m2e_hjb._integrators"
_FIX_HINT = "请在 e2m2e-hjb 仓库运行 make dev 构建扩展（需要 CSPICE_DIR，见 README）。"

#: 扩展符号的单一来源。新增一个 Rust 符号时只在这里加一行。
_EXTENSION_SYMBOLS: tuple[str, ...] = (
    "disable_ephem_cache",
    "enable_ephem_cache",
    "furnish_kernel",
    "solve_hjb_py",
    "solve_planar_lowthrust_hjb_py",
    "unload_kernel",
)


def _load_extension() -> Any:
    try:
        ext = importlib.import_module(_EXTENSION_MODULE)
    except ImportError as exc:
        raise RustExtensionUnavailableError(
            f"无法导入 Rust 扩展 {_EXTENSION_MODULE}：{exc}。{_FIX_HINT}"
        ) from exc
    actual = ext._py_abi_version()
    if actual != _ABI_VERSION:
        raise RustExtensionUnavailableError(
            f"ABI 散度：Rust 扩展报 v{actual}，源码要求 v{_ABI_VERSION}。{_FIX_HINT}"
        )
    missing = [name for name in _EXTENSION_SYMBOLS if getattr(ext, name, None) is None]
    if missing:
        raise RustExtensionUnavailableError(f"扩展缺少符号：{missing}。{_FIX_HINT}")
    return ext


_ext = _load_extension()

solve_hjb_py: Any = _ext.solve_hjb_py
solve_planar_lowthrust_hjb_py: Any = _ext.solve_planar_lowthrust_hjb_py
# 本扩展自带的 e2m2e-spice 实例的内核登记与星历缓存开关。ephemeris_planar 求解
# 前须经这里登记内核并启用缓存，e2m2e.integrators 的同名调用对本扩展无效。
furnish_kernel: Any = _ext.furnish_kernel
unload_kernel: Any = _ext.unload_kernel
enable_ephem_cache: Any = _ext.enable_ephem_cache
disable_ephem_cache: Any = _ext.disable_ephem_cache

__all__ = [
    "disable_ephem_cache",
    "enable_ephem_cache",
    "furnish_kernel",
    "solve_hjb_py",
    "solve_planar_lowthrust_hjb_py",
    "unload_kernel",
]
