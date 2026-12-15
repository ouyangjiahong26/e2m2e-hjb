"""测试用的 SPICE 内核可用性探测。

本仓库不分发内核，路径由环境变量 `SPICE_KERNEL_DIR` 给出（e2m2e 仓库的
`kernels/` 目录可直接使用）。
"""

import os

import pytest

SPICE_KERNEL_DIR = os.environ.get("SPICE_KERNEL_DIR", "")


def spice_kernels_available() -> bool:
    """通用 SPICE 内核（``.tls`` 闰秒 + ``.bsp`` 星历）是否齐备。"""
    if not SPICE_KERNEL_DIR or not os.path.isdir(SPICE_KERNEL_DIR):
        return False
    names = os.listdir(SPICE_KERNEL_DIR)
    has_tls = any(f.endswith(".tls") for f in names)
    has_bsp = any(f.endswith(".bsp") for f in names)
    return has_tls and has_bsp


def lsk_kernel_file() -> str | None:
    """闰秒内核（``naif0012.tls` 或 ``naif0011.tls`）的绝对路径，不存在时返回 `None`。

    本扩展的星历缓存预采样要建 UTC 表，需要 LSK 登记进它自己的内核池。
    """
    for name in ("naif0012.tls", "naif0011.tls"):
        path = os.path.join(SPICE_KERNEL_DIR, name)
        if os.path.isfile(path):
            return os.path.abspath(path)
    return None


#: 通用 SPICE 可用性 skip 标记。与 `pytest.mark.spice` 搭配使用。
requires_spice = pytest.mark.skipif(
    not spice_kernels_available(),
    reason="SPICE kernels (.tls + .bsp) not available, set SPICE_KERNEL_DIR",
)
