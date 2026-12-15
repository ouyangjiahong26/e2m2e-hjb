# 架构决策记录

本目录是 e2m2e-hjb 的 ADR。ADR 是决策快照，决策变化时在原文追加修订小节或新开递增编号的 ADR，不改写历史结论。

## 索引

| 编号 | 标题 | 状态 |
| --- | --- | --- |
| 0001 | 自 e2m2e 迁入 HJB 与水平集能力，独立仓库维护 | 已采纳（已实施） |

## 沿用的 e2m2e 决策

下列决策在 e2m2e 仓库落定，继续约束本仓库的代码。引用时写“e2m2e 的 ADR 编号”，修订在本目录另开 ADR。

- [e2m2e 的 ADR 0032](https://github.com/ouyangjiahong26/e2m2e/blob/master/docs/adr/0032-hjb-dynamics-crate-and-binding.md)：HJB 动力学放在 `e2m2e-hjb-dynamics`，动力学经 `Hamiltonian` trait 注入，Python 侧只用通用绑定入口，网格层状态维度上限为 5，状态语义固定为无量纲会合系。
- [e2m2e 的 ADR 0033](https://github.com/ouyangjiahong26/e2m2e/blob/master/docs/adr/0033-hjb-toolchain.md)：值函数结果文件的元数据约定，梯度查询接口放在 Python 层，时间插值必选。
- [e2m2e 的 ADR 0034](https://github.com/ouyangjiahong26/e2m2e/blob/master/docs/adr/0034-ephemeris-hjb-hamiltonian-scope.md)：星历力模型 Hamiltonian 的范围是平面全星历脉动会合系，球谐与光压缓议，星历缓存经构造期注入。
- [e2m2e 的 ADR 0081](https://github.com/ouyangjiahong26/e2m2e/blob/master/docs/adr/0081-hjb-srp-section-projection.md)：截面投影光压不保留为值函数实验项，`srp_*` 参数只作为复现研究的诊断开关。
- [e2m2e 的 ADR 0088](https://github.com/ouyangjiahong26/e2m2e/blob/master/docs/adr/0088-move-hjb-and-levelset-to-research-repo.md)：把 HJB 与水平集能力迁到本仓库的决策。
