#!/usr/bin/env python3
"""Türkçe AI-slop ve çeviri kokusu sözlüğü tarayıcısı (bağlam duyarlı).

Doğrudan alıntılar (>= 4 sözcük) ve kod blokları stilistik taramadan muaftır.
Akademik bağlamda olağan olan bürokratik bağlaçlar `BILGI` seviyesine indirilir.
Yerleşik teknik terimler (`derinlemesine savunma`, `DC-DC dönüştürücü` vb.)
yanlış pozitif üretmeyecek şekilde korunur.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

if __package__:
    from ._prose import (
        BAGLAMLAR,
        TR_KUCUK_HARF,
        baglam_dogrula,
        bulgu,
        duz_yazi_gorunumu,
        konum_bul,
        utf8_konsol_ayarla,
    )
else:
    import pathlib

    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from _prose import (
        BAGLAMLAR,
        TR_KUCUK_HARF,
        baglam_dogrula,
        bulgu,
        duz_yazi_gorunumu,
        konum_bul,
        utf8_konsol_ayarla,
    )

# "dönüştürücü" sözcüğünden önce geldiğinde teknik terim kabul edilen niteleyiciler
_TEKNIK_DONUSTURUCU_ONEK_RE = re.compile(
    r"(?:dc-dc|ac-dc|ac/dc|dc/dc|analog(?:-dijital)?|dijital(?:-analog)?|"
    r"güç|voltaj|gerilim|akım|sinyal|veri|birim|format|dosya|ses|görüntü|"
    r"katalitik|frekans|faz|ısı|enerji)\s+$",
    re.IGNORECASE,
)

# Teknik bağlamda "dönüştürücü"nün soyut AI sıfatı olarak kullanıldığı tamlamalar
_SOYUT_DONUSTURUCU_SONEK_RE = re.compile(
    r"^\s+(?:etki|etkisi|güç|gücü|rol|rolü|potansiyel|deneyim|vizyon|yaklaşım|liderlik)\b",
    re.IGNORECASE,
)

# (kural_kimligi, varsayilan_ciddiyet, akademik_ciddiyet, regex, aciklama, oneri)
KALIPLAR: list[tuple[str, str, str | None, str, str, str]] = [
    # --- Katman 1: Kesin AI İfşaları ve Çeviri Klişeleri (P0) ---
    (
        "tr_gunumuz_hizla",
        "P0",
        None,
        r"günümüzün\s+hızla\s+değişen|günümüz\s+dünyasında",
        "Yapay sahneleme girişi ('günümüzün hızla değişen / günümüz dünyasında').",
        "Bu girişi silip doğrudan asıl konuya veya somut bir gözleme gir.",
    ),
    (
        "tr_kritik_rol",
        "P0",
        "P1",
        r"(?:kritik|hayati|kilit)\s+(?:bir\s+)?rol(?:e\s+sahip|\s+(?:oyn(?:a|u)|üstlen))",
        "İngilizce 'plays a critical/key role' çeviri kalıbı.",
        "Doğrudan ne yaptığını veya hangi sonucu ürettiğini söyle.",
    ),
    (
        "tr_yadsinamaz",
        "P0",
        "P2",
        r"yadsınamaz",
        "LLM'lerin aşırı kullandığı şişirme sıfat ('yadsınamaz').",
        "Kaldır ya da doğrudan somut kanıtla destekle.",
    ),
    (
        "tr_adeta",
        "P0",
        "P2",
        r"\b[âa]deta\b",
        "Yapay zekâ metinlerinde sık geçen abartı belirteci ('âdeta/adeta').",
        "Sözcüğü at veya benzetme yerine doğrudan olanı anlat.",
    ),
    (
        "tr_derinlemesine",
        "P0",
        "P2",
        r"\bderinlemesine\b(?!\s+savunma\b)",
        "Tier-1 AI zarfı ('derinlemesine').",
        "Zarfı sil ya da hangi alt başlıklara bakıldığını yaz.",
    ),
    (
        "tr_genis_yelpaze",
        "P0",
        "P2",
        r"geniş\s+(?:bir\s+)?yelpaze",
        "Klişe AI doldurması ('geniş yelpaze').",
        "Soyut yelpaze yerine gerçek örnekleri say.",
    ),
    (
        "tr_donum_noktasi",
        "P0",
        "P2",
        r"dönüm\s+nokta(?:sı|lar[ıi])[a-zçğıöşüâîû]*",
        "Abartılı önem şişirmesi ('dönüm noktası').",
        "Tarih veya somut değişimle neyin farklılaştığını yaz.",
    ),
    (
        "tr_kusursuz_sekilde",
        "P0",
        None,
        r"kusursuz\s+(?:bir\s+)?şekilde",
        "İngilizce 'seamlessly' kalıbının birebir çevirisi.",
        "Zarfı sil; varsa hız, hata oranı veya adım sayısındaki düşüşü yaz.",
    ),
    (
        "tr_cigir_acan",
        "P0",
        None,
        r"çığır\s+açan",
        "Abartılı AI/pazarlama sıfatı ('çığır açan').",
        "Yeniliğin ne olduğunu yalın ve ölçülü anlat.",
    ),
    (
        "tr_oyun_degistirici",
        "P0",
        None,
        r"oyun\s+değiştirici",
        "İngilizce 'game-changer' çeviri klişesi.",
        "Somut etkiyi veya öncesi/sonrası farkı yaz.",
    ),
    (
        "tr_donusturucu",
        "P0",
        "P2",
        r"\bdönüştürücü\b",
        "İngilizce 'transformative' çeviri sıfatı.",
        "Neyi nasıl değiştirdiğini eylem fiiliyle anlat.",
    ),
    (
        "tr_dijital_yolculuk",
        "P0",
        None,
        r"dijital\s+dönüşüm\s+yolculu[kğ]",
        "Aşırı kullanılmış plaza ve AI kalıbı ('dijital dönüşüm yolculuğu').",
        "Hangi sistemin veya sürecin yenilendiğini somut olarak yaz.",
    ),
    (
        "tr_ilham_yolculuk",
        "P0",
        None,
        r"ilham\s+verici\s+(?:bir\s+)?yolculuk",
        "Çift klişe ('ilham verici yolculuk').",
        "Yaşanan gerçek süreci veya olayı anlat.",
    ),
    (
        "tr_buyuk_heyecanla",
        "P0",
        None,
        r"büyük\s+(?:bir\s+)?heyecanla\s+(?:duyur|paylaş|açıkl)",
        "Jenerik AI/sosyal medya açılışı ('büyük bir heyecanla duyuruyoruz').",
        "Dolguyu sil, ilk cümlede doğrudan haberi ver.",
    ),
    (
        "tr_isik_tut",
        "P0",
        "BILGI",
        r"ışık\s+tut(?:[auı][a-zçğıöşüâîû]*|\b)",
        "İngilizce 'shed light on' çeviri klişesi.",
        "'Açıklıyor', 'gösteriyor' veya 'anlatıyor' gibi doğrudan fiil kullan.",
    ),
    (
        "tr_kapsamli_ele_al",
        "P0",
        "P2",
        r"kapsamlı\s+(?:bir\s+)?şekilde\s+ele\s+al|kapsamlı\s+rehber",
        "İngilizce 'comprehensively address / comprehensive guide' kalıbı.",
        "Hangi konuları kapsadığını kısaca söyle.",
    ),
    (
        "tr_buyuk_onem_arz",
        "P0",
        "BILGI",
        r"büyük\s+(?:bir\s+)?önem(?:e\s+sahip|\s+(?:arz\s+e[td]|taşı))",
        "Şişirilmiş önem kalıbı ('büyük önem arz etmektedir / taşımaktadır').",
        "Neyin neden önemli olduğunu tek bir yalın cümleyle belirt.",
    ),
    (
        "tr_unutmamak_gerekir",
        "P1",
        "BILGI",
        r"unutmamak\s+gerekir\s+ki|şunu\s+(?:da\s+)?belirtmek\s+gerekir\s+ki",
        "Pedagojik/dolgu AI geçişi.",
        "Girişi atıp asıl yargıyı doğrudan yaz.",
    ),
    (
        "tr_iste_bu_noktada",
        "P1",
        None,
        r"işte\s+(?:tam\s+da\s+)?bu\s+noktada",
        "Mekanik AI köprüsü ('işte tam da bu noktada').",
        "Köprüyü silip bir sonraki fikri doğrudan kur.",
    ),
    (
        "tr_goz_onunde_bulundur",
        "P1",
        "BILGI",
        r"göz\s+önünde\s+bulundurulduğunda",
        "İngilizce 'taking into account' çevirisi.",
        "Doğal Türkçe kur: '... dikkate alınca' veya ulaçlı kısa yan cümle.",
    ),
    (
        "tr_gelecege_sekil",
        "P1",
        None,
        r"geleceğ(?:e|i|ini)\s+şekil(?:\s+ver|lendir)",
        "Eski kurumsal/AI sloganı ('geleceğe şekil vermek').",
        "Bugün değişen somut şeyi yaz.",
    ),
    # --- Katman 2: Bürokratik Bağlaçlar (Akademikte BILGI, diğerlerinde sinyal) ---
    (
        "tr_bu_baglamda",
        "P1",
        "BILGI",
        r"\bbu\s+bağlamda\b",
        "Sosyal medya/blog/kurumsal metinde yapay bürokratik bağlaç.",
        "Bağlacı sil ya da yeni paragrafla doğal akış kur.",
    ),
    (
        "tr_soz_konusu",
        "P1",
        "BILGI",
        r"\bsöz\s+konusu\b",
        "Bürokratik/AI gönderim kalıbı ('söz konusu').",
        "Yerine 'bu' veya doğrudan adı kullan.",
    ),
    (
        "tr_ote_yandan",
        "P1",
        "BILGI",
        r"\böte\s+yandan\b",
        "İngilizce 'on the other hand' kaynaklı aşırı kullanılan geçiş.",
        "'Ama', 'buna karşılık' veya doğrudan yeni cümle dene.",
    ),
    (
        "tr_bununla_birlikte",
        "P1",
        "BILGI",
        r"\bbununla\s+birlikte\b",
        "Mekanik AI/bürokrasi bağlacı ('bununla birlikte').",
        "'Ama', 'yine de' veya sade nokta ile böl.",
    ),
    (
        "tr_sonuc_olarak",
        "P1",
        "BILGI",
        r"(?:^|\n)\s*sonuç\s+olarak\b|\bsonuç\s+olarak,",
        "Özet kuyruğu açılışı ('sonuç olarak').",
        "Kapanış etiketini sil, yargıyı doğrudan söyle.",
    ),
    (
        "tr_ozetle",
        "P2",
        "BILGI",
        r"(?:^|\n)\s*özetle[,:]",
        "Kalıp özet kapanışı ('özetle').",
        "Doğrudan ana mesajla bitir.",
    ),
    # --- Katman 3: Plaza, Pazarlama ve Dolgu Kalıpları ---
    (
        "tr_gururla_paylas",
        "P1",
        None,
        r"gururla\s+paylaş",
        "Klişe kurumsal açılış ('gururla paylaşıyoruz').",
        "Başarıyı doğrudan anlat; eylem kendi değerini taşısın.",
    ),
    (
        "tr_fark_yaratmaya",
        "P1",
        None,
        r"fark\s+yaratmaya\s+devam",
        "Boş kurumsal kapanış ('fark yaratmaya devam ediyoruz').",
        "Somut bir sonuç veya çağrıyla bitir.",
    ),
    (
        "tr_bir_adim_one",
        "P1",
        None,
        r"bir\s+adım\s+öne\s+(?:çık|geç)",
        "Pazarlama klişesi ('bir adım öne çık').",
        "Somut avantajı veya özelliği yaz.",
    ),
    (
        "tr_sinirlari_zorla",
        "P1",
        None,
        r"sınırları\s+zorl(?:a|u)",
        "Klişe slogan ('sınırları zorlamak').",
        "Çözülen gerçek zorluğu anlat.",
    ),
    (
        "tr_harika_deneyim",
        "P2",
        None,
        r"harika\s+(?:bir\s+)?deneyim|benzersiz\s+(?:bir\s+)?fırsat",
        "Boş övgü nitelemesi.",
        "Neyin özel olduğunu tek bir somut ayrıntıyla göster.",
    ),
    (
        "tr_cok_yonlu",
        "P2",
        "BILGI",
        r"çok\s+yönlü\s+(?:bir\s+)?yaklaşım|dinamik\s+süreç",
        "Soyut AI tamlaması ('çok yönlü yaklaşım / dinamik süreç').",
        "Kullanılan gerçek yöntem veya adımları yaz.",
    ),
    (
        "tr_son_derece_kritik",
        "P2",
        "P2",
        r"son\s+derece\s+kritik|oldukça\s+önemlidir",
        "Yoğunlaştırıcı dolgu ('son derece kritik / oldukça önemlidir').",
        "Önem derecesini sıfatla değil sonuçla göster.",
    ),
    (
        "tr_katki_sunmak",
        "P2",
        "P2",
        rf"katkı\s+sun(?:mak|ma[ys]?|uyor|d[ıiuü]|aca[kğ]|ar|an|arak|up|muş|makta)[{TR_KUCUK_HARF}]*",
        "Yapay öbek: 'katkı sunmak' (TDK yerleşik deyimi: 'katkıda bulunmak').",
        "'Katkıda bulunmak' veya doğrudan eylem fiili kullan.",
    ),
]


def _eslesme_gecerli_mi(kural_id: str, taranacak: str, m: re.Match[str], baglam: str) -> tuple[bool, str | None]:
    """Özel teknik terim korumalarını uygular. (geçerli_mi, ciddiyet_override) döner."""
    if kural_id == "tr_donusturucu":
        bas = max(0, m.start() - 32)
        onceki = taranacak[bas : m.start()]
        if _TEKNIK_DONUSTURUCU_ONEK_RE.search(onceki):
            return False, None
        sonraki = taranacak[m.end() : m.end() + 24]
        if baglam == "teknik":
            if _SOYUT_DONUSTURUCU_SONEK_RE.search(sonraki):
                return True, "P1"
            return True, "BILGI"
    return True, None


def kalip_tara(metin: str, baglam: str = "genel") -> list[dict[str, object]]:
    """Verilen Türkçe metinde AI-slop ve çeviri kokusu kalıplarını tekrar sayısıyla tarar."""
    secili_baglam = baglam_dogrula(baglam)
    gorunum = duz_yazi_gorunumu(metin)
    taranacak = gorunum.alintisiz

    bulgular: list[dict[str, object]] = []
    for kural_id, varsayilan_cid, akademik_cid, desen, aciklama, oneri in KALIPLAR:
        eslesmeler: list[re.Match[str]] = []
        override_cid: str | None = None
        for m in re.finditer(desen, taranacak, flags=re.IGNORECASE | re.MULTILINE):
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

        if override_cid is not None:
            ciddiyet = override_cid
            if ciddiyet == "BILGI":
                aciklama = f"[Teknik bağlamda olağan] {aciklama}"
        elif secili_baglam == "akademik" and akademik_cid is not None:
            ciddiyet = akademik_cid
            if ciddiyet == "BILGI":
                aciklama = f"[Akademik bağlamda olağan] {aciklama}"
        else:
            ciddiyet = varsayilan_cid

        if secili_baglam == "edebi" and kural_id in {"tr_adeta", "tr_isik_tut"}:
            ciddiyet = "BILGI"

        konumlar = [
            {**konum_bul(gorunum.norm, m.start()), "eslesme": m.group(0).strip()[:60]}
            for m in eslesmeler
        ]

        bulgular.append(
            bulgu(
                ciddiyet=ciddiyet,
                kategori="kalip",
                kural_kimligi=kural_id,
                eslesme=eslesmeler[0].group(0),
                aciklama=aciklama,
                oneri=oneri,
                tekrar=len(eslesmeler),
                konumlar=konumlar,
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
        with open(args.dosya, encoding="utf-8") as fh:
            metin = fh.read()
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
