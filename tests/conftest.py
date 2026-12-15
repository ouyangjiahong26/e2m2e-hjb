"""pytest 配置与共享 fixture：SPICE 内核路径。

星历内核不入本仓库。默认取环境变量 `SPICE_KERNEL_DIR`（通常指向 e2m2e 仓库的
`kernels/` 目录），缺内核时依赖内核的用例跳过。
"""

# xdist worker 内的线程池固定为单线程：并行度已由 -n 决定，Rust rayon 全局池
# 与 BLAS 各自再开满核会相互争用。须在 e2m2e/numpy 导入之前设置。
import os

for _var in (
    "RAYON_NUM_THREADS",
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
):
    os.environ.setdefault(_var, "1")

import pytest  # noqa: E402
from kernel_helpers import SPICE_KERNEL_DIR  # noqa: E402


@pytest.fixture
def spice_kernel_path():
    """返回 DE440 内核文件路径，不存在则跳过。"""
    kernel_file = os.path.join(SPICE_KERNEL_DIR, "de440.bsp")
    if not os.path.exists(kernel_file):
        kernel_file = os.path.join(SPICE_KERNEL_DIR, "de440s.bsp")
    if not os.path.exists(kernel_file):
        kernel_file = os.path.join(SPICE_KERNEL_DIR, "de438.bsp")
    if not os.path.exists(kernel_file):
        kernel_file = os.path.join(SPICE_KERNEL_DIR, "de435.bsp")
    if not os.path.exists(kernel_file):
        pytest.skip("DE440/DE438/DE435 SPICE kernel not found, set SPICE_KERNEL_DIR")
    return kernel_file
