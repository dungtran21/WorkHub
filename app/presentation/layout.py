from html import escape

from app.domain.services import SERVICE_INFO


def button(label, variant="primary", href=None, small=False, attrs=""):
    """Nút dùng chung. variant: primary, ghost, danger. Có href thì là link.

    label và attrs được chèn thẳng vào HTML: dữ liệu người dùng nhập phải escape trước.
    """
    css = "btn"
    if variant != "primary":
        css += f" btn-{variant}"
    if small:
        css += " btn-sm"
    if href:
        return f'<a class="{css}" href="{href}" {attrs}>{label}</a>'
    return f'<button class="{css}" {attrs}>{label}</button>'


def _field(control, label, css):
    if not label:
        return control
    return f'<label class="field {css}">{label}{control}</label>'


def input_field(name, label="", value="", css="", attrs=""):
    """Ô nhập một dòng dùng chung. value được escape sẵn."""
    control = f'<input class="input" name="{name}" value="{escape(value or "")}" {attrs}>'
    return _field(control, label, css)


def textarea_field(name, label="", value="", css="", attrs=""):
    """Ô nhập nhiều dòng dùng chung. value được escape sẵn."""
    control = f'<textarea class="input" name="{name}" {attrs}>{escape(value or "")}</textarea>'
    return _field(control, label, css)


def select_field(name, label="", values=(), selected="", css="", attrs="", placeholder=""):
    """Ô chọn dùng chung. placeholder là dòng trống đầu tiên, nếu cần."""
    first = f'<option value="">{placeholder}</option>' if placeholder else ""
    control = f'<select class="input" name="{name}" {attrs}>{first}{options(values, selected)}</select>'
    return _field(control, label, css)


def page(title, body, slug=None, active=None):
    sidebar = ""
    if slug:
        info = SERVICE_INFO[slug]
        links = "".join(
            f'<a class="{"active" if key == active else ""}" href="/{slug}/{key}">{label}</a>'
            for key, label in info["menu"].items()
        )
        sidebar = f'<aside><h2>{info["name"]}</h2>{links}<a href="/">← Đổi dịch vụ</a></aside>'
    return f"""<!doctype html>
<html lang="vi">
<head><meta charset="utf-8"><title>{title}</title>
<link rel="stylesheet" href="/static/style.css?v=11">
<link rel="stylesheet" href="/static/button.css?v=1">
<link rel="stylesheet" href="/static/form.css?v=1">
<style>
/* bỏ lề của main để thanh tiêu đề chạy liền từ sidebar đến mép phải */
.layout > main{{padding:0 0 16px;margin-top:0;margin-right:0;max-width:none;min-width:0}}
.topbar{{display:flex;align-items:center;justify-content:space-between;gap:16px;
  padding:14px 24px;background:#fff;border-bottom:1px solid #e1e5f0;
  box-shadow:0 2px 8px rgba(20,30,80,.05)}}
.topbar h1{{margin:0;font-size:22px}}
.content{{padding:16px 24px 0}}
.layout > main{{background:#e9ecf5}}
</style></head>
<body class="{slug or ''}">
<div class="layout">{sidebar}<main>
<header class="topbar"><h1>{title}</h1>{button("Đăng xuất", "ghost", href="/logout")}</header>
<div class="content">{body}</div></main></div>
</body>
</html>"""


def cards(items):
    links = "".join(f'<a class="card" href="{url}">{label}</a>' for url, label in items)
    return f'<div class="cards">{links}</div>'


def options(values, selected):
    return "".join(
        f'<option {"selected" if v == selected else ""}>{v}</option>' for v in values
    )
