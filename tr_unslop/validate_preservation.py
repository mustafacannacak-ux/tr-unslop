#!/usr/bin/env python3
"""Deterministik korunum kontrolü (`tr_unslop.validate_preservation`).

Orijinal ve düzenlenmiş metin arasında şunları karşılaştırır:
  1. Sayılar, yüzdeler ve yıllar (tekrar sayısıyla birlikte, hashtag/URL hariç)
  2. Sayı–yakın bağlam eşleşmeleri (ör. `A %20, B %35` → `A %35, B %20` takası)
  3. URL'ler
  4. Dengeli tırnak içindeki doğrudan alıntılar
  5. Özel adlar (çok sözcüklü öbekler ve cümle içi büyük harfli adlar)
  6. Olumsuzluk (kutup) sayısı (ör. `artmadı` → `arttı`)
  7. İhtiyat/olasılık ifadeleri (`-ebilir/-abilir`, `olası`, `muhtemelen`, `yaklaşık` vb.)

Not: Bu araç örtük anlamsal çelişkileri veya bağlamsal nedensellik değişimlerini
yakalayamaz; kritik metinlerde insan kontrolünün yerine geçmez.
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from typing import Any

if __package__:
    from ._prose import (
        ETIKET_RE,
        SAYI_RE,
        URL_RE,
        YER_TUTUCU_RE,
        dogrudan_alintilari_cikar,
        duz_yazi_gorunumu,
        nfkc,
        sozcukler,
        tr_kucuk,
    )
else:
    import pathlib

    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from _prose import (
        ETIKET_RE,
        SAYI_RE,
        URL_RE,
        YER_TUTUCU_RE,
        dogrudan_alintilari_cikar,
        duz_yazi_gorunumu,
        nfkc,
        sozcukler,
        tr_kucuk,
    )

# 1) İhtiyat / kiplik: ekler ve bağımsız sözcükler ayrı regex (standalone kaçmaz)
IHTIYAT_EK_RE = re.compile(
    r"\b[a-zçğıöşü]+(?:abilir|ebilir|abileceği|ebileceği)\w*\b",
    re.IGNORECASE,
)
IHTIYAT_SOZ_RE = re.compile(
    r"\b(?:olabilir|görünüyor|görünmektedir|muhtemelen|olası|olasılıkla|"
    r"tahminen|yaklaşık|belki|sanırım|galiba)\b",
    re.IGNORECASE,
)

# 2) Olumsuzluk (kutup) kontrolü
# AI retorik negatif paralellikleri temizlendiğinde yanlış pozitif vermesin diye normalize edilir.
_RETORIK_NEG_PAR_RE = re.compile(
    r"\b(?:sadece|yalnızca)\s+([^.,!?\n]{2,60}?)\s+(?:değil|kalmıyor|\w+m[ıiuü]yor)\s*[,;]?\s+aynı\s+zamanda\b",
    re.IGNORECASE,
)
_RETORIK_KALMIYOR_RE = re.compile(
    r"\b\w+m[ıiuü]yor\s*[,;]?\s+aynı\s+zamanda\b",
    re.IGNORECASE,
)
_AI_NEGATIF_SIFAT_RE = re.compile(r"\byadsınamaz\b", re.IGNORECASE)
OLUMSUZ_SOZ_RE = re.compile(
    r"\b(?:değil\w*|yok\w*|hiç\w*|asla|hayır|olmaksızın)\b",
    re.IGNORECASE,
)
OLUMSUZ_FIIL_RE = re.compile(
    r"\b[a-zçğıöşü]{2,}(?:m[ae](?:d[ıiuü]|z|y[ae]c[ae]k|m[ıiuü]ş|mal[ıi])|m[ıiuü]yor)\w*\b",
    re.IGNORECASE,
)

# 3) Sayı bağlam penceresi için yok sayılacak kısa/genel bağlaçlar
_BAGLAM_STOP = {
    "ve", "veya", "ile", "bir", "bu", "şu", "o", "de", "da", "ise", "ama",
    "için", "gibi", "kadar", "olan", "olarak", "daha", "çok", "en", "hem",
}

# 4) Özel ad çıkarımı
_COK_SOZCUK_OZEL_RE = re.compile(
    r"\b[A-ZÇĞİÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][a-zçğıöşü]+)+\b"
)
_UNVAN_DUR = {"prof", "dr", "doç", "yrd", "av", "sayın", "sn", "bay", "bayan"}
_OZEL_AD_TOKEN_RE = re.compile(
    r"([.!?…:;]\*{0,2}\s+|[\n]\s*|(?:^|\n)\s*[-•*]\s*\*{0,2}|^)?([A-ZÇĞİÖŞÜ][a-zçğıöşü]+)(?:['’][a-zçğıöşü]+)?"
)


def _norm_bosluk(metin: str) -> str:
    return re.sub(r"\s+", " ", metin).strip().lower()


def _sayilari_listele(metin: str) -> list[str]:
    temiz = URL_RE.sub(" ", nfkc(metin))
    temiz = ETIKET_RE.sub(" ", temiz)
    temiz = YER_TUTUCU_RE.sub(" ", temiz)
    return SAYI_RE.findall(temiz)


def _sayi_komsulari(metin: str) -> dict[str, set[str]]:
    """Her sayının hemen sol/sağındaki anlamlı komşu sözcükleri çıkarır."""
    temiz = URL_RE.sub(" ", nfkc(metin))
    temiz = ETIKET_RE.sub(" ", temiz)
    temiz = YER_TUTUCU_RE.sub(" ", temiz)
    # Sayı ve sözcük token'larını sırayla yakala
    tokenler = re.findall(
        r"(?<!#)%\d+(?:[.,]\d+)*|(?<!#)\b\d+(?:[.,]\d+)*%?|[a-zA-ZçğıöşüÇĞİÖŞÜ]+",
        temiz,
    )
    komsular: dict[str, set[str]] = collections.defaultdict(set)
    for i, tok in enumerate(tokenler):
        if not SAYI_RE.fullmatch(tok):
            continue
        for j in (i - 1, i + 1):
            if 0 <= j < len(tokenler):
                aday = tokenler[j]
                if SAYI_RE.fullmatch(aday):
                    continue
                kucuk = tr_kucuk(aday)
                if kucuk not in _BAGLAM_STOP:
                    komsular[tok].add(kucuk)
    return komsular


def _sayi_takasi_var_mi(orijinal: str, duzenlenmis: str) -> list[str]:
    """İki ortak sayı arasında yakın bağlam sözcüğünün çapraz değiştiğini yakalar."""
    ori_k = _sayi_komsulari(orijinal)
    duz_k = _sayi_komsulari(duzenlenmis)
    ortak = sorted(set(ori_k.keys()) & set(duz_k.keys()))
    if len(ortak) < 2:
        return []

    takaslar: list[str] = []
    for n1 in ortak:
        for tok in ori_k[n1]:
            if tok in duz_k[n1]:
                continue
            for n2 in ortak:
                if n2 == n1:
                    continue
                # tok orijinalde n2'ye ait değilken düzenlenmişte n2'ye taşındıysa takas!
                if tok in duz_k[n2] and tok not in ori_k[n2]:
                    takaslar.append(f"'{tok}' bağı {n1} → {n2} olarak kaydı")
    return sorted(set(takaslar))


def _ihtiyat_say(metin: str) -> int:
    gor = duz_yazi_gorunumu(metin).alintisiz
    return len(IHTIYAT_EK_RE.findall(gor)) + len(IHTIYAT_SOZ_RE.findall(gor))


def _olumsuzluk_say(metin: str) -> int:
    gor = duz_yazi_gorunumu(metin).alintisiz
    # AI retorik negatif paralelliklerini ve 'yadsınamaz' gibi sıfatları anlamsal olumsuzluktan ayır
    temiz = _RETORIK_NEG_PAR_RE.sub(r"\1 ve", gor)
    temiz = _RETORIK_KALMIYOR_RE.sub("ve", temiz)
    temiz = _AI_NEGATIF_SIFAT_RE.sub("belirgin", temiz)
    soz = OLUMSUZ_SOZ_RE.findall(temiz)
    fiil = OLUMSUZ_FIIL_RE.findall(temiz)
    return len(soz) + len(fiil)


def _ozel_adlari_cikar(metin: str) -> dict[str, str]:
    """Çok sözcüklü özel ad öbekleri ve cümle içi büyük harfli adların gövdelerini çıkarır."""
    gor = duz_yazi_gorunumu(metin).kodsuz
    temiz = URL_RE.sub(" ", gor)
    temiz = ETIKET_RE.sub(" ", temiz)
    temiz = YER_TUTUCU_RE.sub(" ", temiz)

    bulunan: dict[str, str] = {}

    # 1. Çok sözcüklü özel adlar (cümle başında da olsa yakalanır: "Ayşe Kaya", "Ali Demir")
    for m in _COK_SOZCUK_OZEL_RE.finditer(temiz):
        parcalar = m.group(0).split()
        for p in parcalar:
            k = tr_kucuk(p)
            if k not in _UNVAN_DUR and len(k) >= 2:
                bulunan.setdefault(k, p)

    # 2. Cümle içi tekil büyük harfli özel adlar (kesme öncesi gövde)
    for m in _OZEL_AD_TOKEN_RE.finditer(temiz):
        onceki = m.group(1)
        ad = m.group(2)
        if onceki is not None:
            # Cümle/satır/liste başı tekil sözcük — özel ad olduğu kesin değil
            continue
        # Hemen öncesinde kalın etiket işareti (**) veya açılış tırnağı varsa atla
        if m.start(2) > 0 and temiz[m.start(2) - 1] in "*\"“«([":
            continue
        k = tr_kucuk(ad)
        if k not in _UNVAN_DUR and len(k) >= 2:
            bulunan.setdefault(k, ad)

    return bulunan


def korunum_dogrula(orijinal: str, duzenlenmis: str) -> dict[str, Any]:
    """Orijinal ve düzenlenmiş metin arasındaki deterministik korunum kontrolü."""
    ori_norm = nfkc(orijinal)
    duz_norm = nfkc(duzenlenmis)

    # 1. Sayılar (Counter ile çokluk duyarlı)
    ori_sayac = collections.Counter(_sayilari_listele(ori_norm))
    duz_sayac = collections.Counter(_sayilari_listele(duz_norm))
    dusen_sayilar = sorted((ori_sayac - duz_sayac).elements())
    eklenen_sayilar = sorted((duz_sayac - ori_sayac).elements())

    # 2. Sayı–bağlam takası
    sayi_takaslari = _sayi_takasi_var_mi(ori_norm, duz_norm)
    sayi_eslesme_uyarisi = bool(sayi_takaslari)

    # 3. URL'ler
    ori_urller = set(URL_RE.findall(ori_norm))
    duz_urller = set(URL_RE.findall(duz_norm))
    dusen_urller = sorted(ori_urller - duz_urller)
    eklenen_urller = sorted(duz_urller - ori_urller)

    # 4. Doğrudan alıntılar (dengeli tırnak çıkarımı)
    ori_alintilar = dogrudan_alintilari_cikar(ori_norm)
    duz_kucuk = _norm_bosluk(duz_norm)
    dusen_alintilar = [a for a in ori_alintilar if _norm_bosluk(a) not in duz_kucuk]

    # 5. Özel adlar
    ori_ozel = _ozel_adlari_cikar(ori_norm)
    duz_ozel = _ozel_adlari_cikar(duz_norm)
    # Cümle başındaki tekil sözcüğün küçük harfe inmesi sorun değil;
    # gövdesi karşı metinde tamamen yoksa (veya yerine başka özel ad geldiyse) uyar.
    dusen_ozel_adlar = sorted(
        ori_ozel[k] for k in set(ori_ozel.keys()) - set(duz_ozel.keys())
    )
    eklenen_ozel_adlar = sorted(
        duz_ozel[k] for k in set(duz_ozel.keys()) - set(ori_ozel.keys())
    )

    # 6. Olumsuzluk (kutup) sayısı
    ori_olumsuz = _olumsuzluk_say(ori_norm)
    duz_olumsuz = _olumsuzluk_say(duz_norm)
    olumsuzluk_uyarisi = ori_olumsuz != duz_olumsuz

    # 7. İhtiyat/kiplik sayısı
    ori_ihtiyat = _ihtiyat_say(ori_norm)
    duz_ihtiyat = _ihtiyat_say(duz_norm)
    kiplik_uyarisi = ori_ihtiyat > 0 and duz_ihtiyat == 0

    ori_sozcuk = len(sozcukler(duz_yazi_gorunumu(ori_norm).duz_yazi))
    duz_sozcuk = len(sozcukler(duz_yazi_gorunumu(duz_norm).duz_yazi))
    kelime_farki_yuzde = (
        round(((duz_sozcuk - ori_sozcuk) / ori_sozcuk) * 100.0, 1) if ori_sozcuk else 0.0
    )

    uyarilar: list[str] = []
    if eklenen_sayilar:
        uyarilar.append(
            f"Orijinalde olmayan sayı eklendi (uydurma riski): {', '.join(eklenen_sayilar)}"
        )
    if dusen_sayilar:
        uyarilar.append(f"Orijinaldeki sayı kayboldu: {', '.join(dusen_sayilar)}")
    if sayi_eslesme_uyarisi:
        uyarilar.append(
            f"Sayıların bağlam eşleşmesi değişti: {'; '.join(sayi_takaslari)}"
        )
    if dusen_urller:
        uyarilar.append(f"Orijinaldeki URL kayboldu: {', '.join(dusen_urller)}")
    if eklenen_urller:
        uyarilar.append(f"Orijinalde olmayan URL eklendi: {', '.join(eklenen_urller)}")
    if dusen_alintilar:
        uyarilar.append(f"{len(dusen_alintilar)} doğrudan alıntı değiştirildi veya silindi.")
    if dusen_ozel_adlar:
        uyarilar.append(
            f"Orijinaldeki özel ad kayboldu veya değişti: {', '.join(dusen_ozel_adlar)}"
        )
    if eklenen_ozel_adlar:
        uyarilar.append(
            f"Orijinalde olmayan özel ad eklendi: {', '.join(eklenen_ozel_adlar)}"
        )
    if olumsuzluk_uyarisi:
        uyarilar.append(
            f"Olumsuzluk (kutup) sayısı değişti ({ori_olumsuz} → {duz_olumsuz}); "
            "anlam tersine dönmüş olabilir."
        )
    if kiplik_uyarisi:
        uyarilar.append(
            "Orijinaldeki ihtiyat/olasılık ifadesi ('-ebilir', 'muhtemelen', 'olası', "
            "'yaklaşık', 'görünüyor' vb.) düzenlenmiş metinde kayboldu."
        )

    durum = "INCELEME_GEREKIR" if uyarilar else "GECTI"
    return {
        "durum": durum,
        "orijinal_sozcuk": ori_sozcuk,
        "duzenlenmis_sozcuk": duz_sozcuk,
        "kelime_farki_yuzde": kelime_farki_yuzde,
        "dusen_sayilar": dusen_sayilar,
        "eklenen_sayilar": eklenen_sayilar,
        "sayi_eslesme_uyarisi": sayi_eslesme_uyarisi,
        "sayi_takaslari": sayi_takaslari,
        "dusen_urller": dusen_urller,
        "eklenen_urller": eklenen_urller,
        "dusen_alintilar": dusen_alintilar,
        "dusen_ozel_adlar": dusen_ozel_adlar,
        "eklenen_ozel_adlar": eklenen_ozel_adlar,
        "olumsuzluk_uyarisi": olumsuzluk_uyarisi,
        "kiplik_uyarisi": kiplik_uyarisi,
        "uyarilar": uyarilar,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Orijinal ve düzenlenmiş Türkçe metin arasında korunum kontrolü."
    )
    parser.add_argument("orijinal", type=str, help="Orijinal UTF-8 metin dosyası.")
    parser.add_argument("duzenlenmis", type=str, help="Düzenlenmiş UTF-8 metin dosyası.")
    args = parser.parse_args(argv)

    with open(args.orijinal, encoding="utf-8") as fh:
        ori = fh.read()
    with open(args.duzenlenmis, encoding="utf-8") as fh:
        duz = fh.read()

    sonuc = korunum_dogrula(ori, duz)
    print(json.dumps(sonuc, ensure_ascii=False, indent=2))
    return 0 if sonuc["durum"] == "GECTI" else 1


if __name__ == "__main__":
    raise SystemExit(main())
