# EhTranslation

基于 [EhTagTranslation/Database](https://github.com/EhTagTranslation/Database) 自动同步，并在其基础上叠加自定义翻译修正的发布仓库。

## 使用方式

最新打包产物同时发布在以下位置：

- **GitHub Pages（推荐，支持 CORS，适用于 EhSyringe 用户脚本等前端直连）**：
  - `https://lolishinshi.github.io/EhTranslation/db.html.json`
  - `https://lolishinshi.github.io/EhTranslation/db.text.json`
- **GitHub Releases**：[Releases / latest](https://github.com/lolishinshi/EhTranslation/releases/latest) 中的 `db.text.json` 与 `db.html.json`。

## 添加或修改翻译

编辑 [`overrides.toml`](./overrides.toml) 并推送到默认分支即可，GitHub Actions 会自动重新拉取上游 `db.text.json` 与 `db.html.json`、合并覆盖表并更新 `latest` Release。

```toml
[female]
"lolicon" = "萝莉"

[artist]
# 支持同时覆盖 intro / links
"example" = { name = "示例画师", intro = "自定义说明" }
```

## 本地测试

```bash
python3 patch.py --input /path/to/upstream/db.text.json --overrides overrides.toml --output db.text.json
python3 patch.py --input /path/to/upstream/db.html.json --overrides overrides.toml --output db.html.json
```

## 同步机制

- 每天北京时间 10:00（UTC 02:00）自动检查上游最新 Release。
- 上游有更新时自动合并并发布 `db.text.json` 与 `db.html.json`，同时更新 `upstream.json` 并提交到默认分支（保持仓库活跃，避免公开仓库 60 天无活动导致定时任务被自动禁用）。
- 也可在 GitHub Actions 页面手动触发 `Sync EhTagTranslation`。
