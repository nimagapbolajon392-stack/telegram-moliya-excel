import json

from openpyxl import load_workbook

from tg_moliya.excel import excelga_yoz, oylik_jamlar
from tg_moliya.parser import eksportni_oqi, summani_top, xabarni_tahlil_qil


def xabar(matn, sana="2026-11-05T10:00:00"):
    return {"type": "message", "date": sana, "from": "Habibullo", "text": matn}


def test_summa_formatlari():
    assert summani_top("150 000 so'm")[0] == 150_000
    assert summani_top("150.000")[0] == 150_000
    assert summani_top("1,5 mln")[0] == 1_500_000
    assert summani_top("200k taksi")[0] == 200_000
    assert summani_top("50 ming non")[0] == 50_000


def test_turini_aniqlash():
    assert xabarni_tahlil_qil(xabar("Oylik tushdi 5 000 000")).turi == "Kirim"
    assert xabarni_tahlil_qil(xabar("Xarajat: benzin 120 000")).turi == "Chiqim"
    assert xabarni_tahlil_qil(xabar("+300000 Akmal qaytardi")).turi == "Kirim"
    assert xabarni_tahlil_qil(xabar("-45000 obed")).turi == "Chiqim"


def test_moliyaviy_bolmagan_xabarlar_otkaziladi():
    assert xabarni_tahlil_qil(xabar("Salom, ertaga uchrashamiz")) is None
    assert xabarni_tahlil_qil(xabar("Soat 15 da kelaman")) is None
    assert xabarni_tahlil_qil({"type": "service", "date": "2026-11-05T10:00:00"}) is None


def test_matn_bolaklar_royxati():
    x = xabar([{"type": "bold", "text": "Kirim"}, ": 2 mln"])
    assert xabarni_tahlil_qil(x).summa == 2_000_000


def test_toliq_jarayon(tmp_path):
    eksport = tmp_path / "result.json"
    eksport.write_text(json.dumps({"messages": [
        xabar("Oylik tushdi 5 000 000", "2026-10-01T09:00:00"),
        xabar("Xarajat: ijara 2 000 000", "2026-10-03T12:00:00"),
        xabar("Salom!", "2026-10-04T12:00:00"),
        xabar("-150000 bozor", "2026-11-02T18:00:00"),
    ]}), encoding="utf-8")

    yozuvlar = eksportni_oqi(eksport)
    assert len(yozuvlar) == 3
    jamlar = oylik_jamlar(yozuvlar)
    assert jamlar["2026-10"] == {"Kirim": 5_000_000, "Chiqim": 2_000_000}
    assert jamlar["2026-11"]["Chiqim"] == 150_000

    fayl = excelga_yoz(yozuvlar, tmp_path / "h.xlsx")
    wb = load_workbook(fayl)
    assert wb["Amallar"].max_row == 4
    assert wb["Oylik hisobot"]["A4"].value == "JAMI"
