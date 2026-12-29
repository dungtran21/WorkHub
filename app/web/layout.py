from app.services import SERVICE_INFO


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
<link rel="stylesheet" href="/static/style.css?v=11"></head>
<body class="{slug or ''}">
<div class="layout">{sidebar}<main>
<a class="logout" href="/logout">Đăng xuất</a>
<h1>{title}</h1>{body}</main></div>
</body>
</html>"""


def cards(items):
    links = "".join(f'<a class="card" href="{url}">{label}</a>' for url, label in items)
    return f'<div class="cards">{links}</div>'


def options(values, selected):
    return "".join(
        f'<option {"selected" if v == selected else ""}>{v}</option>' for v in values
    )
