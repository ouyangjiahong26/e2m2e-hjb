# e2m2e-hjb 开发入口（唯一）。
#
# 源码开发只需 `make dev`：下载 CSPICE 编译包、同步 Python 依赖（--no-install-project，
# 不构建扩展）、maturin develop 构建安装 Rust 扩展。切勿裸跑 `uv sync`：本包在 uv 眼中
# 是 editable 包，uv sync 会当场以 maturin 构建扩展（需要 CSPICE_DIR），且与 make dev
# 形成重复构建。

# ---------- Python / uv ----------

# Windows 官方 Python 只装 python.exe（无 python3 命令），Linux 惯例为 python3。
# 均可用命令行 `make PYTHON=...` 覆盖。
ifeq ($(OS),Windows_NT)
PYTHON ?= python
else
PYTHON ?= python3
endif
ifeq ($(OS),Windows_NT)
VENV_PYTHON ?= .venv/Scripts/python.exe
else
VENV_PYTHON ?= .venv/bin/python
endif
# --no-sync：uv run 默认先同步环境（触发 editable 构建），与 maturin develop 重复。
# 依赖由 make dev 显式同步，此处一律跳过。
UV     := uv run --no-sync

# ---------- 环境导出：CSPICE_DIR / LIBCLANG_PATH（cspice-rs-sys 构建依赖） ----------

# CSPICE_DIR：解析编译包目录（未缓存时自动下载）。
ifeq ($(OS),Windows_NT)
CSPICE_DIR := $(CURDIR)/.cspice/mice_windows
else
CSPICE_DIR := $(shell $(PYTHON) scripts/download_cspice.py --print-cspice-dir 2>/dev/null)
endif
export CSPICE_DIR

# LIBCLANG_PATH：bindgen 需要。Windows 取 LLVM 官方安装器默认路径（可覆盖），
# Linux 由 llvm-config / 文件系统探测。
ifeq ($(OS),Windows_NT)
LIBCLANG_PATH ?= C:/Program Files/LLVM/bin
else
LLVM_CONFIG   := $(shell command -v llvm-config 2>/dev/null || ls /usr/bin/llvm-config-* 2>/dev/null | head -1)
LIBCLANG_PATH := $(or $(shell $(LLVM_CONFIG) --libdir 2>/dev/null),$(shell find /usr/lib -maxdepth 4 -name 'libclang*.so*' 2>/dev/null | head -1 | xargs dirname 2>/dev/null),$(LIBCLANG_PATH))
endif
export LIBCLANG_PATH

# ---------- 共用命令 ----------

# dev / dev-release 共用的依赖同步（--no-install-project 理由见文件头）。
DEV_SYNC := uv sync --group dev --no-install-project

.DEFAULT_GOAL := help

.PHONY: help setup cspice dev dev-release test test-rust test-python check fmt clean

help:  ## 显示本帮助
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

setup: cspice  ## 首次准备：CSPICE 编译包

cspice:  ## 下载 CSPICE 编译包
	$(PYTHON) scripts/download_cspice.py

# Rust 依赖由入库的 Cargo.lock 固定：会解析依赖的 cargo 与 maturin 命令一律带
# --locked，锁文件与清单不一致时直接失败。改 workspace 版本或 e2m2e 依赖的 rev 后
# 用 cargo update --workspace 或重新生成锁文件同步。
dev: setup  ## 唯一开发入口：同步依赖 + 构建安装 Rust 扩展（debug）
	$(DEV_SYNC)
	uv maturin develop --locked

dev-release: setup  ## 同 dev，以 --release 构建
	$(DEV_SYNC)
	uv maturin develop --release --locked

test: test-rust test-python  ## 全量测试（Rust 工作区 + Python）

# cargo test 不经 maturin，pyo3 直接链接 libpython：固定使用项目 venv 解释器
# （PYO3_PYTHON，与 maturin develop 同源），并把解释器 LIBDIR 注入 loader 路径
# （LD_LIBRARY_PATH），测试 EXE 运行时加载 libpythonX.Y.so。
# 探测放在 recipe 中执行：仅在跑 Rust 测试时求值，失败即终止，不影响其他目标。
ifeq ($(OS),Windows_NT)
TEST_RUST = set -e; \
	PYTHON_DLL_DIR="$$($(PYTHON) scripts/python_dll_dir.py $(if $(PYTHON_DLL_DIR),--override '$(PYTHON_DLL_DIR)'))"; \
	export PATH="$$PYTHON_DLL_DIR;$$PATH"; \
	cargo test --workspace --locked -- --test-threads=1
else
TEST_RUST = set -e; \
	LIBDIR="$$("$(CURDIR)/.venv/bin/python" -c 'import sysconfig; print(sysconfig.get_config_var("LIBDIR") or "")')"; \
    if [ -z "$$LIBDIR" ]; then \
        echo "无法从项目 Python 获取 LIBDIR，无法准备 Rust 测试的 libpython 加载路径。" >&2; \
        exit 1; \
    fi; \
    PYO3_PYTHON="$(CURDIR)/.venv/bin/python" LD_LIBRARY_PATH="$$LIBDIR\${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}" \
	cargo test --workspace --locked -- --test-threads=1
endif

test-rust:  ## Rust 工作区测试（串行）
	$(TEST_RUST)

test-python:  ## Python 测试（星历内核用例需要 SPICE_KERNEL_DIR）
	$(UV) python -m pytest tests/

# 命令集：格式 + lint + 架构门禁（tests/_meta）。
check:  ## 格式 + lint + ABI 门禁
	cargo fmt --all -- --check
	cargo clippy --workspace --locked -- -D warnings
	$(UV) ruff check .
	$(UV) ruff format --check .
	$(UV) python -m pytest tests/_meta

fmt:  ## 就地格式化（Rust + Python）
	cargo fmt --all
	$(UV) ruff format .
	$(UV) ruff check --fix .

clean:  ## 删除构建产物
	rm -rf target build dist
