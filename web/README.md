# 站点（web/）

把根目录的冲刺文件渲染成静态网站，主题和配色与 MLSys 笔记站（`~/Desktop/MLSYS/web/`）同一套。

```sh
make install   # 建 .venv，装 mkdocs-material
make serve     # 本地预览 http://127.0.0.1:8000/omni-oss-sprit/ ，改根目录的 md 会自动刷新
make build     # mkdocs build --strict，产物在 web/site/
make clean
```

## 原文件不动

`README.md`、`PLAN.md`、`prs.md`、`log/`、`notes/` 留在根目录，站点不复制、不改写它们。
mkdocs 不允许 `docs_dir` 是 `mkdocs.yml` 的上级目录，所以 `docs_dir` 指向空目录 `web/docs/`，
页面由 `hooks/sprint.py` 在每次构建时直接从根目录读取并登记：

| 原文件 | 站点页面 | 说明 |
|---|---|---|
| `README.md` | 首页 `/` | 生成：周期 / 预算、并行线卡片、按周进度、里程碑、风险、本地仓库 |
| `PLAN.md` | `/plan/` 和 `/plan/week-N/` | 生成：按 `## ` 分周拆页，日期标题锚点是 `#YYYY-MM-DD`，`- [ ]` 渲染成勾选框 |
| `prs.md` | `/prs/` | 原样 |
| `log/README.md` | `/log/` | 原样，末尾自动追加全部日志列表 |
| `log/YYYY-MM-DD.md` | `/log/YYYY-MM-DD/` | 自动进左侧导航（新的在前）；没写 H1 时补「日期 周几」，并加「当天计划 →」链接 |
| `notes/*.md` | `/notes/<名字>/` | `mkdocs.yml` 里没登记的新笔记也会自动出现在「笔记」下 |

所以每天只管写 `log/2026-12-08.md`、在 `PLAN.md` 里勾 `- [x]`，不用改 `mkdocs.yml`。

## 链接的处理（只在渲染时，原文件不变）

- `PLAN.md#自测题`、`PLAN.md#2026-12-08-周二4h` 这类链接改到拆页后对应的周页面和锚点。
- `README.md` → 首页，`log/` → 日志页。
- 指向仓库外的本地路径（如 `../zero-sglang/ROADMAP.md`）改成灰色虚线文字，鼠标悬停显示原路径，不会让 `--strict` 失败。
- PLAN.md 里列表紧跟段落行（GitHub 允许、Python-Markdown 不认）时，渲染前补一个空行。

## 文件

- `mkdocs.yml`：站点配置，nav 只写固定部分
- `hooks/sprint.py`：上面说的页面登记、首页生成、拆页、链接改写
- `theme/stylesheets/extra.css`：从 MLSys 原样复制（`--mls-*` 配色变量），两边改配色时同步
- `theme/stylesheets/sprint.css`：本站补充样式，只用 `--mls-*` 变量
- `theme/javascripts/sprint.js`：按访问者本地日期高亮「今天」、本周卡片和「今天的计划」按钮（可用 `?today=2026-12-09` 调试）
- `theme/main.html`：页头小字（所属分组）
- `docs/`：空目录，只为满足 mkdocs 的 `docs_dir`

部署：`.github/workflows/deploy.yml` 在推到 main 时构建并发布到 GitHub Pages（仓库 Settings → Pages 的 Source 要选 GitHub Actions）。
`mkdocs.yml` 里的 `site_url` / `repo_url` 对应仓库 `hychen11/omni-oss-sprit`，建仓库时名字不同要一起改。
