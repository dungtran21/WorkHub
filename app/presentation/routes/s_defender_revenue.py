from html import escape

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse

from app.application.s_defender.revenue_service import import_revenues, list_revenues
from app.domain.exceptions import ValidationError
from app.presentation.layout import button, page

router = APIRouter()
URL = "/s-defender/revenue"


@router.get(URL, response_class=HTMLResponse)
def show():
    items = list_revenues()
    table = "".join(
        f"<tr><td>{i.month:%m/%Y}</td><td align='right'>{i.amount:,}</td>"
        f"<td>{escape(i.note or '')}</td></tr>"
        for i in items
    )
    total = sum(i.amount for i in items)
    body = f"""
<form method="post" action="{URL}" enctype="multipart/form-data">
  <input type="file" name="file" accept=".xlsx" required>
  {button("Nhập từ Excel")}
</form>
<p>Tháng đã có sẽ được ghi đè bằng số trong file.</p>
<table border="1" cellpadding="8" style="border-collapse: collapse">
<tr><th>Tháng</th><th>Doanh thu (VNĐ)</th><th>Ghi chú</th></tr>
{table}
</table>
<p><b>Tổng: {total:,} VNĐ</b></p>
<p>{button("← Quay lại", "ghost", href="/s-defender")}</p>"""
    return page("S-Defender: Doanh thu", body)


@router.post(URL)
def upload(file: UploadFile = File(...)):
    try:
        import_revenues(file.file.read())
    except ValidationError as exc:
        raise HTTPException(400, exc.detail)
    return RedirectResponse(URL, status_code=303)
