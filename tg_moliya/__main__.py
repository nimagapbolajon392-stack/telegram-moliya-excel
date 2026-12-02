"""Ishlatish:  python -m tg_moliya result.json -o hisobot.xlsx"""

import argparse
import sys

from .excel import excelga_yoz, oylik_jamlar
from .parser import eksportni_oqi


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Telegram chatidagi moliyaviy xabarlarni Excel'ga o'tkazadi.")
    p.add_argument("eksport", help="Telegram Desktop eksport qilgan result.json fayli")
    p.add_argument("-o", "--chiqish", default="hisobot.xlsx", help="Natija Excel fayli (standart: hisobot.xlsx)")
    p.add_argument("--min", type=float, default=100, help="Bundan kichik summalar hisobga olinmaydi (standart: 100)")
    a = p.parse_args(argv)

    yozuvlar = eksportni_oqi(a.eksport, a.min)
    if not yozuvlar:
        print("Moliyaviy xabar topilmadi.", file=sys.stderr)
        return 1
    fayl = excelga_yoz(yozuvlar, a.chiqish)

    print(f"{len(yozuvlar)} ta yozuv topildi → {fayl}")
    for oy, j in oylik_jamlar(yozuvlar).items():
        print(f"  {oy}:  kirim {j['Kirim']:>14,.0f}   chiqim {j['Chiqim']:>14,.0f}   qoldiq {j['Kirim'] - j['Chiqim']:>14,.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
