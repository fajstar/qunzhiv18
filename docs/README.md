# 文档索引

> 仓库里的文档散在根目录和 `docs/` 两处，这里给一张地图。最后更新：2026-12-24。

## `docs/` 里

| 文件 | 是什么 |
|---|---|
| [00_设计线_可打印版.md](00_设计线_可打印版.md) | 设计线：产品/研究思路的完整版（可打印） |
| [01_开发路线_带标注栏.md](01_开发路线_带标注栏.md) | 开发路线（带标注栏） |
| [research/README.md](research/README.md) | **2026-12 研究材料总索引**（先看这个；结项总表见下） |

### `docs/research/` 研究材料（2026-12）

| 目录 / 文件 | 内容 |
|---|---|
| [research/11_总收尾_20261224.md](research/11_总收尾_20261224.md) | **结项总表**：各线状态、最终数字、撤回项、欠账 |
| [research/README.md](research/README.md) | 研究材料总索引（论文研究 / 深挖 18 步 / 文献 / API / 验证器） |
| [research/deepdive/](research/deepdive/) | 深挖 18 步（step0–18 + 人工抽检 + 复盘 + 同行地图） |
| [research/literature/](research/literature/) | 文献分析 6 篇 + 终版 Excel 报表 |
| [research/api/](research/api/) | 研究工具 API / MCP 插件（8 tools） |
| [research/verifier_dataset/](research/verifier_dataset/) | 验证器数据集（11,899 行） |
| [research/data/](research/data/) | IAA 人工标注表 + 二次评判摘要 JSON |
| [research/_研究_图/](research/_研究_图/) | 论文配图 4 张（英文草稿引用） |
| [research/draft_v1.0_EN.md](research/draft_v1.0_EN.md) | 英文草稿 v1.0（含 IAA 结果） |

## 根目录（与部署/接口相关）

| 文件 | 是什么 |
|---|---|
| [README.md](../README.md) | 总入口：是什么、数据、快速开始、API、隐私、许可 |
| [API.md](../API.md) | 接口文档 |
| [CHANGELOG.md](../CHANGELOG.md) | 变更记录 |
| [DEPLOY_TARGET.md](../DEPLOY_TARGET.md) | 部署目标（只允许的服务器/禁止覆盖的文件）|
| [DEPLOY_v6_cache.md](../DEPLOY_v6_cache.md) | v6 缓存（review_cache）的部署记录 |
| [WIRING_v6_cache.md](../WIRING_v6_cache.md) | v6 缓存的接线说明 |
| [tasks/](../tasks/) | 二次开发任务记录（qoder 相关）|
| [.env.example](../.env.example) | 环境变量模板（不含真值） |
| [.github/workflows/test.yml](../.github/workflows/test.yml) | CI：每次 push 跑 `pytest -q tests` |

## 测试

```bash
pip install -r requirements.txt
pip install pytest
python -m pytest -q tests
```

2026-12-24 本地：**88 passed + 43 skipped**（跳过的是需要网关环境/`../sandbox/app.py` 的 API 契约测试）。

## 备注

- `DEPLOY_TARGET.md` / `DEPLOY_v6_cache.md` / `WIRING_v6_cache.md` / `tasks/` 是内部运维/开发记录，
  保留在根目录是因为部署文档里互相引用；看公开说明主要读 `README.md` 和 `docs/research/`。
- 研究文档里出现的 `C:\比赛\...` / `C:\记忆功能\...` 是作者本机路径（原脚本/原始记录），**不随仓库发布**；
  仓库里能给的是结论、表格与可复算的统计。
