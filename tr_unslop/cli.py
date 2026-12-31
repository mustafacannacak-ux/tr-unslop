#!/usr/bin/env python3
"""tr-unslop ana CLI ve Python API'si.

Tüm deterministik tarayıcıları (kalıp, yapı/TDK, ritim ve isteğe bağlı
olgusal korunum doğrulaması) tek komutta çalıştırır.

Puanlama:
  - İlk eşleşme tam ağırlık (`P0=14`, `P1=8`, `P2=4`, `BILGI=0`).
  - Aynı kuralın sonraki her tekrarı `+0.5 × ağırlık` ekler.
  - 100 sözcükten uzun metinlerde uzunluk normalizasyonu uygulanır:
    `olcek = 1 / ((sozcuk / 100) ** 0.4)`.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

if __package__:
    from ._prose import BAGLAMLAR, CIDDIYET_AGIRLIKLARI, baglam_dogrula, dosya_oku, utf8_konsol_ayarla
    from .nli_backend import VARSAYILAN_NLI_MODELI
    from .phrase_scan import kalip_tara
    from .rhythm_scan import ritim_tara
    from .structure_scan import yapi_tara
    from .stylometry_scan import stilometri_tara
    from .validate_preservation import korunum_dogrula
else:
    import pathlib

    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from _prose import BAGLAMLAR, CIDDIYET_AGIRLIKLARI, baglam_dogrula, dosya_oku, utf8_konsol_ayarla
    from nli_backend import VARSAYILAN_NLI_MODELI
    from phrase_scan import kalip_tara
    from rhythm_scan import ritim_tara
    from structure_scan import yapi_tara
    from stylometry_scan import stilometri_tara
    from validate_preservation import korunum_dogrula


def derece_hesapla(puan: int, p0_sayisi: int = 0) -> str:
    """0-100 arası slop puanını ve P0 durumunu tutarlı Türkçe dereceye çevirir."""
    if puan > 45:
        return "YUKSEK_SLOP"
    if puan > 20 or p0_sayisi > 0:
        return "DUZELTME_ONERILIR"
    return "GECTI"


def _puan_hesapla(bulgular: list[dict[str, object]], sozcuk_sayisi: int) -> tuple[float, float, int]:
    """Tekrar ağırlıklı ham puanı, uzunluk ölçeğini ve normalize 0-100 puanı döndürür."""
    ham = 0.0
    for b in bulgular:
        agirlik = CIDDIYET_AGIRLIKLARI.get(str(b["ciddiyet"]), 0)
        if agirlik == 0:
            continue
        tekrar = max(1, int(b.get("tekrar", 1)))  # type: ignore[arg-type]
        ham += agirlik * (1.0 + 0.5 * (tekrar - 1))

    ham_puan = round(ham, 1)
    if sozcuk_sayisi <= 100:
        olcek = 1.0
    else:
        olcek = round(1.0 / ((sozcuk_sayisi / 100.0) ** 0.4), 3)

    normalize = min(100, int(round(ham_puan * olcek)))
    return ham_puan, olcek, normalize


def analiz_et(metin: str, baglam: str = "genel") -> dict[str, Any]:
    """Bir Türkçe metni kalıp, yapı/TDK, ritim ve stilometri katmanlarında analiz eder."""
    secili_baglam = baglam_dogrula(baglam)
    kalip_bulgulari = kalip_tara(metin, baglam=secili_baglam)
    yapi_bulgulari = yapi_tara(metin, baglam=secili_baglam)
    metrikler, ritim_bulgulari = ritim_tara(metin, baglam=secili_baglam)
    stil_metrikler, stil_bulgulari = stilometri_tara(metin, baglam=secili_baglam)
    metrikler = {**metrikler, **stil_metrikler}

    tum_bulgular = kalip_bulgulari + yapi_bulgulari + ritim_bulgulari + stil_bulgulari
    ham_puan, uzunluk_olcegi, slop_puani = _puan_hesapla(
        tum_bulgular, int(metrikler["sozcuk_sayisi"])
    )
    sayilar = {
        "P0": sum(1 for b in tum_bulgular if b["ciddiyet"] == "P0"),
        "P1": sum(1 for b in tum_bulgular if b["ciddiyet"] == "P1"),
        "P2": sum(1 for b in tum_bulgular if b["ciddiyet"] == "P2"),
        "BILGI": sum(1 for b in tum_bulgular if b["ciddiyet"] == "BILGI"),
    }
    derece = derece_hesapla(slop_puani, p0_sayisi=sayilar["P0"])

    ozet = (
        f"Puan: {slop_puani}/100 ({derece}) [ham={ham_puan}, ölçek={uzunluk_olcegi}] | "
        f"bağlam={secili_baglam} | sözcük={metrikler['sozcuk_sayisi']} | "
        f"cümle={metrikler['cumle_sayisi']} | CoV={metrikler['burstiness_cov']} | "
        f"P0={sayilar['P0']}, P1={sayilar['P1']}, P2={sayilar['P2']}, BILGI={sayilar['BILGI']}"
    )

    return {
        "slop_puani": slop_puani,
        "ham_puan": ham_puan,
        "uzunluk_olcegi": uzunluk_olcegi,
        "derece": derece,
        "baglam": secili_baglam,
        "metrikler": metrikler,
        "sayilar": sayilar,
        "bulgular": tum_bulgular,
        "ozet": ozet,
    }


def markdown_rapor(sonuc: dict[str, Any]) -> str:
    """Analiz sonucunu okunabilir Türkçe Markdown raporuna dönüştürür."""
    m = sonuc["metrikler"]
    satirlar = [
        f"### tr-unslop Raporu: **{sonuc['slop_puani']}/100 ({sonuc['derece']})**",
        (
            f"- **Bağlam:** `{sonuc['baglam']}` · "
            f"**Ham Puan:** `{sonuc['ham_puan']}` · **Uzunluk Ölçeği:** `{sonuc['uzunluk_olcegi']}`"
        ),
        (
            f"- **Metrikler:** {m['sozcuk_sayisi']} sözcük · {m['paragraf_sayisi']} paragraf · "
            f"{m['cumle_sayisi']} cümle · ort. {m['ortalama_cumle_uzunlugu']} sözcük/cümle · "
            f"CoV `{m['burstiness_cov']}` · TTR `{m['sozcuk_cesitliligi_ttr']}` · "
            f"MATTR-50 `{m.get('mattr_50', 0.0)}`"
        ),
    ]
    if m["yer_tutucu_sayisi"]:
        satirlar.append(
            f"- **Yer Tutucular ({m['yer_tutucu_sayisi']}):** {', '.join(m['yer_tutucular'])}"
        )

    if not sonuc["bulgular"]:
        satirlar.append("\nBelirgin bir Yapay Zekâ Türkçesi, yapı veya TDK bulgusu yok.")
    else:
        satirlar.append("\n| Seviye | Kategori | Konum | Tekrar | Eşleşme | Sorun | Öneri |")
        satirlar.append("| :--- | :--- | :--- | :---: | :--- | :--- | :--- |")
        for b in sonuc["bulgular"]:
            konum_str = ", ".join(
                f"S{k['satir']}:{k['sutun']}" for k in b.get("konumlar", [])[:3]
            ) or "-"
            satirlar.append(
                f"| `{b['ciddiyet']}` | `{b['kategori']}` | {konum_str} | {b.get('tekrar', 1)} | "
                f"`{b['eslesme']}` | {b['aciklama']} | {b['oneri']} |"
            )

    if "korunum" in sonuc:
        k = sonuc["korunum"]
        satirlar.append(
            f"\n### Korunum Kontrolü: **{k['durum']}** "
            f"({k['orijinal_sozcuk']} → {k['duzenlenmis_sozcuk']} sözcük, "
            f"%{k['kelime_farki_yuzde']})"
        )
        if not k["uyarilar"]:
            satirlar.append(
                "Sayılar (ve yakın bağlam eşleşmeleri), URL'ler, alıntılar, özel adlar, "
                "olumsuzluk kutbu ve ihtiyat ifadeleri korundu."
            )
        else:
            for u in k["uyarilar"]:
                satirlar.append(f"- {u}")

    return "\n".join(satirlar)


def main(argv: list[str] | None = None) -> int:
    """CLI giriş noktası; eksik isteğe bağlı paketi hata dökümü yerine kısa mesajla bildirir."""
    try:
        return _calistir(argv)
    except ImportError as exc:
        print(f"Hata: {exc}", file=sys.stderr)
        return 2


def _calistir(argv: list[str] | None) -> int:
    utf8_konsol_ayarla()
    parser = argparse.ArgumentParser(
        prog="tr-unslop",
        description=(
            "Türkçe metinlerdeki Yapay Zekâ Türkçesini (AI-slop), çeviri kokusunu "
            "ve TDK hatalarını tespit eden sıfır bağımlılıklı tarayıcı."
        ),
    )
    parser.add_argument(
        "dosyalar",
        nargs="*",
        help="Taranacak bir veya daha fazla UTF-8 dosya yolu (pre-commit uyumlu).",
    )
    kaynak = parser.add_mutually_exclusive_group()
    kaynak.add_argument("--metin", type=str, help="Doğrudan analiz edilecek Türkçe metin.")
    kaynak.add_argument("--dosya", type=str, help="UTF-8 metin dosyasının yolu.")
    parser.add_argument(
        "--baglam",
        choices=list(BAGLAMLAR),
        default="genel",
        help="Yazım bağlamı / register (varsayılan: genel).",
    )
    parser.add_argument(
        "--format",
        choices=["markdown", "json"],
        default="markdown",
        help="Çıktı biçimi (varsayılan: markdown).",
    )
    parser.add_argument(
        "--karsilastir",
        type=str,
        default=None,
        help="Korunum doğrulaması için orijinal UTF-8 dosya yolu.",
    )
    parser.add_argument(
        "--bicimbilim",
        action="store_true",
        help="Korunum kontrolünde isteğe bağlı Zeyrek biçimbilim çözümleyicisini kullan.",
    )
    parser.add_argument(
        "--nli",
        action="store_true",
        help="Korunum kontrolünde isteğe bağlı çok dilli NLI (SummaC-ZS) denetimini çalıştır.",
    )
    parser.add_argument(
        "--nli-model",
        type=str,
        default=VARSAYILAN_NLI_MODELI,
        help=f"NLI model adı (varsayılan: {VARSAYILAN_NLI_MODELI}).",
    )
    parser.add_argument(
        "--kati",
        action="store_true",
        help="Katı CI kapısı: puan > 20, P0 > 0 veya korunum uyarısı varsa çıkış kodu 1 döner.",
    )
    args = parser.parse_args(argv)

    def _basarisiz_mi(s: dict[str, Any]) -> bool:
        return (
            s["slop_puani"] > 20
            or s["sayilar"]["P0"] > 0
            or ("korunum" in s and s["korunum"]["durum"] != "GECTI")
        )

    def _dosya_analiz(yol: str) -> dict[str, Any]:
        icerik = dosya_oku(yol)
        s = analiz_et(icerik, baglam=args.baglam)
        if args.karsilastir:
            orijinal = dosya_oku(args.karsilastir)
            s["korunum"] = korunum_dogrula(
                orijinal,
                icerik,
                bicimbilim=args.bicimbilim,
                nli=args.nli,
                nli_model=args.nli_model,
            )
        return s

    if args.dosyalar and (args.metin is not None or args.dosya):
        parser.error("Konumsal dosya yolları --metin veya --dosya ile birlikte kullanılamaz.")

    if args.dosyalar:
        sonuclar: list[tuple[str, dict[str, Any]]] = [
            (yol, _dosya_analiz(yol)) for yol in args.dosyalar
        ]
        if len(sonuclar) == 1:
            tek = sonuclar[0][1]
            if args.format == "json":
                print(json.dumps(tek, ensure_ascii=False, indent=2))
            else:
                print(markdown_rapor(tek))
        else:
            if args.format == "json":
                print(
                    json.dumps(
                        [{"dosya": yol, **s} for yol, s in sonuclar],
                        ensure_ascii=False,
                        indent=2,
                    )
                )
            else:
                parcalar = [f"## `{yol}`\n\n{markdown_rapor(s)}" for yol, s in sonuclar]
                print("\n\n---\n\n".join(parcalar))
        if args.kati:
            return 1 if any(_basarisiz_mi(s) for _, s in sonuclar) else 0
        return 0

    if args.metin is not None:
        metin = args.metin
    elif args.dosya:
        metin = dosya_oku(args.dosya)
    else:
        metin = sys.stdin.read()

    sonuc = analiz_et(metin, baglam=args.baglam)
    if args.karsilastir:
        orijinal = dosya_oku(args.karsilastir)
        sonuc["korunum"] = korunum_dogrula(
            orijinal,
            metin,
            bicimbilim=args.bicimbilim,
            nli=args.nli,
            nli_model=args.nli_model,
        )

    if args.format == "json":
        print(json.dumps(sonuc, ensure_ascii=False, indent=2))
    else:
        print(markdown_rapor(sonuc))

    if args.kati:
        return 1 if _basarisiz_mi(sonuc) else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
