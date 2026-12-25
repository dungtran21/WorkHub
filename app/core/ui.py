from app import family_safe, s_defender

SERVICE_INFO = {s.SLUG: s.INFO for s in (family_safe, s_defender)}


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
<link rel="stylesheet" href="/static/style.css"></head>
<body class="{slug or ''}">
<div class="layout">{sidebar}<main><h1>{title}</h1>{body}</main></div>
</body>
</html>"""