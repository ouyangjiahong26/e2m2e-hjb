"""Python 与 Rust 之间的 ABI 版本戳测试。

`crates/e2m2e-hjb-bindings/abi-version.txt` 是唯一来源，`build.rs` 按它生成入库的
`src/e2m2e_hjb/_rust_abi.py`。这里固定三件事：入库常量与版本文件一致、扩展自报
正整数、扩展自报值与源码要求相等。
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from e2m2e_hjb import _rust_abi

pytestmark = pytest.mark.aux

_REPO_ROOT = Path(__file__).resolve().parents[2]
_VERSION_FILE = _REPO_ROOT / "crates" / "e2m2e-hjb-bindings" / "abi-version.txt"


class TestRustAbiVersion:
    def test_committed_constant_matches_version_file(self):
        """入库的 _ABI_VERSION 必须等于 abi-version.txt，否则 ABI 门拿旧值比较而放行。"""
        expected = int(_VERSION_FILE.read_text(encoding="utf-8").strip())
        tree = ast.parse(Path(_rust_abi.__file__).read_text(encoding="utf-8"))
        assigned = [
            node for node in tree.body if isinstance(node, ast.AnnAssign) and node.value is not None
        ]
        assert len(assigned) == 1, "_rust_abi.py 只应有 _ABI_VERSION 一条赋值"
        assert assigned[0].target.id == "_ABI_VERSION"  # type: ignore[union-attr]
        assert expected == _rust_abi._ABI_VERSION

    def test_rust_reports_abi_version(self):
        """Rust 扩展暴露 _py_abi_version()，并返回正整数。"""
        ext = pytest.importorskip("e2m2e_hjb._integrators")
        assert ext._py_abi_version() > 0

    def test_rust_abi_matches_source_requirement(self):
        """Rust 报告的 ABI 必须与 Python 所需版本相等。"""
        ext = pytest.importorskip("e2m2e_hjb._integrators")
        assert ext._py_abi_version() == _rust_abi._ABI_VERSION


class TestLoaderGuards:
    def test_package_exposes_both_bindings(self):
        """装载层暴露两个求解绑定与四个内核登记、缓存开关，求解绑定名字与 e2m2e ABI v43 时一致。"""
        pytest.importorskip("e2m2e_hjb._integrators")
        from e2m2e_hjb import integrators

        assert set(integrators.__all__) == {
            "disable_ephem_cache",
            "enable_ephem_cache",
            "furnish_kernel",
            "solve_hjb_py",
            "solve_planar_lowthrust_hjb_py",
            "unload_kernel",
        }
        for name in integrators.__all__:
            assert callable(getattr(integrators, name)), name
