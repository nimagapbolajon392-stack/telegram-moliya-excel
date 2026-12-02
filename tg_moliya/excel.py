"""Yozuvlarni Excel faylga yozish: barcha amallar va oylik hisobot."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .parser import Yozuv

SARLAVHA = Font(bold=True, color="FFFFFF")
SARLAVHA_FON = PatternFill("solid", fgColor="2F5496")
SUMMA_FORMAT = '#,##0 "so\'m"'


def _sarlavha(ws, ustunlar: list[str], kengliklar: list[int]) -> None:
    ws.append(ustunlar)
    for i, (nom, kenglik) in enumerate(zip(ustunlar, kengliklar), start=1):
        c = ws.cell(row=1, column=i)
        c.font, c.fill = SARLAVHA, SARLAVHA_FON
        c.alignment = Alignment(horizontal="center")
        ws.column_dimensions[get_column_letter(i)].width = kenglik
    ws.freeze_panes = "A2"


def excelga_yoz(yozuvlar: list[Yozuv], fayl: str | Path) -> Path:
    wb = Workbook()

    # 1-varaq: barcha amallar
    ws = wb.active
    ws.title = "Amallar"
    _sarlavha(ws, ["Sana", "Turi", "Summa", "Izoh", "Kim yozgan"], [18, 10, 18, 60, 18])
    for y in yozuvlar:
        ws.append([y.sana, y.turi, y.summa, y.izoh, y.muallif])
    for qator in ws.iter_rows(min_row=2):
        qator[0].number_format = "DD.MM.YYYY HH:MM"
        qator[2].number_format = SUMMA_FORMAT
        qator[3].alignment = Alignment(wrap_text=True, vertical="top")
    oxirgi = ws.max_row
    ws.auto_filter.ref = f"A1:E{oxirgi}"

    # 2-varaq: oylik hisobot (formulalar bilan, Amallar varag'iga bog'langan)
    hs = wb.create_sheet("Oylik hisobot")
    _sarlavha(hs, ["Oy", "Kirim", "Chiqim", "Qoldiq"], [12, 18, 18, 18])
    oylar = sorted({(y.sana.year, y.sana.month) for y in yozuvlar})
    for qator_n, (yil, oy) in enumerate(oylar, start=2):
        boshi = f"DATE({yil},{oy},1)"
        oxiri = f"EDATE({boshi},1)"
        shart = f'Amallar!$A:$A,">="&{boshi},Amallar!$A:$A,"<"&{oxiri}'
        hs.cell(row=qator_n, column=1, value=f"{yil}-{oy:02d}")
        hs.cell(row=qator_n, column=2, value=f'=SUMIFS(Amallar!$C:$C,Amallar!$B:$B,"Kirim",{shart})')
        hs.cell(row=qator_n, column=3, value=f'=SUMIFS(Amallar!$C:$C,Amallar!$B:$B,"Chiqim",{shart})')
        hs.cell(row=qator_n, column=4, value=f"=B{qator_n}-C{qator_n}")
    jami = len(oylar) + 2
    hs.cell(row=jami, column=1, value="JAMI").font = Font(bold=True)
    for ustun in "BCD":
        c = hs[f"{ustun}{jami}"]
        c.value = f"=SUM({ustun}2:{ustun}{jami - 1})"
        c.font = Font(bold=True)
    for qator in hs.iter_rows(min_row=2, min_col=2, max_col=4):
        for c in qator:
            c.number_format = SUMMA_FORMAT

    fayl = Path(fayl)
    wb.save(fayl)
    return fayl


def oylik_jamlar(yozuvlar: list[Yozuv]) -> dict[str, dict[str, float]]:
    """Terminalda ko'rsatish uchun oylik kirim/chiqim yig'indisi."""
    natija: dict[str, dict[str, float]] = defaultdict(lambda: {"Kirim": 0.0, "Chiqim": 0.0})
    for y in yozuvlar:
        natija[f"{y.sana.year}-{y.sana.month:02d}"][y.turi] += y.summa
    return dict(sorted(natija.items()))
