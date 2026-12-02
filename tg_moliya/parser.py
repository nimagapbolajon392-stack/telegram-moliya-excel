"""Telegram eksport (result.json) faylidan moliyaviy yozuvlarni ajratib olish."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

# Kirim (daromad) va chiqim (xarajat)ni bildiruvchi so'zlar
KIRIM_SOZLAR = ("kirim", "tushdi", "daromad", "oylik", "keldi", "приход", "доход", "поступ", "+")
CHIQIM_SOZLAR = ("chiqim", "xarajat", "to'lov", "tolov", "sotib", "berdim", "расход", "оплата", "трата", "-")

# 150000, 150 000, 150.000, 1,5 mln, 200k, 50 ming kabi summalar
SUMMA_RE = re.compile(
    r"(?P<belgi>[+-])?\s*(?P<son>\d{1,3}(?:[ .,]\d{3})+|\d+(?:[.,]\d+)?)\s*"
    r"(?P<birlik>mln|million|млн|ming|минг|тыс|k|к)?\b",
    re.IGNORECASE,
)

KOPAYTIRUVCHI = {
    "mln": 1_000_000, "million": 1_000_000, "млн": 1_000_000,
    "ming": 1_000, "минг": 1_000, "тыс": 1_000, "k": 1_000, "к": 1_000,
}


@dataclass
class Yozuv:
    sana: datetime
    turi: str          # "Kirim" yoki "Chiqim"
    summa: float
    izoh: str
    muallif: str


def _matn(xabar: dict) -> str:
    """Telegram xabaridagi matnni (oddiy satr yoki bo'laklar ro'yxati) bitta satrga yig'adi."""
    text = xabar.get("text", "")
    if isinstance(text, list):
        return "".join(t if isinstance(t, str) else t.get("text", "") for t in text)
    return text or ""


def _sonni_oqi(son: str, birlik: str | None) -> float:
    if re.fullmatch(r"\d{1,3}(?:[ .,]\d{3})+", son):
        qiymat = float(re.sub(r"[ .,]", "", son))
    else:
        qiymat = float(son.replace(",", "."))
    if birlik:
        qiymat *= KOPAYTIRUVCHI.get(birlik.lower(), 1)
    return qiymat


def summani_top(matn: str) -> tuple[float, str | None] | None:
    """Matndagi eng katta summani va uning oldidagi belgini (+/-) qaytaradi."""
    eng_katta = None
    for m in SUMMA_RE.finditer(matn):
        qiymat = _sonni_oqi(m.group("son"), m.group("birlik"))
        if eng_katta is None or qiymat > eng_katta[0]:
            eng_katta = (qiymat, m.group("belgi"))
    return eng_katta


def turini_aniqla(matn: str, belgi: str | None) -> str | None:
    if belgi == "+":
        return "Kirim"
    if belgi == "-":
        return "Chiqim"
    kichik = matn.lower()
    if any(s in kichik for s in KIRIM_SOZLAR if len(s) > 1):
        return "Kirim"
    if any(s in kichik for s in CHIQIM_SOZLAR if len(s) > 1):
        return "Chiqim"
    return None


def xabarni_tahlil_qil(xabar: dict, minimal_summa: float = 100) -> Yozuv | None:
    if xabar.get("type") != "message":
        return None
    matn = _matn(xabar).strip()
    if not matn:
        return None
    topildi = summani_top(matn)
    if not topildi or topildi[0] < minimal_summa:
        return None
    summa, belgi = topildi
    turi = turini_aniqla(matn, belgi)
    if turi is None:
        return None
    return Yozuv(
        sana=datetime.fromisoformat(xabar["date"]),
        turi=turi,
        summa=summa,
        izoh=matn,
        muallif=xabar.get("from") or "",
    )


def eksportni_oqi(fayl: str | Path, minimal_summa: float = 100) -> list[Yozuv]:
    with open(fayl, encoding="utf-8") as f:
        data = json.load(f)
    xabarlar = data.get("messages", [])
    yozuvlar = [y for x in xabarlar if (y := xabarni_tahlil_qil(x, minimal_summa))]
    return sorted(yozuvlar, key=lambda y: y.sana)
