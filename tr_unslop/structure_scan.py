#!/usr/bin/env python3
"""Türkçe sözdizimi, yapı ve TDK noktalama/yazım tarayıcısı.

Negatif paralellikleri, `-mAktAdIr` yoğunluğunu (bağlama duyarlı), kof
edilgen/yardımcı fiil zincirlerini, üçlü liste otomatizmini, kalın etiketli
madde spam'ını, mikro-paragraf duvarını, Unicode stilize fontları ve temel
TDK yazım/noktalama hatalarını tekrar sayılarıyla tespit eder.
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
        dosya_oku,
        baglam_dogrula,
        bulgu,
        cumle_parcalari,
        cumleler,
        duz_yazi_gorunumu,
        MetinGorunumu,
        satir_paragraflari,
        sozcukler,
        tr_kucuk,
        utf8_konsol_ayarla,
    )
else:
    import pathlib

    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from _prose import (
        BAGLAMLAR,
        TR_KUCUK_HARF,
        dosya_oku,
        baglam_dogrula,
        bulgu,
        cumle_parcalari,
        cumleler,
        duz_yazi_gorunumu,
        MetinGorunumu,
        satir_paragraflari,
        sozcukler,
        tr_kucuk,
        utf8_konsol_ayarla,
    )

UNICODE_STILIZE_RE = re.compile(r"[\U0001D400-\U0001D7FF]")
MAKTADIR_RE = re.compile(r"\b\w+(?:maktadır|mektedir|maktadir|mektedir)\b", re.IGNORECASE)
KALIN_MADDE_RE = re.compile(
    r"^\s*(?:[-•*▪▸►→✅🔹🔸]\s+)?\*\*[^*\n]{2,45}:\*\*",
    re.MULTILINE,
)

TDK_YAZIM_HATALARI: list[tuple[str, str, str, str]] = [
    ("tdk_hersey", r"\bher[şs]ey(?!['’])\w*\b", "[TDK] 'her şey' ayrı yazılır.", "'her şey' olarak düzelt."),
    ("tdk_birsey", r"\bbir[şs]ey\w*\b", "[TDK] 'bir şey' ayrı yazılır.", "'bir şey' olarak düzelt."),
    ("tdk_bircok", r"\bbir\s+[çc]ok\b", "[TDK] 'birçok' bitişik yazılır.", "'birçok' olarak düzelt."),
    ("tdk_birkac", r"\bbir\s+ka[çc]\b", "[TDK] 'birkaç' bitişik yazılır.", "'birkaç' olarak düzelt."),
    ("tdk_hicbir", r"\bhi[çc]\s+bir\b", "[TDK] 'hiçbir' bitişik yazılır.", "'hiçbir' olarak düzelt."),
    ("tdk_yanisira", r"\byanısıra\b", "[TDK] 'yanı sıra' ayrı yazılır.", "'yanı sıra' olarak düzelt."),
    ("tdk_artarda", r"\bartarda\b", "[TDK] 'art arda' ayrı yazılır.", "'art arda' olarak düzelt."),
    ("tdk_pekcok", r"\bpek[çc]ok\b", "[TDK] 'pek çok' ayrı yazılır.", "'pek çok' olarak düzelt."),
    ("tdk_suan", r"\b[şs]uan\b", "[TDK] 'şu an' ayrı yazılır.", "'şu an' olarak düzelt."),
    ("tdk_yada", r"\byada\b", "[TDK] 'ya da' ayrı yazılır.", "'ya da' olarak düzelt."),
    ("tdk_herhangibir", r"\bherhangibir\b", "[TDK] 'herhangi bir' ayrı yazılır.", "'herhangi bir' olarak düzelt."),
]


# Resmî edilgen yüklem: "planlanmıştır", "sağlanacaktır", "paylaşılmaktadır"
_EDILGEN_YUKLEM_RE = re.compile(
    rf"\b([{TR_KUCUK_HARF}]*(?:[ıiuü][ln]|[ae]n))"
    r"(?:m[ıiuü]ş|[ae]c[ae]k|m[ae]kt[ae]|m[ae]l[ıi])[dt][ıiuü]r[.!?]?$",
    re.IGNORECASE,
)
_EDILGEN_OLMAYAN_KOKLER = {
    "bul", "kullan", "kazan", "inan", "uzan", "davran", "dayan", "öğren", "düşün", "edin",
    "katıl", "ayrıl", "yaşan", "güven", "beğen", "tüken", "bulun", "görün", "utan", "kıvan",
}


def _en_uzun_edilgen_dizi(metin: str) -> int:
    en_uzun = dizi = 0
    for cumle in cumleler(metin):
        m = _EDILGEN_YUKLEM_RE.search(cumle)
        dizi = dizi + 1 if m and tr_kucuk(m.group(1)) not in _EDILGEN_OLMAYAN_KOKLER else 0
        en_uzun = max(en_uzun, dizi)
    return en_uzun


# Çevresine virgül gelmeyen bağlaçlar (TDK)
_VE_GRUBU = r"\b(?:" + "|".join(("ve", "veya", "yahut")) + r")\b"


def _uclu_liste_say(metin: str) -> int:
    virgullu = re.findall(
        rf"\b[{TR_KUCUK_HARF}]{{4,}},\s+[{TR_KUCUK_HARF}]{{4,}}\s+ve\s+[{TR_KUCUK_HARF}]{{4,}}\b",
        metin,
        flags=re.IGNORECASE,
    )
    hem_uclu = re.findall(
        r"\bhem\s+[^.,!?\n]{2,30},\s+hem\s+[^.,!?\n]{2,30},?\s+hem\s+de\s+[^.,!?\n]{2,30}",
        metin,
        flags=re.IGNORECASE,
    )
    return len(virgullu) + len(hem_uclu)


def _konum_listesi(gorunum: MetinGorunumu, eslesmeler: list[re.Match[str]]) -> list[dict[str, object]]:
    return [
        {**gorunum.konum(m.start()), "eslesme": m.group(0).strip()[:60]}
        for m in eslesmeler
    ]


def yapi_tara(metin: str, baglam: str = "genel") -> list[dict[str, object]]:
    """Türkçe yapısal, sözdizimsel ve TDK kurallarını denetler."""
    secili_baglam = baglam_dogrula(baglam)
    gorunum = duz_yazi_gorunumu(metin)
    alintisiz = gorunum.alintisiz
    bulgular: list[dict[str, object]] = []

    # 1. Negatif paralellikler (P0)
    sadece_eslesmeler = list(
        re.finditer(
            r"\b(?:(?:sadece|yalnızca)\s+[^.,!?\n]{2,80}\s+değil"
            r"|(?:(?:sadece|yalnızca)\s+[^.,!?\n]{0,80}?)?\b\w+m[ae]kl[ae]\s+"
            r"kalm(?:ıyor\w*|az\w*|adı\w*|ayıp|ayarak|amakta\w*))"
            r"[,;]?\s+aynı\s+zamanda\b",
            alintisiz,
            flags=re.IGNORECASE,
        )
    )
    if sadece_eslesmeler:
        bulgular.append(
            bulgu(
                "P0",
                "retorik",
                "negatif_paralellik_sadece",
                sadece_eslesmeler[0].group(0),
                "AI/çeviri kalıbı: 'sadece X değil / X'le kalmıyor, aynı zamanda Y' negatif paralelliği.",
                "Olumsuz yarıyı atıp doğrudan olumlu yargıyı kur.",
                tekrar=len(sadece_eslesmeler),
                konumlar=_konum_listesi(gorunum, sadece_eslesmeler),
            )
        )

    bu_bir_eslesmeler = list(
        re.finditer(
            r"\bbu\s+bir\s+[^.,!?\n]{2,40}\s+değil[,;]?"
            # "Bu bir sorun değil çünkü ..." gerekçe cümlesidir, paralellik değildir
            r"(?!\s+(?:çünkü|zira|ama|fakat|ancak|lakin|yine|ki|diye|gibi)\b)"
            r"\s+(?:bir\s+)?[^.,!?\n]{2,40}(?<!\bvar)(?<!\byok)(?:d[ıiuü]r|t[ıiuü]r)\b",
            alintisiz,
            flags=re.IGNORECASE,
        )
    )
    if bu_bir_eslesmeler:
        bulgular.append(
            bulgu(
                "P0",
                "retorik",
                "negatif_paralellik_bu_bir",
                bu_bir_eslesmeler[0].group(0),
                "AI retorik kalıbı: 'bu bir A değil, B'dir'.",
                "Doğrudan ne olduğunu söyle.",
                tekrar=len(bu_bir_eslesmeler),
                konumlar=_konum_listesi(gorunum, bu_bir_eslesmeler),
            )
        )

    iki_cumle_eslesmeler = list(
        re.finditer(
            # İlk cümlede "sadece/bir", ikincide "Bu bir" aranır; "Bu doğru değil.
            # Bu yüzden ..." gibi olağan insan cümleleri eşleşmez.
            r"\bbu\s+(?:(?:sadece|yalnızca)\s+(?:bir\s+)?|bir\s+)[^.!?\n]{2,45}\s+değil[.!?]"
            r"\s+bu,?\s+(?:(?:aslında|artık|tam|aynı\s+zamanda)\s+)?bir\s+[^.!?\n]{2,45}",
            alintisiz,
            flags=re.IGNORECASE,
        )
    )
    if iki_cumle_eslesmeler:
        bulgular.append(
            bulgu(
                "P0",
                "retorik",
                "negatif_paralellik_iki_cumle",
                iki_cumle_eslesmeler[0].group(0),
                "İki cümleye bölünmüş AI negatif paralelliği ('Bu sadece X değil. Bu bir Y.').",
                "Olumsuz cümleyi atıp doğrudan ne olduğunu söyle.",
                tekrar=len(iki_cumle_eslesmeler),
                konumlar=_konum_listesi(gorunum, iki_cumle_eslesmeler),
            )
        )

    aksine_eslesmeler = list(
        re.finditer(r"\bdeğil(?:dir)?\s*[;,.]\s*aksine\b", alintisiz, flags=re.IGNORECASE)
    )
    if aksine_eslesmeler:
        bulgular.append(
            bulgu(
                "P2",
                "retorik",
                "negatif_paralellik_aksine",
                aksine_eslesmeler[0].group(0),
                "'X değil; aksine Y' karşıtlığı. Tek başına doğal olabilir, tekrarlanınca kalıplaşır.",
                "Okur X'i zaten düşünmüyorsa doğrudan Y'yi söyle.",
                tekrar=len(aksine_eslesmeler),
                konumlar=_konum_listesi(gorunum, aksine_eslesmeler),
            )
        )

    # Edilgen yığılma: akademik, teknik ve ansiklopedik metinde olağan olduğundan aranmaz
    if secili_baglam in {"kurumsal", "blog", "sosyal-medya"}:
        edilgen_dizi = _en_uzun_edilgen_dizi(alintisiz)
        if edilgen_dizi >= 3:
            bulgular.append(
                bulgu(
                    "P2",
                    "sentaks",
                    "edilgen_yigilma",
                    f"{edilgen_dizi} ardışık cümle",
                    f"Art arda {edilgen_dizi} cümle resmî edilgen yüklemle bitiyor; işi kimin yaptığı görünmüyor.",
                    "Yapan belliyse özne ol: 'Ekipleri belirledik', 'Sonuçları ay sonunda paylaşacağız'.",
                )
            )

    # 2. -mAktAdIr yoğunluğu (bağlama duyarlı)
    maktadir_eslesmeler = MAKTADIR_RE.findall(alintisiz)
    if maktadir_eslesmeler:
        cumle_list = cumleler(alintisiz)
        ardisik = 0
        max_ardisik = 0
        for c in cumle_list:
            if re.search(r"(?:maktadır|mektedir|maktadir|mektedir)[.!?]?$", c, flags=re.IGNORECASE):
                ardisik += 1
                max_ardisik = max(max_ardisik, ardisik)
            else:
                ardisik = 0

        ornek = ", ".join(dict.fromkeys(maktadir_eslesmeler[:3]))
        if secili_baglam == "akademik":
            if max_ardisik >= 3:
                bulgular.append(
                    bulgu(
                        "P2",
                        "sentaks",
                        "maktadir_tekrari",
                        ornek,
                        f"Art arda {max_ardisik} cümle '-mAktAdIr' ekiyle bitiyor.",
                        "Geniş zamanla nöbetleşe kullanarak ritmi yumuşat.",
                        tekrar=1,
                    )
                )
            else:
                bulgular.append(
                    bulgu(
                        "BILGI",
                        "sentaks",
                        "maktadir_akademik",
                        ornek,
                        f"[Akademik bağlamda olağan] {len(maktadir_eslesmeler)} kez '-mAktAdIr' kullanıldı.",
                        "Yalnızca tekrar artarsa sadeleştir.",
                        tekrar=1,
                    )
                )
        elif secili_baglam in {"blog", "sosyal-medya", "edebi"}:
            bulgular.append(
                bulgu(
                    "P1",
                    "sentaks",
                    "maktadir_ek",
                    ornek,
                    f"'{secili_baglam}' bağlamında '-mAktAdIr' soğuk ve yapay duruyor ({len(maktadir_eslesmeler)} kez).",
                    "Şimdiki zaman (-(I)yor) veya geniş zaman (-Ar/-Ir) kullan.",
                    tekrar=len(maktadir_eslesmeler),
                )
            )
        else:
            bulgular.append(
                bulgu(
                    "P2",
                    "sentaks",
                    "maktadir_ek",
                    ornek,
                    f"'{secili_baglam}' bağlamında '-mAktAdIr' metni ağırlaştırıyor ({len(maktadir_eslesmeler)} kez).",
                    "Daha doğal olan '-(I)yor' veya '-Ar/-Ir' çekimini tercih et.",
                    tekrar=len(maktadir_eslesmeler),
                )
            )

    # 3. Edilgen 'tarafından gerçekleştirildi' ve kof yardımcı fiil zincirleri
    tarafindan_esl = list(re.finditer(r"tarafından\s+gerçekleştiril\w*", alintisiz, flags=re.IGNORECASE))
    if tarafindan_esl:
        cid = "BILGI" if secili_baglam == "akademik" else "P1"
        bulgular.append(
            bulgu(
                cid,
                "sentaks",
                "tarafindan_gerceklestirildi",
                tarafindan_esl[0].group(0),
                "Kurumsal edilgen/kof fiil zinciri ('tarafından gerçekleştirildi').",
                "Eylemi yapan belli ise etken çatıya çevir (ör. 'Ekibimiz düzenledi').",
                tekrar=len(tarafindan_esl),
            )
        )

    adlastirma_esl = list(
        re.finditer(
            rf"\b[{TR_KUCUK_HARF}]{{3,}}(?:l|n)m[ae]s[ıi]\s+(?:gerekmekte(?:dir)?|sağlanmalıdır)\b",
            alintisiz,
            flags=re.IGNORECASE,
        )
    )
    if adlastirma_esl:
        cid = "BILGI" if secili_baglam == "akademik" else "P1"
        bulgular.append(
            bulgu(
                cid,
                "sentaks",
                "adlastirma_zinciri",
                adlastirma_esl[0].group(0),
                "Dolaylı adlaştırma + zorunluluk zinciri.",
                "Doğrudan çekim kullan (ör. 'yedeklenmeli', 'tamamlanmalı').",
                tekrar=len(adlastirma_esl),
            )
        )

    kof_esl = list(
        re.finditer(
            r"\b(?:etkinlik|çalışma|toplantı|analiz|proje|inceleme|geliştirme)\s+gerçekleştir\w*",
            alintisiz,
            flags=re.IGNORECASE,
        )
    )
    if kof_esl:
        bulgular.append(
            bulgu(
                "P2",
                "sentaks",
                "kof_yardimci_fiil",
                kof_esl[0].group(0),
                "Kof yardımcı fiil kullanımı ('... gerçekleştirmek').",
                "Doğrudan eylem fiili kullan: 'düzenledik / inceledik / yaptık'.",
                tekrar=len(kof_esl),
            )
        )

    # 4. Üçlü liste otomatizmi (Rule of Three)
    uclu_sayisi = _uclu_liste_say(alintisiz)
    if uclu_sayisi >= 2:
        bulgular.append(
            bulgu(
                "P2",
                "retorik",
                "uclu_liste_otomatizmi",
                f"{uclu_sayisi} üçlü grup",
                f"Tekrarlanan üçlü liste kalıbı ({uclu_sayisi} kez).",
                "Üçüncü ögeyi yalnızca söyleyecek yeni bir şey varsa ekle.",
                tekrar=1,
            )
        )

    # 5. Kalın etiketli madde spam'ı (**Başlık:** Açıklama)
    kalin_maddeler = KALIN_MADDE_RE.findall(gorunum.kodsuz)
    if len(kalin_maddeler) >= 3 and secili_baglam != "teknik":
        bulgular.append(
            bulgu(
                "P1",
                "yapi",
                "kalin_etiketli_madde",
                f"{len(kalin_maddeler)} madde",
                "Tekrarlanan '**Başlık:** Açıklama' şablonu (tipik LLM listeleme izi).",
                "Düz paragrafa çevir ya da kalın etiket olmadan yalın cümle kur.",
                tekrar=1,
            )
        )

    # 6. Mikro-paragraf duvarı (broetry)
    if secili_baglam != "edebi":
        bloklar = satir_paragraflari(gorunum.duz_yazi)
        if len(bloklar) >= 6:
            tek_cumlelik = sum(
                1
                for b in bloklar
                if len(cumle_parcalari(b)) <= 1
                and len(sozcukler(b)) <= 16
            )
            if (tek_cumlelik / len(bloklar)) > 0.72 and tek_cumlelik >= 5:
                bulgular.append(
                    bulgu(
                        "P1",
                        "yapi",
                        "mikro_paragraf_duvari",
                        f"{tek_cumlelik}/{len(bloklar)} satır",
                        "Aşırı parçalanmış tek satırlık paragraf duvarı.",
                        "İlişkili fikirleri 2-3 cümlelik doğal paragraflarda birleştir.",
                        tekrar=1,
                    )
                )

    # 7. Unicode stilize matematiksel fontlar (erişilebilirlik & arama sorunu)
    if UNICODE_STILIZE_RE.search(gorunum.ham):
        ornek_font = "".join(UNICODE_STILIZE_RE.findall(gorunum.ham)[:6])
        bulgular.append(
            bulgu(
                "P1",
                "erisilebilirlik",
                "unicode_stilize_font",
                f"{ornek_font}...",
                "Unicode matematiksel kalın/eğik font tespit edildi.",
                "Ekran okuyucular ve arama için düz UTF-8 metin kullan.",
                tekrar=1,
            )
        )

    # 8. [TDK] Cümle içi uzun çizgi (em-dash: —)
    # Boş satırdan sonra gelen satır başı konuşma çizgisi TDK'ye uygundur, yakalanmaz.
    orta_em_esl = list(re.finditer(r"(?m)(?<=[^\n\s])[ \t]*—", alintisiz))
    if orta_em_esl:
        bulgular.append(
            bulgu(
                "P2",
                "tdk",
                "tdk_uzun_cizgi",
                f"— ({len(orta_em_esl)} kez)",
                "[TDK] Uzun çizgi (—) Türkçede yalnızca satır başında konuşma çizgisidir.",
                "Cümleyi ikiye böl veya ara söz için virgül / bitişik kısa çizgi (-) kullan.",
                tekrar=len(orta_em_esl),
                konumlar=_konum_listesi(gorunum, orta_em_esl),
            )
        )

    # 9. [TDK] 've / veya / yahut' öncesi veya sonrası virgül
    virgul_ve_esl = list(
        re.finditer(rf",\s*{_VE_GRUBU}|{_VE_GRUBU}\s*,", alintisiz, flags=re.IGNORECASE)
    )
    if virgul_ve_esl:
        bulgular.append(
            bulgu(
                "P2",
                "tdk",
                "tdk_ve_virgul",
                virgul_ve_esl[0].group(0),
                "[TDK] 've / veya / yahut' bağlaçlarından önce veya sonra virgül konmaz.",
                "Gereksiz virgülü kaldır.",
                tekrar=len(virgul_ve_esl),
                konumlar=_konum_listesi(gorunum, virgul_ve_esl),
            )
        )

    # 10. [TDK] Yaygın birleşik/ayrı yazım hataları
    for kural_id, desen, aciklama, oneri in TDK_YAZIM_HATALARI:
        esl = list(re.finditer(desen, alintisiz, flags=re.IGNORECASE))
        if esl:
            bulgular.append(
                bulgu(
                    "P2",
                    "tdk",
                    kural_id,
                    esl[0].group(0),
                    aciklama,
                    oneri,
                    tekrar=len(esl),
                    konumlar=_konum_listesi(gorunum, esl),
                )
            )

    return bulgular


def main(argv: list[str] | None = None) -> int:
    utf8_konsol_ayarla()
    parser = argparse.ArgumentParser(
        description="Türkçe sözdizimi, yapı ve TDK tarayıcısı."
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

    sonuc: dict[str, Any] = {
        "baglam": args.baglam,
        "bulgular": yapi_tara(metin, baglam=args.baglam),
    }
    print(json.dumps(sonuc, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
