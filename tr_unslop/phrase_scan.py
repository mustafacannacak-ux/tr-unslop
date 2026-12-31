#!/usr/bin/env python3
"""Türkçe AI-slop ve çeviri kokusu sözlüğü tarayıcısı (bağlam duyarlı).

Tüm kalıp tanımları tek kaynak olarak `tr_unslop/veri/kaliplar.json` dosyasından
yüklenir. Tekil yumuşak sözcükler (`âdeta`, `derinlemesine`, `dönüm noktası`,
`dönüştürücü`) `P2` olarak işaretlenir; aynı metinde kümelendiklerinde
`kalip_kumelenmesi` (`P1`) bulgusu eklenir.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from typing import Any

if __package__:
    from ._prose import (
        BAGLAMLAR,
        dosya_oku,
        baglam_dogrula,
        bulgu,
        duz_yazi_gorunumu,
        sozcukler,
        utf8_konsol_ayarla,
    )
else:
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from _prose import (
        BAGLAMLAR,
        dosya_oku,
        baglam_dogrula,
        bulgu,
        duz_yazi_gorunumu,
        sozcukler,
        utf8_konsol_ayarla,
    )

KALIPLAR_JSON_YOLU = pathlib.Path(__file__).resolve().parent / "veri" / "kaliplar.json"

_TEKNIK_DONUSTURUCU_ONEK_RE = re.compile(
    r"(?:dc-dc|ac-dc|ac/dc|dc/dc|analog(?:-dijital)?|dijital(?:-analog)?|"
    r"güç|voltaj|gerilim|akım|sinyal|veri|birim|format|dosya|ses|görüntü|"
    r"katalitik|frekans|faz|ısı|enerji)\s+$",
    re.IGNORECASE,
)

_SOYUT_DONUSTURUCU_SONEK_RE = re.compile(
    r"^\s+(?:bir\s+)?(?:etki|etkisi|güç|gücü|rol|rolü|potansiyel|deneyim|vizyon|yaklaşım|liderlik)\b",
    re.IGNORECASE,
)


def kaliplari_yukle() -> list[dict[str, Any]]:
    """Tek kaynak JSON sözlüğünü yükler."""
    return json.loads(KALIPLAR_JSON_YOLU.read_text(encoding="utf-8"))


KALIPLAR: list[dict[str, Any]] = kaliplari_yukle()


# Yapay zekâdaki "Transformer" karşılığı: "dönüştürücü tabanlı dil modeli"
_TRANSFORMER_SONEK_RE = re.compile(r"^\s+(?:tabanlı|mimari|katman|ağlar|kodlayıcı|blok)", re.IGNORECASE)
_TRANSFORMER_KONU_RE = re.compile(
    r"\btransformer|dikkat\s+mekanizma|\bdil\s+model|derin\s+öğrenme|sinir\s+ağ", re.IGNORECASE
)


def _eslesme_gecerli_mi(kural_id: str, taranacak: str, m: re.Match[str], baglam: str) -> tuple[bool, str | None]:
    if kural_id == "tr_donusturucu":
        bas = max(0, m.start() - 32)
        onceki = taranacak[bas : m.start()]
        if _TEKNIK_DONUSTURUCU_ONEK_RE.search(onceki):
            return False, None
        sonraki = taranacak[m.end() : m.end() + 24]
        soyut = _SOYUT_DONUSTURUCU_SONEK_RE.search(sonraki)
        if not soyut and (_TRANSFORMER_SONEK_RE.search(sonraki) or _TRANSFORMER_KONU_RE.search(taranacak)):
            return False, None
        if baglam == "teknik":
            if soyut:
                return True, "P1"
            return True, "BILGI"
    return True, None


def kalip_tara(metin: str, baglam: str = "genel") -> list[dict[str, object]]:
    """Verilen Türkçe metinde AI-slop ve çeviri kokusu kalıplarını tarar."""
    secili_baglam = baglam_dogrula(baglam)
    gorunum = duz_yazi_gorunumu(metin)
    taranacak = gorunum.alintisiz

    bulgular: list[dict[str, object]] = []
    for k in KALIPLAR:
        kural_id = str(k["kural_kimligi"])
        eslesmeler: list[re.Match[str]] = []
        override_cid: str | None = None
        for m in re.finditer(str(k["desen"]), taranacak, flags=re.IGNORECASE | re.MULTILINE):
            gecerli, cid_ov = _eslesme_gecerli_mi(kural_id, taranacak, m, secili_baglam)
            if not gecerli:
                continue
            eslesmeler.append(m)
            if cid_ov == "P1":
                override_cid = "P1"
            elif cid_ov is not None and override_cid is None:
                override_cid = cid_ov

        if not eslesmeler:
            continue

        aciklama = str(k["aciklama"])
        if override_cid is not None:
            ciddiyet = override_cid
            if ciddiyet == "BILGI":
                aciklama = f"[Teknik bağlamda olağan] {aciklama}"
        elif secili_baglam == "akademik" and k.get("akademik_ciddiyet") is not None:
            ciddiyet = str(k["akademik_ciddiyet"])
            if ciddiyet == "BILGI":
                aciklama = f"[Akademik bağlamda olağan] {aciklama}"
        elif secili_baglam == "edebi" and k.get("edebi_ciddiyet") is not None:
            ciddiyet = str(k["edebi_ciddiyet"])
            if ciddiyet == "BILGI":
                aciklama = f"[Edebî bağlamda olağan] {aciklama}"
        else:
            ciddiyet = str(k["ciddiyet"])

        konumlar = [
            {**gorunum.konum(m.start()), "eslesme": m.group(0).strip()[:60]}
            for m in eslesmeler
        ]

        bulgular.append(
            bulgu(
                ciddiyet=ciddiyet,
                kategori="kalip",
                kural_kimligi=kural_id,
                eslesme=eslesmeler[0].group(0),
                aciklama=aciklama,
                oneri=str(k["oneri"]),
                tekrar=len(eslesmeler),
                konumlar=konumlar,
            )
        )

    # Kümeleme yükseltmesi: yumuşak P2 kalıpları aynı metinde birikirse P1 uyarısı üret
    p2_kaliplar = [b for b in bulgular if b["ciddiyet"] == "P2"]
    sozcuk_say = len(sozcukler(gorunum.duz_yazi))
    esik = 2 if sozcuk_say <= 80 else 3
    if len(p2_kaliplar) >= esik:
        etiketler = ", ".join(str(b["eslesme"]) for b in p2_kaliplar[:4])
        bulgular.append(
            bulgu(
                ciddiyet="P1",
                kategori="kalip",
                kural_kimligi="kalip_kumelenmesi",
                eslesme=etiketler,
                aciklama=(
                    f"Aynı metinde {len(p2_kaliplar)} farklı yumuşak AI kalıbı kümelenmiş "
                    f"(eşik={esik})."
                ),
                oneri="Yalnızca gerçekten anlam katanları tutup kalan klişeleri sadeleştir.",
                tekrar=1,
            )
        )

    return bulgular


def main(argv: list[str] | None = None) -> int:
    utf8_konsol_ayarla()
    parser = argparse.ArgumentParser(
        description="Türkçe AI-slop ve çeviri kokusu sözlüğü tarayıcısı."
    )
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
        metin = dosya_oku(args.dosya)
    else:
        metin = sys.stdin.read()

    bulgular = kalip_tara(metin, baglam=args.baglam)
    sonuc: dict[str, Any] = {
        "baglam": args.baglam,
        "bulgu_sayisi": len(bulgular),
        "bulgular": bulgular,
    }
    print(json.dumps(sonuc, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
