"""e2m2e-hjb：HJB 与水平集研究工具集。

自 e2m2e 迁入（e2m2e#879，本仓库 ADR 0001）：结构网格上的 Hamilton-Jacobi-Bellman
求解绑定、值函数网格查询接口与研究脚本。运行时依赖 e2m2e 提供星历缓存、内核管理、
常数与异常基类，本仓库不提供 CLI、MCP 与 sidecar 适配器。
"""

from e2m2e_hjb import integrators, levelset
from e2m2e_hjb.integrators import solve_hjb_py, solve_planar_lowthrust_hjb_py
from e2m2e_hjb.levelset import ValueFunctionQueryError, value_function_gradient

__version__ = "0.1.0"

__all__ = [
    "ValueFunctionQueryError",
    "__version__",
    "integrators",
    "levelset",
    "solve_hjb_py",
    "solve_planar_lowthrust_hjb_py",
    "value_function_gradient",
]
