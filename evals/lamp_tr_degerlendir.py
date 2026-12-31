#!/usr/bin/env python3
"""LAMP-TR önce/sonra değerlendirme raporu (Chakrabarty vd., CHI 2025 yaklaşımı).

Otomatik slop puanı düşüşünü, korunum durumunu, stilometri değişimini (MATTR-50,
bağlaç yoğunluğu, burstiness CoV) ve varsa insan kör değerlendirme puanlarını
yan yana raporlar; "tarayıcıyı kandırma" (Goodhart) riskini görünür kılar.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from tr_unslop._prose import utf8_konsol_ayarla  # noqa: E402
from tr_unslop.cli import analiz_et  # noqa: E402
from tr_unslop.validate_preservation import korunum_dogrula  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    utf8_konsol_ayarla()
    parser = argparse.ArgumentParser(description="LAMP-TR önce/sonra yeniden yazım değerlendiricisi.")
    parser.add_argument(
        "--dosya",
        type=str,
        default=str(KOK / "evals" / "lamp_tr_ornekler.json"),
    )
    args = parser.parse_args(argv)

    ornekler: list[dict[str, Any]] = json.loads(
        pathlib.Path(args.dosya).read_text(encoding="utf-8")
    )

    print("### LAMP-TR Önce/Sonra Değerlendirme Özeti\n")
    print("| ID | Bağlam | Önce | Sonra | Δ Puan | CoV (Ö→S) | MATTR-50 (Ö→S) | Korunum | İnsan Puanı |")
    print("| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")

    sorunlu = 0
    for o in ornekler:
        once = analiz_et(o["once"], baglam=o["baglam"])
        sonra = analiz_et(o["sonra"], baglam=o["baglam"])
        kor = korunum_dogrula(o["once"], o["sonra"])
        fark = sonra["slop_puani"] - once["slop_puani"]
        ins = o.get("insan_degerlendirme", {})
        dolu_puanlar = [
            ins[k] for k in ("akicilik", "dogallik", "anlam_sadakati", "ton_uyumu")
            if isinstance(ins.get(k), (int, float))
        ]
        insan_str = f"{sum(dolu_puanlar)/len(dolu_puanlar):.2f}/5" if dolu_puanlar else "bekliyor"
        if sonra["slop_puani"] > once["slop_puani"]:
            sorunlu += 1
        print(
            f"| `{o['id']}` | `{o['baglam']}` | {once['slop_puani']} | {sonra['slop_puani']} | "
            f"{fark:+d} | {once['metrikler']['burstiness_cov']}→{sonra['metrikler']['burstiness_cov']} | "
            f"{once['metrikler']['mattr_50']}→{sonra['metrikler']['mattr_50']} | "
            f"`{kor['durum']}` | {insan_str} |"
        )

    print(
        "\n> Not: `insan_degerlendirme` alanları boşken bu rapor yalnızca otomatik "
        "slop, stilometri ve korunum farkını gösterir; tam LAMP-TR doğrulaması için "
        "etiketsiz insan puanları (1-5) eklenmelidir."
    )
    return 1 if sorunlu else 0


if __name__ == "__main__":
    raise SystemExit(main())
