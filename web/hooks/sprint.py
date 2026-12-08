"""把仓库根目录的冲刺文件变成站点页面，原文件不搬、不改。

mkdocs 不允许 docs_dir 是 mkdocs.yml 所在目录的上级，所以 docs_dir 指向空目录 web/docs，
页面全部由这个 hook 在构建时登记：

    README.md            -> index.md          （生成：卡片首页）
    PLAN.md              -> plan/index.md     （生成：总览 + 自测题）
                            plan/week-N.md    （生成：按 `## ` 分周拆页）
    prs.md               -> prs.md            （原文件，原地读取）
    log/README.md        -> log/              （原文件 + 自动追加的日志列表）
    log/YYYY-MM-DD.md    -> log/YYYY-MM-DD/   （原文件，自动进导航，新的在前）
    notes/*.md           -> notes/*/          （原文件；没写进 nav 的新笔记也会自动加上）

另外在每页渲染前改写相对链接：指向 PLAN.md / README.md / log/ 的链接改到对应的站点页面，
指向仓库外的本地路径（如 ../zero-sglang/ROADMAP.md）改成不可点的灰字，鼠标悬停显示原路径，
这样 `mkdocs build --strict` 不会因为站外链接失败。所有改动只发生在内存里。
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import posixpath
import re
from pathlib import Path

from mkdocs.structure.files import File, Files
from pymdownx.slugs import slugify as _slugify_factory

ROOT: Path | None = None  # 仓库根目录（web/ 的上一级）
WEEKDAYS = "一二三四五六日"
ASSET_EXT = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".pdf"}
DATE_FILE = re.compile(r"^(\d{4}-\d{2}-\d{2})\.md$")
DAY_HEADING = re.compile(r"^(\d{4}-\d{2}-\d{2})\b")
slugify = _slugify_factory(case="lower")

# 构建期间共享的状态
_plan: dict = {}
_repo2site: dict[str, str] = {}   # 仓库内路径 -> 站点 src_uri
_site2repo: dict[str, str] = {}   # 站点 src_uri -> 仓库内路径（链接按原文件位置解析）
_anchor2page: dict[str, str] = {}  # PLAN.md 里的锚点 -> 所在的站点页面
_anchor_alias: dict[str, str] = {}  # 日期标题的原 slug（2026-12-08-周二4h）-> 拆页后的锚点（2026-12-08）


# ---------------------------------------------------------------------------
# 小工具
# ---------------------------------------------------------------------------

def _read(rel: str) -> str:
    p = ROOT / rel
    return p.read_text(encoding="utf-8") if p.exists() else ""


def _weekday(date: str) -> str:
    return "周" + WEEKDAYS[dt.date.fromisoformat(date).weekday()]


def _mmdd(date: str) -> str:
    return date[5:].replace("-", "/")


def _split_fences(lines: list[str]):
    """逐行产出 (line, in_fence)，用来避开代码块里的 `#` 和 `[ ]`。"""
    fence = None
    for line in lines:
        s = line.lstrip()
        m = re.match(r"(`{3,}|~{3,})", s)
        if fence is None and m:
            fence = m.group(1)[0] * len(m.group(1))
            yield line, True
        elif fence is not None:
            if s.startswith(fence):
                fence = None
            yield line, True
        else:
            yield line, False


def _sections(text: str):
    """按 `## ` 切分：返回 (h1, 前言行, [(h2 标题, 行列表), ...])。"""
    h1, pre, secs = None, [], []
    for line, in_fence in _split_fences(text.splitlines()):
        if not in_fence and h1 is None and not secs and line.startswith("# "):
            h1 = line[2:].strip()
        elif not in_fence and line.startswith("## "):
            secs.append((line[3:].strip(), []))
        elif secs:
            secs[-1][1].append(line)
        else:
            pre.append(line)
    return h1, pre, secs


def _strip_rules(lines: list[str]) -> list[str]:
    """去掉首尾空行和分隔线 `---`（拆页后它们只剩下多余的横线）。"""
    lines = list(lines)
    while lines and lines[0].strip() in ("", "---"):
        lines.pop(0)
    while lines and lines[-1].strip() in ("", "---"):
        lines.pop()
    return lines


def _table(lines: list[str]):
    """解析第一张 markdown 表格：返回 (表头, 行, 表格前的行, 表格后的行)。"""
    start = next((i for i, l in enumerate(lines) if l.lstrip().startswith("|")), None)
    if start is None:
        return None
    end = start
    while end < len(lines) and lines[end].lstrip().startswith("|"):
        end += 1
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines[start:end]]
    if len(rows) < 2 or not all(set(c) <= set(":- ") for c in rows[1]):
        return None
    return rows[0], rows[2:], lines[:start], lines[end:]


def _plain(md: str) -> str:
    return re.sub(r"\*\*|__|`", "", md).strip()


# ---------------------------------------------------------------------------
# PLAN.md：按周拆页
# ---------------------------------------------------------------------------

def _parse_plan() -> dict:
    text = _read("PLAN.md")
    h1, pre, secs = _sections(text)
    weeks, extra = [], []
    for title, lines in secs:
        days = [m.group(1) for l in lines if l.startswith("### ") and (m := DAY_HEADING.match(l[4:]))]
        if not days:
            extra.append((title, lines))
            continue
        n = len(weeks) + 1
        m = re.match(r"Week\s*(\d+)", title, re.I)
        label = f"W{m.group(1)}" if m else re.split(r"[（(：:]", title)[0].strip()
        body = "\n".join(lines)
        done = len(re.findall(r"^\s*[-*] \[[xX]\]", body, re.M))
        todo = len(re.findall(r"^\s*[-*] \[ \]", body, re.M))
        hours = sum(int(h) for h in re.findall(r"^### .*?（(\d+)h）", body, re.M))
        weeks.append(dict(
            uri=f"plan/week-{n}.md", title=title, label=label, lines=lines,
            days=days, first=days[0], last=days[-1], done=done, total=done + todo, hours=hours,
            nav=f"{label} · {_mmdd(days[0])}–{_mmdd(days[-1])}",
        ))
    # PLAN.md 原锚点 -> 站点页面
    anchors, alias = {}, {}
    for line, in_fence in _split_fences(pre):
        if not in_fence and line.startswith("#"):
            anchors[slugify(line.lstrip("#").strip(), "-")] = "plan/index.md"
    for title, _ in extra:
        anchors[slugify(title, "-")] = "plan/index.md"
    for w in weeks:
        anchors[slugify(w["title"], "-")] = w["uri"]
        for line, in_fence in _split_fences(w["lines"]):
            if not in_fence and line.startswith("#"):
                head = line.lstrip("#").strip()
                anchors[slugify(head, "-")] = w["uri"]
                if m := DAY_HEADING.match(head):
                    anchors[m.group(1)] = w["uri"]
                    alias[slugify(head, "-")] = m.group(1)
    return dict(h1=h1 or "逐日计划", pre=pre, weeks=weeks, extra=extra, anchors=anchors, alias=alias)


def _week_md(w: dict) -> str:
    out = [f"# {w['title']}", ""]
    for line, in_fence in _split_fences(_strip_rules(w["lines"])):
        if not in_fence and line.startswith("### "):
            head = line[4:].strip()
            m = DAY_HEADING.match(head)
            # 日期标题升一级（周标题已是 h1），并给一个稳定的锚点 #YYYY-MM-DD
            line = f"## {head}" + (f" {{ #{m.group(1)} .mls-day }}" if m else "")
        elif not in_fence and line.startswith("#### "):
            line = line[1:]
        out.append(line)
    return "\n".join(out) + "\n"


def _week_cards(plan: dict, prefix: str) -> str:
    cards = []
    for w in plan["weeks"]:
        pct = round(100 * w["done"] / w["total"]) if w["total"] else 0
        href = prefix + posixpath.basename(w["uri"])[:-3] + "/"
        meta = f"{_mmdd(w['first'])}–{_mmdd(w['last'])} · {len(w['days'])} 天"
        if w["hours"]:
            meta += f" · {w['hours']}h"
        title = re.split(r"[：:]", w["title"], 1)
        sub = title[1].strip() if len(title) > 1 else ""
        cards.append(
            f'<a class="mls-card mls-week" href="{href}" data-first="{w["first"]}" data-last="{w["last"]}">'
            f'<span class="mls-card__n">{html.escape(w["label"])} · {meta}</span>'
            f'<span class="mls-card__title">{html.escape(_plain(title[0]))}</span>'
            + (f'<span class="mls-card__hook">{html.escape(_plain(sub))}</span>' if sub else "")
            + f'<span class="mls-progress"><span style="width:{pct}%"></span></span>'
            f'<span class="mls-card__n">已勾 {w["done"]} / {w["total"]} 项</span></a>'
        )
    return '<div class="mls-cards">\n' + "\n".join(cards) + "\n</div>"


def _plan_dates_json(plan: dict) -> str:
    """日期 -> 站点内路径，供 sprint.js 生成「今天」按钮。"""
    m = {d: w["uri"][:-3] + "/#" + d for w in plan["weeks"] for d in w["days"]}
    return '<script type="application/json" class="mls-plan-dates">' + json.dumps(m) + "</script>"


def _plan_index_md(plan: dict) -> str:
    out = [f"# {plan['h1']}", ""]
    out += _strip_rules(plan["pre"])
    out += [
        "", "## 按周", "",
        '<p class="mls-blurb">每周一页，进度是该周 <code>- [x]</code> 的数量；当天的日期标题会高亮。</p>', "",
        _week_cards(plan, ""), "", _plan_dates_json(plan), "",
    ]
    for title, lines in plan["extra"]:
        out += [f"## {title}", ""] + _strip_rules(lines) + [""]
    return "\n".join(out)


# ---------------------------------------------------------------------------
# README.md：卡片首页
# ---------------------------------------------------------------------------

def _lanes(lines: list[str]) -> list[str]:
    """「并行线」表格 -> 卡片；表格之外的文字（并行原则）原样放在后面。"""
    t = _table(lines)
    if not t:
        return lines
    head, rows, before, after = t
    col = {h: i for i, h in enumerate(head)}
    get = lambda r, name, default="": r[col[name]] if name in col and col[name] < len(r) else default
    cards = []
    for r in rows:
        share = get(r, "占比")
        pct = re.search(r"(\d+)\s*%", share)
        cards.append(
            '<div class="mls-lane" markdown>\n'
            f'<div class="mls-lane__head"><span class="mls-lane__title">{html.escape(_plain(r[0]))}</span>'
            f'<span class="mls-lane__share">{html.escape(share)}</span></div>\n'
            + (f'<div class="mls-progress"><span style="width:{pct.group(1)}%"></span></div>\n' if pct else "")
            + (f'<p class="mls-lane__who">{html.escape(_plain(get(r, "谁做")))}</p>\n' if get(r, "谁做") else "")
            + f'<p class="mls-lane__goal" markdown="span">{get(r, "目标", " · ".join(r[1:]))}</p>\n'
            "</div>"
        )
    return before + ['<div class="mls-lanes" markdown>', *cards, "</div>", ""] + after


def _home_md(plan: dict) -> str:
    h1, pre, secs = _sections(_read("README.md"))
    h1 = h1 or "omni 开源冲刺"
    kicker, _, title = h1.partition("：") if "：" in h1 else ("12 月冲刺", "", h1)

    stats, intro = [], []
    for line in _strip_rules(pre):
        m = re.match(r"^\*\*(.+?)\*\*[：:]\s*(.+)$", line.strip())
        if m:
            stats.append(
                f'<p class="mls-stat" markdown="span"><span class="mls-stat__k">{html.escape(m.group(1))}</span>'
                f"<span>{m.group(2)}</span></p>"
            )
        else:
            intro.append(line)

    out = [
        "---", "hide:", "  - navigation", "  - toc", "---", "",
        "<!-- 由 web/hooks/sprint.py 在构建时从 README.md 生成，要改内容请改 README.md -->", "",
        '<div class="mls-hero" markdown>', "",
        f'<p class="mls-kicker">{html.escape(kicker.strip())}</p>', "",
        f"# {title.strip()}", "",
    ]
    if stats:
        out += ['<div class="mls-stats" markdown>', *stats,
                '<p class="mls-stat mls-stat--today" hidden><span class="mls-stat__k">今天</span><span></span></p>',
                "</div>", ""]
    out += [l for l in intro if l.strip()] + [""]
    out += [
        "[今天的计划](plan/index.md){ .md-button .md-button--primary .mls-today-btn }",
        "[逐日计划](plan/index.md){ .md-button }",
        "[PR 追踪](prs.md){ .md-button }",
        "", "</div>", "", _plan_dates_json(plan), "",
    ]

    order = ["并行线", "@plan", "里程碑", "风险", "本地仓库"]
    skip = {"文件"}  # README 的「文件」一节就是站点导航本身
    by_title = {t: l for t, l in secs}
    blurbs = {
        "并行线": "几条线同时推进，比例是 124h 预算的大致分配。",
        "里程碑": "每个时间点要能验收的东西。",
        "风险": "落后时的取舍顺序也写在这里。",
        "本地仓库": "冲刺涉及的本地代码和资料。",
    }
    titles = [t for t in order if t == "@plan" or t in by_title]
    titles += [t for t, _ in secs if t not in order and t not in skip]
    for t in titles:
        if t == "@plan":
            if plan["weeks"]:
                out += ["## 逐日计划", "",
                        '<p class="mls-blurb">按周拆页，进度来自 PLAN.md 里已勾选的 <code>- [x]</code>。</p>', "",
                        _week_cards(plan, "plan/"), ""]
            continue
        body = _strip_rules(by_title[t])
        out += [f"## {t}", ""]
        if t in blurbs:
            out += [f'<p class="mls-blurb">{blurbs[t]}</p>', ""]
        out += (_lanes(body) if t == "并行线" else body) + [""]
    return "\n".join(out)


# ---------------------------------------------------------------------------
# 链接改写
# ---------------------------------------------------------------------------

LINK = re.compile(r"(`+)(?:.+?)\1|(!?)\[((?:[^\[\]]|\[[^\]]*\])*)\]\(<?([^)\s>]+)>?(\s+\"[^\"]*\")?\)")


def _rewrite_links(markdown: str, site_src: str) -> str:
    repo_src = _site2repo.get(site_src, site_src)
    repo_dir = posixpath.dirname(repo_src)
    site_dir = posixpath.dirname(site_src)

    def to_site(target_site: str, anchor: str) -> str:
        rel = posixpath.relpath(target_site, site_dir or ".")
        return rel + (f"#{anchor}" if anchor else "")

    def local(text: str, path: str) -> str:
        tip = html.escape(f"站外本地路径：{path}", quote=True)
        return f'<span class="mls-local" title="{tip}">{text}</span>'

    def fix(m: re.Match) -> str:
        if m.group(1):  # 行内代码，不动
            return m.group(0)
        bang, text, target, title = m.group(2), m.group(3), m.group(4), m.group(5) or ""
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:|^//", target):
            return m.group(0)
        path, _, anchor = target.partition("#")
        plan_anchor = _anchor_alias.get(anchor, anchor)
        if not path:  # 页内锚点；PLAN 拆页后可能跑到了别的页
            if repo_src == "PLAN.md" and anchor in _anchor2page:
                if _anchor2page[anchor] != site_src or plan_anchor != anchor:
                    return f"{bang}[{text}]({to_site(_anchor2page[anchor], plan_anchor)}{title})"
            return m.group(0)
        repo_target = posixpath.normpath(posixpath.join(repo_dir, path))
        if repo_target == ".." or repo_target.startswith("../"):
            return local(text, path) if not bang else m.group(0)
        if repo_target == "PLAN.md":
            page = _anchor2page.get(anchor, "plan/index.md")
            return f"{bang}[{text}]({to_site(page, plan_anchor if anchor in _anchor2page else '')}{title})"
        if repo_target in _repo2site:
            return f"{bang}[{text}]({to_site(_repo2site[repo_target], anchor)}{title})"
        return local(text, path) if not bang else m.group(0)

    out = []
    for line, in_fence in _split_fences(markdown.split("\n")):
        out.append(line if in_fence else LINK.sub(fix, line))
    return "\n".join(out)


# ---------------------------------------------------------------------------
# mkdocs hooks
# ---------------------------------------------------------------------------

def _log_dates() -> list[str]:
    d = ROOT / "log"
    names = sorted((p.name for p in d.iterdir() if DATE_FILE.match(p.name)), reverse=True) if d.is_dir() else []
    return [n[:-3] for n in names]


def _note_files() -> list[str]:
    d = ROOT / "notes"
    return sorted(f"notes/{p.name}" for p in d.glob("*.md")) if d.is_dir() else []


def _first_h1(rel: str) -> str | None:
    for line, in_fence in _split_fences(_read(rel).splitlines()):
        if not in_fence and line.startswith("# "):
            return _plain(line[2:])
    return None


def on_config(config, **kwargs):
    global ROOT, _plan
    ROOT = Path(config.config_file_path).resolve().parent.parent
    _plan = _parse_plan()
    _anchor2page.clear()
    _anchor2page.update(_plan["anchors"])
    _anchor_alias.clear()
    _anchor_alias.update(_plan["alias"])

    # 在 mkdocs.yml 的固定 nav 上补：分周页面、日期日志、没登记的新笔记
    for item in config.nav or []:
        if not isinstance(item, dict):
            continue
        (key, children), = item.items()
        if not isinstance(children, list):
            continue
        listed = {v if isinstance(v, str) else next(iter(v.values())) for v in children}
        if "plan/index.md" in listed:
            children += [{w["nav"]: w["uri"]} for w in _plan["weeks"]]
        elif "log/README.md" in listed:
            children += [{f"{_mmdd(d)} {_weekday(d)}": f"log/{d}.md"} for d in _log_dates()]
        elif any(str(v).startswith("notes/") for v in listed):
            children += [{_first_h1(n) or n: n} for n in _note_files() if n not in listed]
    return config


def on_files(files: Files, config, **kwargs):
    _repo2site.clear()
    _site2repo.clear()

    def add_real(rel: str):
        files.append(File(rel, str(ROOT), config.site_dir, config.use_directory_urls))
        _repo2site[rel] = rel
        _site2repo[rel] = rel

    def add_generated(uri: str, content: str, repo_src: str):
        f = File.generated(config, uri, content=content)
        f.edit_uri = repo_src  # 「编辑」按钮指向原文件
        files.append(f)
        _site2repo[uri] = repo_src
        _repo2site.setdefault(uri, uri)  # 允许别的页面直接链到生成页（如日志里的「当天计划」）

    if (ROOT / "prs.md").exists():
        add_real("prs.md")
    for sub in ("log", "notes"):
        d = ROOT / sub
        if not d.is_dir():
            continue
        for p in sorted(d.iterdir()):
            if p.suffix == ".md" or p.suffix.lower() in ASSET_EXT:
                add_real(f"{sub}/{p.name}")
    if "log/README.md" in _repo2site:
        _repo2site["log"] = "log/README.md"

    _repo2site["README.md"] = "index.md"
    _repo2site["PLAN.md"] = "plan/index.md"
    add_generated("plan/index.md", _plan_index_md(_plan), "PLAN.md")
    for w in _plan["weeks"]:
        add_generated(w["uri"], _week_md(w), "PLAN.md")
    add_generated("index.md", _home_md(_plan), "README.md")
    return files


LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s")


def _loosen_lists(markdown: str) -> str:
    """GitHub 允许列表紧跟在段落行后面（PLAN.md 里很多这样写），Python-Markdown 要求中间有空行，
    否则整段会糊成一行。这里在渲染前补一个空行，原文件不动。"""
    out, prev, prev_fence = [], "", True
    for line, in_fence in _split_fences(markdown.split("\n")):
        if (not in_fence and not prev_fence and LIST_ITEM.match(line) and prev.strip()
                and not LIST_ITEM.match(prev) and not prev.startswith((" ", "\t", "|", "<", "#"))):
            out.append("")
        out.append(line)
        prev, prev_fence = line, in_fence
    return "\n".join(out)


def on_page_markdown(markdown: str, page, config, files, **kwargs):
    uri = page.file.src_uri
    markdown = _loosen_lists(markdown)
    m = DATE_FILE.match(posixpath.basename(uri))
    if uri.startswith("log/") and m:
        date = m.group(1)
        lines = markdown.split("\n")
        has_h1 = any(l.startswith("# ") for l, f in _split_fences(lines) if not f)
        head = [] if has_h1 else [f"# {date} {_weekday(date)}", ""]
        if date in _anchor2page:
            plan_link = posixpath.relpath(_anchor2page[date], "log")
            head += [f"[当天计划 →]({plan_link}#{date}){{ .mls-daylink }}", ""]
        if has_h1:  # 插到原 H1 后面
            i = next(i for i, l in enumerate(lines) if l.startswith("# "))
            lines[i + 1:i + 1] = [""] + head
        else:
            lines = head + lines
        markdown = "\n".join(lines)
    elif uri == "log/README.md":
        dates = _log_dates()
        items = [f"- [{d} {_weekday(d)}]({d}.md)" for d in dates] or ["还没有日志。在 `log/` 下新建 `YYYY-MM-DD.md` 后重新构建，就会出现在这里和左侧导航。"]
        markdown += "\n\n## 全部日志\n\n" + "\n".join(items) + "\n"
    return _rewrite_links(markdown, uri)
