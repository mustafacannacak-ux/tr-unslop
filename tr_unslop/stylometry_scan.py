#!/usr/bin/env python3
"""Hafif Türkçe stilometri tarayıcısı (sıfır bağımlılık).

Sözlük dışı veya klişesiz yapay zekâ metinlerinde görülebilen üslup
tekdüzeleşmesini (Homogenizing Effect, arXiv:2508.01491) düşük yanlış alarm
riskiyle (Liang vd., 2023) ölçer:
  - `mattr_50`: 50 sözcüklük kayan pencere sözcük çeşitliliği (MATTR)
  - `baglac_yogunlugu_100`: 100 sözcük başına söylem bağlacı/geçiş sayısı
  - `cumle_basi_cesitliligi`: Benzersiz cümle açılış oranı
  - `paragraf_uzunluk_cov`: Uzun paragrafların (`>= 25` sözcük) uzunluk CoV'u
  - `ek_cesitliligi_entropi`: Uzun sözcüklerin son 3 harf Shannon entropisi
    (yalnızca telemetri; ceza üretmez)

Not: Stilometri bulguları asla `P0` üretmez; yalnızca `P2` veya bağlama göre
`BILGI` seviyesinde gözlem verir.
"""

from __future__ import annotations

import argparse
import collections
import json
import math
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

# Çok sözcüklü ifadeler önce eşleşsin diye uzunluğa göre sıralı söylem bağlaçları
SOYLEM_BAGLACLARI: tuple[str, ...] = (
    "bununla birlikte",
    "buna ek olarak",
    "diğer yandan",
    "buna karşın",
    "ikinci olarak",
    "sonuç olarak",
    "bu nedenle",
    "öte yandan",
    "ilk olarak",
    "son olarak",
    "dolayısıyla",
    "kısacası",
    "nitekim",
    "üstelik",
    "özetle",
    "ayrıca",
    "ancak",
    "fakat",
)

_SOYLEM_BAGLAC_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(b) for b in SOYLEM_BAGLACLARI) + r")\b",
    re.IGNORECASE,
)


def _mattr(soz_list: list[str], pencere: int = 50) -> float:
    """Kayan pencereli sözcük çeşitliliği (MATTR)."""
    n = len(soz_list)
    if n == 0:
        return 0.0
    if n < pencere:
        return round(len(set(soz_list)) / n, 3)

    sayac: collections.Counter[str] = collections.Counter(soz_list[:pencere])
    toplam = len(sayac) / pencere
    pencere_sayisi = n - pencere + 1
    for i in range(1, pencere_sayisi):
        eski = soz_list[i - 1]
        yeni = soz_list[i + pencere - 1]
        sayac[eski] -= 1
        if sayac[eski] == 0:
            del sayac[eski]
        sayac[yeni] += 1
        toplam += len(sayac) / pencere
    return round(toplam / pencere_sayisi, 3)


def _acilis_kumesi_var_mi(acilislar: list[str], soz: str, adet: int = 4, pencere: int = 8) -> bool:
    """Aynı açılış `pencere` ardışık cümlede en az `adet` kez geçiyor mu?"""
    konumlar = [i for i, a in enumerate(acilislar) if a == soz]
    return any(b - a < pencere for a, b in zip(konumlar, konumlar[adet - 1 :]))


def _ek_entropi(soz_list: list[str]) -> float:
    """En az 6 harfli sözcüklerin son 3 harf (ek yüzeyi) Shannon entropisi."""
    sonlar = [s[-3:] for s in soz_list if len(s) >= 6 and s.isalpha()]
    if not sonlar:
        return 0.0
    sayac = collections.Counter(sonlar)
    toplam = len(sonlar)
    ent = -sum((c / toplam) * math.log2(c / toplam) for c in sayac.values())
    return round(ent, 3)


def stilometri_tara(metin: str, baglam: str = "genel") -> tuple[dict[str, Any], list[dict[str, object]]]:
    """Metin üzerinde hafif Türkçe stilometri metrikleri ve muhafazakâr bulgular üretir."""
    secili_baglam = baglam_dogrula(baglam)
    gorunum = duz_yazi_gorunumu(metin)
    duz = gorunum.duz_yazi
    soz_ham = sozcukler(duz)
    kucuk_soz = [tr_kucuk(s) for s in soz_ham]
    soz_say = len(kucuk_soz)

    mattr_50 = _mattr(kucuk_soz, pencere=50)
    baglac_eslesmeler = _SOYLEM_BAGLAC_RE.findall(tr_kucuk(gorunum.alintisiz))
    baglac_yogunlugu_100 = round((len(baglac_eslesmeler) / soz_say) * 100.0, 2) if soz_say else 0.0

    cumle_list = cumleler(duz)
    acilislar: list[str] = []
    for c in cumle_list:
        cs = sozcukler(c)
        if cs:
            acilislar.append(tr_kucuk(cs[0]))
    cumle_say = len(acilislar)
    cumle_basi_cesitliligi = (
        round(len(set(acilislar)) / cumle_say, 3) if cumle_say >= 1 else 0.0
    )

    uzun_par_uzunluklari = [
        len(sozcukler(p)) for p in paragraflar(duz) if len(sozcukler(p)) >= 25
    ]
    paragraf_uzunluk_cov: float | None = None
    if len(uzun_par_uzunluklari) >= 4:
        ort = statistics.mean(uzun_par_uzunluklari)
        if ort > 0:
            paragraf_uzunluk_cov = round(statistics.pstdev(uzun_par_uzunluklari) / ort, 3)

    ek_cesitliligi_entropi = _ek_entropi(kucuk_soz)

    metrikler: dict[str, Any] = {
        "mattr_50": mattr_50,
        "baglac_yogunlugu_100": baglac_yogunlugu_100,
        "cumle_basi_cesitliligi": cumle_basi_cesitliligi,
        "paragraf_uzunluk_cov": paragraf_uzunluk_cov,
        "ek_cesitliligi_entropi": ek_cesitliligi_entropi,
    }

    bulgular: list[dict[str, object]] = []

    # 1. Düşük kayan pencere sözcük çeşitliliği (MATTR-50)
    if soz_say >= 120:
        if secili_baglam in ("teknik", "akademik"):
            if mattr_50 < 0.56:
                bulgular.append(
                    bulgu(
                        "BILGI",
                        "stilometri",
                        "dusuk_mattr",
                        f"MATTR-50={mattr_50}",
                        f"[{secili_baglam.capitalize()} bağlamda olağan] Sözcük çeşitliliği düşük (MATTR-50={mattr_50} < 0.56).",
                        "Terim tutarlılığı gerekmiyorsa yinelenen sözcükleri çeşitlendirebilirsin.",
                    )
                )
        elif mattr_50 < 0.62:
            bulgular.append(
                bulgu(
                    "P2",
                    "stilometri",
                    "dusuk_mattr",
                    f"MATTR-50={mattr_50}",
                    f"Kayan pencereli sözcük çeşitliliği düşük (MATTR-50={mattr_50} < 0.62).",
                    "Aynı kök ve dolgu ifadelerini azaltıp somut, özgül sözcükler kullan.",
                )
            )

    # 2. Yüksek söylem bağlacı / geçiş yoğunluğu
    if soz_say >= 120:
        if secili_baglam == "akademik":
            if baglac_yogunlugu_100 >= 6.0:
                bulgular.append(
                    bulgu(
                        "BILGI",
                        "stilometri",
                        "yuksek_baglac_yogunlugu",
                        f"{baglac_yogunlugu_100}/100 sözcük",
                        f"[Akademik bağlamda olağan] Geçiş bağlacı yoğunluğu yüksek ({baglac_yogunlugu_100}/100 >= 6.0).",
                        "Anlatım akışını zorlamayan bağlaçların bir kısmını ulaç veya doğrudan geçişle sadeleştirebilirsin.",
                    )
                )
        elif baglac_yogunlugu_100 >= 4.5:
            bulgular.append(
                bulgu(
                    "P2",
                    "stilometri",
                    "yuksek_baglac_yogunlugu",
                    f"{baglac_yogunlugu_100}/100 sözcük",
                    f"Söylem bağlacı yoğunluğu yüksek ({baglac_yogunlugu_100}/100 >= 4.5).",
                    "'Ancak', 'ayrıca', 'sonuç olarak' gibi bağlaçları azaltıp cümleleri doğrudan birbirine bağla.",
                )
            )

    # 3. Tekrarlı cümle başlangıcı
    if cumle_say >= 6:
        acilis_sayac = collections.Counter(acilislar)
        en_sik_soz, en_sik_adet = acilis_sayac.most_common(1)[0]
        # Uzun metinde sık bir sözcüğün 4 kez açılış olması doğaldır: cümlelerin en az
        # %20'si ya da yerel bir yığılma aranır; çeşitlilik 20 cümlelik pencereyle ölçülür.
        yaygin = en_sik_adet >= max(4, math.ceil(cumle_say * 0.2))
        yigilma = any(
            _acilis_kumesi_var_mi(acilislar, s) for s, adet in acilis_sayac.items() if adet >= 4
        )
        if yaygin or yigilma or _mattr(acilislar, pencere=20) < 0.45:
            bulgular.append(
                bulgu(
                    "P2",
                    "stilometri",
                    "tekrarli_cumle_baslangici",
                    f"'{en_sik_soz}'×{en_sik_adet} (çeşitlilik={cumle_basi_cesitliligi})",
                    (
                        f"Cümle açılışları tekdüze: '{en_sik_soz}' {en_sik_adet} kez tekrarlanmış "
                        f"(çeşitlilik={cumle_basi_cesitliligi})."
                    ),
                    "Bazı cümleleri özne yerine zaman, yer, ulaç veya sonuç ögesiyle başlat.",
                )
            )

    # 4. Tekdüze paragraf uzunluğu
    if paragraf_uzunluk_cov is not None and paragraf_uzunluk_cov < 0.14:
        if secili_baglam == "akademik":
            bulgular.append(
                bulgu(
                    "BILGI",
                    "stilometri",
                    "tekduze_paragraf_uzunlugu",
                    f"par_CoV={paragraf_uzunluk_cov}",
                    f"[Akademik bağlamda olağan] Paragraf uzunlukları birbirine çok yakın (CoV={paragraf_uzunluk_cov} < 0.14).",
                    "Vurguyu güçlendirmek için arada kısa bir geçiş paragrafı açabilirsin.",
                )
            )
        else:
            bulgular.append(
                bulgu(
                    "P2",
                    "stilometri",
                    "tekduze_paragraf_uzunlugu",
                    f"par_CoV={paragraf_uzunluk_cov}",
                    f"Paragraf uzunlukları mekanik biçimde tekdüze (CoV={paragraf_uzunluk_cov} < 0.14).",
                    "Uzun açıklama paragraflarını kısa vurgu paragraflarıyla dengele.",
                )
            )

    return metrikler, bulgular


def main(argv: list[str] | None = None) -> int:
    utf8_konsol_ayarla()
    parser = argparse.ArgumentParser(description="Hafif Türkçe stilometri tarayıcısı.")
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

    metrikler, bulgular = stilometri_tara(metin, baglam=args.baglam)
    print(json.dumps({"metrikler": metrikler, "bulgular": bulgular}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
