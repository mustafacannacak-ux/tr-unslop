#!/usr/bin/env python3
"""Türkçe ritim, cümle uzunluğu varyasyonu (burstiness CoV) ve sözcük çeşitliliği ölçer."""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from typing import Any

if __package__:
    from ._prose import (
        BAGLAMLAR,
        baglam_dogrula,
        bulgu,
        cumleler,
        duz_yazi_gorunumu,
        paragraflar,
        sozcukler,
        tr_kucuk,
        utf8_konsol_ayarla,
    )
else:
    import pathlib

    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from _prose import (
        BAGLAMLAR,
        baglam_dogrula,
        bulgu,
        cumleler,
        duz_yazi_gorunumu,
        paragraflar,
        sozcukler,
        tr_kucuk,
        utf8_konsol_ayarla,
    )

MIS_RE = re.compile(r"\b\w+(?:mış|miş|muş|müş)(?:t[ıiuü]r|t[ıiuü])?\b", re.IGNORECASE)


def ritim_tara(metin: str, baglam: str = "genel") -> tuple[dict[str, Any], list[dict[str, object]]]:
    """Ritim metriklerini hesaplar ve mekanik tekdüzelik varsa bulgu üretir."""
    secili_baglam = baglam_dogrula(baglam)
    gorunum = duz_yazi_gorunumu(metin)
    cumle_list = cumleler(gorunum.duz_yazi)
    par_list = paragraflar(gorunum.duz_yazi)
    soz_list = sozcukler(gorunum.duz_yazi)
    kucuk_soz = [tr_kucuk(s) for s in soz_list]

    cumle_uzunluklari = [len(sozcukler(c)) for c in cumle_list]
    if cumle_uzunluklari:
        ort_uzunluk = round(statistics.mean(cumle_uzunluklari), 2)
        en_kisa = min(cumle_uzunluklari)
        en_uzun = max(cumle_uzunluklari)
    else:
        ort_uzunluk = 0.0
        en_kisa = 0
        en_uzun = 0

    cov = 0.0
    if len(cumle_uzunluklari) >= 4 and ort_uzunluk > 0:
        cov = round(statistics.pstdev(cumle_uzunluklari) / statistics.mean(cumle_uzunluklari), 3)

    ttr = round(len(set(kucuk_soz)) / len(kucuk_soz), 3) if kucuk_soz else 0.0
    mis_sayisi = len(MIS_RE.findall(gorunum.duz_yazi))

    metrikler: dict[str, Any] = {
        "karakter_sayisi": len(gorunum.norm),
        "sozcuk_sayisi": len(soz_list),
        "paragraf_sayisi": len(par_list),
        "cumle_sayisi": len(cumle_list),
        "ortalama_cumle_uzunlugu": ort_uzunluk,
        "en_kisa_cumle": en_kisa,
        "en_uzun_cumle": en_uzun,
        "burstiness_cov": cov,
        "sozcuk_cesitliligi_ttr": ttr,
        "kanitsallik_mis_sayisi": mis_sayisi,
        "yer_tutucu_sayisi": len(gorunum.yer_tutucular),
        "yer_tutucular": gorunum.yer_tutucular,
    }

    bulgular: list[dict[str, object]] = []
    if len(cumle_uzunluklari) >= 4 and cov < 0.35:
        if secili_baglam == "akademik":
            bulgular.append(
                bulgu(
                    "BILGI",
                    "ritim",
                    "dusuk_burstiness_akademik",
                    f"CoV={cov}",
                    f"[Akademik bağlamda olağan] Cümle uzunluğu varyasyonu düşük (CoV={cov} < 0.35).",
                    "Okunabilirliği artırmak için aralarda kısa özet cümleleri kullanabilirsin.",
                )
            )
        else:
            bulgular.append(
                bulgu(
                    "P2",
                    "ritim",
                    "dusuk_burstiness",
                    f"CoV={cov}",
                    f"Cümle uzunlukları fazla tekdüze (CoV={cov} < 0.35; hedef >= 0.40).",
                    "Kısa ve net cümlelerle (3-6 sözcük) ulaçlı uzun cümleleri (18-26 sözcük) birlikte kullan.",
                )
            )

    return metrikler, bulgular


def main(argv: list[str] | None = None) -> int:
    utf8_konsol_ayarla()
    parser = argparse.ArgumentParser(description="Türkçe ritim ve burstiness ölçer.")
    kaynak = parser.add_mutually_exclusive_group()
    kaynak.add_argument("--metin", type=str, help="Doğrudan taranacak metin.")
    kaynak.add_argument("--dosya", type=str, help="UTF-8 metin dosyası yolu.")
    parser.add_argument(
        "--baglam",
        choices=list(BAGLAMLAR),
        default="genel",
        help="Yazım bağlamı (varsayılan: genel).",
    )
    args = parser.parse_args(argv)

    if args.metin is not None:
        metin = args.metin
    elif args.dosya:
        with open(args.dosya, encoding="utf-8") as fh:
            metin = fh.read()
    else:
        metin = sys.stdin.read()

    metrikler, bulgular = ritim_tara(metin, baglam=args.baglam)
    print(json.dumps({"metrikler": metrikler, "bulgular": bulgular}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
