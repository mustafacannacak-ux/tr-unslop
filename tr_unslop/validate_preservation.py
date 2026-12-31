#!/usr/bin/env python3
"""Deterministik korunum kontrolü (`tr_unslop.validate_preservation`).

Orijinal ve düzenlenmiş metin arasında şunları karşılaştırır:
  1. Sayılar, yüzdeler (`%20` ↔ `yüzde 20` eşdeğer), ölçekler (`milyon`/`milyar`)
     ve birimler (`dakika`/`saat`, `TL`/`USD` vb.)
  2. Sayı–yakın bağlam eşleşmeleri (ör. `A %20, B %35` → `A %35, B %20` takası)
  3. URL'ler
  4. Dengeli tırnak içindeki doğrudan alıntılar
  5. Özel adlar (çok sözcüklü, cümle içi ve cümle başında kesmeli `Ankara'da` dahil)
  6. Olumsuzluk (kutup): fiil kökü/özne eşleşmesi (`artmamaktadır→artmaktadır`,
     `Satışlar arttı ama kâr artmadı→Satışlar artmadı ama kâr arttı`) ve
     `-lI` ↔ `-sIz` zıtlıkları (`sorunlu→sorunsuz`); `araştırmadır` ve `Ramazan`
     yanlış pozitif üretmez.
  7. İhtiyat/olasılık ifadeleri (sayı düşüşü dahil: iki `-ebilir`den birinin silinmesi)

Not: Örtük anlamsal çelişkiler veya yeni soyut kavram eklemeleri tamamen
deterministik yakalanamaz; kritik metinlerde insan kontrolü gerekir.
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
        TR_BUYUK_HARF,
        TR_HARF,
        TR_KUCUK_HARF,
        URL_RE,
        YER_TUTUCU_RE,
        dogrudan_alintilari_cikar,
        duz_yazi_gorunumu,
        nfkc,
        sozcukler,
        tr_kucuk,
        utf8_konsol_ayarla,
    )
else:
    import pathlib

    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from _prose import (
        ETIKET_RE,
        SAYI_RE,
        TR_BUYUK_HARF,
        TR_HARF,
        TR_KUCUK_HARF,
        URL_RE,
        YER_TUTUCU_RE,
        dogrudan_alintilari_cikar,
        duz_yazi_gorunumu,
        nfkc,
        sozcukler,
        tr_kucuk,
        utf8_konsol_ayarla,
    )

# 1) Yüzde eşdeğerliği normalizasyonu (`yüzde 20` ve `20%` → `%20`)
_YUZDE_YAZI_RE = re.compile(r"\byüzde\s+(\d+(?:[.,]\d+)?)", re.IGNORECASE)
_YUZDE_SON_RE = re.compile(r"\b(\d+(?:[.,]\d+)?)\s*%")

# Ölçek ve birim sözcükleri (çekim eki almış biçimler köküne indirgenir)
_OLCEKLER: tuple[str, ...] = ("trilyon", "milyar", "milyon", "bin", "kat")
_BIRIMLER: tuple[str, ...] = (
    "saniye", "dakika", "saat", "hafta", "gün", "yıl", "ay",
    "dolar", "euro", "avro", "try", "usd", "eur", "tl",
    "kilometre", "metre", "santimetre", "milimetre", "litre",
    "kilogram", "gram", "ton", "km", "cm", "mm", "kg", "gr", "lt",
    "gb", "mb", "kb", "tb", "ms", "ghz", "mhz", "khz", "hz",
    "volt", "amper", "watt", "kw", "mw", "sn", "dk",
    "katılımcı", "kullanıcı", "müşteri", "çalışan", "kişi",
    "ekip", "defa", "kez", "adet", "puan", "derece",
)
_OLCEK_RE = re.compile(r"^(?:" + "|".join(_OLCEKLER) + r")(?=['’\s]|$|[a-zçğıöşüâîû]{0,6}$)", re.IGNORECASE)
_BIRIM_RE = re.compile(
    r"^(" + "|".join(sorted(_BIRIMLER, key=len, reverse=True)) + r")(?=['’]|$|(?:d[ae]n|t[ae]n|d[ae]|t[ae]|y?l[ae]|y?[ae]|y?[ıiuü]|n?[ıiuü]n|l[ae]r\w*|l[ıiuü]k\w*|l[ıiuü]|s[ıiuü]|k)?$)",
    re.IGNORECASE,
)

# 2) İhtiyat / kiplik: ekler ve bağımsız sözcükler ayrı regex (aralık bazlı tekilleştirme ile 'olabilir' 1 kez sayılır)
IHTIYAT_EK_RE = re.compile(
    rf"\b[{TR_KUCUK_HARF}{TR_BUYUK_HARF}]+(?:abilir|ebilir|abileceği|ebileceği)\w*\b",
    re.IGNORECASE,
)
IHTIYAT_SOZ_RE = re.compile(
    r"\b(?:görünüyor|görünmektedir|muhtemelen|olası|olasılıkla|"
    r"tahminen|yaklaşık|belki|sanırım|galiba)\b",
    re.IGNORECASE,
)

# Yazıyla yazılan Türkçe sayılar (`bir` belirsiz olduğu için dışarıda; `yüz` yalnızca birim/ölçek önünde)
_YAZI_SAYILAR: dict[str, str] = {
    "sıfır": "0", "iki": "2", "üç": "3", "dört": "4", "beş": "5",
    "altı": "6", "yedi": "7", "sekiz": "8", "dokuz": "9", "on": "10",
    "yirmi": "20", "otuz": "30", "kırk": "40", "elli": "50",
    "altmış": "60", "yetmiş": "70", "seksen": "80", "doksan": "90",
}
_YAZI_SAYI_RE = re.compile(
    r"\b(" + "|".join(_YAZI_SAYILAR.keys()) + r")\b",
    re.IGNORECASE,
)
_YUZ_SAYI_RE = re.compile(
    r"\byüz\s+(?=(?:" + "|".join(_OLCEKLER + _BIRIMLER) + r")\b)",
    re.IGNORECASE,
)

# 3) Olumsuzluk (kutup): yalnızca küçük harfle başlayan gerçek çekimli olumsuz fiiller!
# (Ramazan/Yılmaz/Korkmaz gibi özel adları ve araştırmadır/çalışmadır gibi adlaştırmaları dışlar.)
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
    r"\b(?:değil(?:dir|di|ler|im|sin|iz|siniz)?|yok(?:tur|tu|sa|muş)?|hiç(?:bir)?|asla|hayır|olmaksızın)\b",
    re.IGNORECASE,
)
# Kökü -m ile biten olumlu fiiller (`gömüyor`, `yumuyor`, `emiyor`, `umuyor` olumsuz değildir)
_OLUMLU_M_FIIL_RE = re.compile(r"\b(?:göm|yum|em|um|doym|kım)[ıiuü]yor\w*\b")

# Büyük/küçük harf DUYARLI (re.IGNORECASE YOK) — özel adları (Ramazan, Yılmaz) asla yakalamaz!
_OLUMSUZ_FIIL_DESENLERI: tuple[re.Pattern[str], ...] = (
    re.compile(rf"\b([{TR_KUCUK_HARF}]{{2,}})m[ae]d[ıiuü](?:m|n|k|n[ıiuü]z|l[ae]r)?\b"),
    re.compile(rf"\b([{TR_KUCUK_HARF}]{{2,}})m[ıiuü]yor(?:um|sun|uz|sunuz|lar|du\w*|muş\w*)?\b"),
    re.compile(rf"\b([{TR_KUCUK_HARF}]{{2,}})m[ae]makt[ae](?:d[ıiuü]r\w*|y[ıiuü][mz]\w*)?\b"),
    re.compile(rf"\b([{TR_KUCUK_HARF}]{{2,}})m[ae]z(?:sin|siniz|ler|di\w*|miş\w*)?\b"),
    re.compile(rf"\b([{TR_KUCUK_HARF}]{{2,}})m[ae]y[ae]c[ae][kğ][{TR_KUCUK_HARF}]*\b"),
    re.compile(rf"\b([{TR_KUCUK_HARF}]{{2,}})m[ae]m[ıiuü]ş[{TR_KUCUK_HARF}]*\b"),
    re.compile(rf"\b([{TR_KUCUK_HARF}]{{2,}})m[ae]mal[ıi][{TR_KUCUK_HARF}]*\b"),
    # Olumsuz emir (-mAyIn, -mAsIn)
    re.compile(rf"\b([{TR_HARF}][{TR_KUCUK_HARF}]+)m[ae](?:y[ıi]n(?:[ıi]z)?|s[ıi]n(?:l[ae]r)?)\b"),
    # Olumsuz ulaç (-mAdAn)
    re.compile(rf"\b([{TR_HARF}][{TR_KUCUK_HARF}]+)m[ae]d[ae]n\b"),
    # Olumsuz sıfat-fiil (-mAdIğI / -mAdIk, -mAyAn)
    re.compile(rf"\b([{TR_HARF}][{TR_KUCUK_HARF}]+)m[ae]d[ıiuü][kğ][{TR_KUCUK_HARF}]*\b"),
    re.compile(rf"\b([{TR_HARF}][{TR_KUCUK_HARF}]+)m[ae]y[ae]n[{TR_KUCUK_HARF}]*\b"),
)

# -lI ↔ -sIz kutup değişimi (sorunlu ↔ sorunsuz, riskli ↔ risksiz)
_LI_RE = re.compile(rf"\b([{TR_KUCUK_HARF}]{{3,}})(?:lı|li|lu|lü)\b")
_SIZ_RE = re.compile(rf"\b([{TR_KUCUK_HARF}]{{3,}})(?:sız|siz|suz|süz)\b")
_LI_SIZ_ISTISNA = {"gün", "önem", "ilgi", "etki", "fark", "tüm", "aynı"}

# Sayı bağlam penceresi ve özel ad çıkarımı
_BAGLAM_STOP = {
    "ve", "veya", "ile", "bir", "bu", "şu", "o", "de", "da", "ise", "ama",
    "için", "gibi", "kadar", "olan", "olarak", "daha", "çok", "en", "hem",
}
_COK_SOZCUK_OZEL_RE = re.compile(
    rf"\b[{TR_BUYUK_HARF}][{TR_KUCUK_HARF}]+(?:[ \t]+[{TR_BUYUK_HARF}][{TR_KUCUK_HARF}]+)+\b"
)
_KESMELI_OZEL_RE = re.compile(
    rf"\b([{TR_BUYUK_HARF}][{TR_KUCUK_HARF}]+)['’][{TR_KUCUK_HARF}]+"
)
_KISALTMA_OZEL_RE = re.compile(rf"\b([{TR_BUYUK_HARF}]{{2,8}})\b")
_BIRIM_KISALTMA_DUR = {
    "TL", "TRY", "USD", "EUR", "GB", "MB", "KB", "TB", "MS", "HZ",
    "KHZ", "MHZ", "GHZ", "KM", "CM", "MM", "KG", "GR", "LT", "SN",
    "DK", "KW", "MW", "VE", "YA", "DA", "DE",
}
_BILINEN_OZEL_ADLAR = {
    "ahmet", "mehmet", "mustafa", "ali", "ayşe", "fatma", "zeynep", "elif",
    "can", "emre", "burak", "murat", "hasan", "hüseyin", "ibrahim", "ömer",
    "yusuf", "kerem", "deniz", "merve", "selin", "ece", "cem", "kaan", "eren",
    "oğuz", "serkan", "hakan", "kemal", "tarık", "leyla", "seda", "büşra",
    "pınar", "defne", "irem", "arda", "barış", "berk", "tuna", "umut", "öykü",
    "melis", "sinan", "onur", "volkan", "tolga", "tuba", "esra", "gamze",
    "damla", "mert", "berkay", "furkan", "enes", "sude", "naz", "yaren",
    "eylül", "beril", "türkiye", "istanbul", "ankara", "izmir", "bursa",
    "antalya", "adana", "konya", "gaziantep", "eskişehir", "trabzon",
}
_UNVAN_DUR = {"prof", "dr", "doç", "yrd", "av", "sayın", "sn", "bay", "bayan"}
_OZEL_AD_TOKEN_RE = re.compile(
    rf"([.!?…:;]\*{{0,2}}[ \t]+|[\n][ \t]*|(?:^|\n)[ \t]*[-•*][ \t]*\*{{0,2}}|^)?([{TR_BUYUK_HARF}][{TR_KUCUK_HARF}]+)(?:['’][{TR_KUCUK_HARF}]+)?"
)


def _norm_bosluk(metin: str) -> str:
    return re.sub(r"\s+", " ", metin).strip().lower()


def _yuzde_normalize(metin: str) -> str:
    t = nfkc(metin)
    t = _YUZDE_YAZI_RE.sub(r"%\1", t)
    t = _YUZDE_SON_RE.sub(r"%\1", t)
    t = _YUZ_SAYI_RE.sub("100 ", t)
    t = _YAZI_SAYI_RE.sub(lambda m: _YAZI_SAYILAR[tr_kucuk(m.group(1))], t)
    return t


def _miktar_imzalari_cikar(metin: str) -> list[str]:
    """Sayıları varsa ölçek ve birim kökleriyle birlikte çıkarır (ör. `14 dakika`, `5 milyon tl`, `%20`)."""
    temiz = URL_RE.sub(" ", _yuzde_normalize(metin))
    temiz = ETIKET_RE.sub(" ", temiz)
    temiz = YER_TUTUCU_RE.sub(" ", temiz)

    # Sayı ve takip eden sözcük token'larını sırayla tara
    tokenler = re.findall(
        rf"(?<!#)%\d+(?:[.,]\d+)*|(?<!#)\b\d+(?:[.,]\d+)*%?|[{TR_HARF}]+",
        temiz,
    )
    imzalar: list[str] = []
    i = 0
    while i < len(tokenler):
        tok = tokenler[i]
        if not SAYI_RE.fullmatch(tok):
            i += 1
            continue
        parcalar = [tok]
        j = i + 1
        if j < len(tokenler) and not SAYI_RE.fullmatch(tokenler[j]):
            aday_olcek = tr_kucuk(tokenler[j])
            m_olcek = None
            for olc in _OLCEKLER:
                if aday_olcek == olc or (
                    aday_olcek.startswith(olc) and len(aday_olcek) - len(olc) <= 4
                ):
                    m_olcek = olc
                    break
            if m_olcek:
                parcalar.append(m_olcek)
                j += 1
        if j < len(tokenler) and not SAYI_RE.fullmatch(tokenler[j]):
            aday_birim = tr_kucuk(tokenler[j])
            m_birim = _BIRIM_RE.match(aday_birim)
            if m_birim:
                parcalar.append(m_birim.group(1).lower())
        imzalar.append(" ".join(parcalar))
        i += 1
    return imzalar


def _sayi_komsulari(metin: str) -> dict[str, set[str]]:
    """Her sayının hemen sol/sağındaki anlamlı komşu sözcükleri çıkarır."""
    temiz = URL_RE.sub(" ", _yuzde_normalize(metin))
    temiz = ETIKET_RE.sub(" ", temiz)
    temiz = YER_TUTUCU_RE.sub(" ", temiz)
    tokenler = re.findall(
        rf"(?<!#)%\d+(?:[.,]\d+)*|(?<!#)\b\d+(?:[.,]\d+)*%?|[{TR_HARF}]+",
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
                if tok in duz_k[n2] and tok not in ori_k[n2]:
                    takaslar.append(f"'{tok}' bağı {n1} → {n2} olarak kaydı")
    return sorted(set(takaslar))


def _ihtiyat_say(metin: str) -> int:
    gor = duz_yazi_gorunumu(metin).alintisiz
    araliklar: set[tuple[int, int]] = set()
    for desen in (IHTIYAT_EK_RE, IHTIYAT_SOZ_RE):
        for m in desen.finditer(gor):
            araliklar.add((m.start(), m.end()))
    return len(araliklar)


def _olumsuzluk_analizi(metin: str) -> tuple[int, set[tuple[str, str]]]:
    """(toplam_olumsuzluk, {(sol_ozne_sozcuk, fiil_koku)}) döndürür."""
    gor = duz_yazi_gorunumu(metin).alintisiz
    temiz = _RETORIK_NEG_PAR_RE.sub(r"\1 ve", gor)
    temiz = _RETORIK_KALMIYOR_RE.sub("ve", temiz)
    temiz = _AI_NEGATIF_SIFAT_RE.sub("belirgin", temiz)

    soz_sayisi = len(OLUMSUZ_SOZ_RE.findall(temiz))
    fiil_sayisi = 0
    bagli_kokler: set[tuple[str, str]] = set()
    gorulen_araliklar: set[tuple[int, int]] = set()

    for desen in _OLUMSUZ_FIIL_DESENLERI:
        for m in desen.finditer(temiz):
            if _OLUMLU_M_FIIL_RE.fullmatch(m.group(0)):
                continue
            aralik = (m.start(), m.end())
            if aralik in gorulen_araliklar:
                continue
            gorulen_araliklar.add(aralik)
            fiil_sayisi += 1
            kok = tr_kucuk(m.group(1))
            # Aynı cümlecik içindeki sol komşu sözcüğü (özne ipucu) bul
            onceki = temiz[max(0, m.start() - 30) : m.start()]
            onceki_parca = re.split(r"[.!?,;:]|\b(?:ama|fakat|ancak|ve|veya|lakin)\b", onceki)[-1]
            adaylar = re.findall(rf"[{TR_HARF}]+", onceki_parca)
            if adaylar:
                bagli_kokler.add((tr_kucuk(adaylar[-1]), kok))

    return soz_sayisi + fiil_sayisi, bagli_kokler


def _li_siz_flip_bul(orijinal: str, duzenlenmis: str) -> list[str]:
    ori_t = tr_kucuk(duz_yazi_gorunumu(orijinal).alintisiz)
    duz_t = tr_kucuk(duz_yazi_gorunumu(duzenlenmis).alintisiz)

    ori_li = set(_LI_RE.findall(ori_t)) - _LI_SIZ_ISTISNA
    ori_siz = set(_SIZ_RE.findall(ori_t)) - _LI_SIZ_ISTISNA
    duz_li = set(_LI_RE.findall(duz_t)) - _LI_SIZ_ISTISNA
    duz_siz = set(_SIZ_RE.findall(duz_t)) - _LI_SIZ_ISTISNA

    flips: list[str] = []
    for kok in sorted((ori_li & duz_siz) - ori_siz):
        flips.append(f"'{kok}-lI' → '{kok}-sIz' kutup değişimi")
    for kok in sorted((ori_siz & duz_li) - ori_li):
        flips.append(f"'{kok}-sIz' → '{kok}-lI' kutup değişimi")
    return flips


def _ozel_adlari_cikar(metin: str) -> dict[str, str]:
    """Düz yazı içinde çok sözcüklü, kesmeli, kısaltmalı ve cümle içi/bilinen özel adları çıkarır.

    Markdown başlıkları (`# Araçlar`), tablolar ve kod blokları `duz_yazi` katmanında
    zaten maskelenmiş olduğu için başlık silme yanlış alarm üretmez.
    """
    temiz = duz_yazi_gorunumu(metin).duz_yazi
    bulunan: dict[str, str] = {}

    # 1. Kesme işareti alan her büyük harfli sözcük (cümle başında da özel addır: "Ankara'da")
    for m in _KESMELI_OZEL_RE.finditer(temiz):
        ad = m.group(1)
        k = tr_kucuk(ad)
        if k not in _UNVAN_DUR and len(k) >= 2:
            bulunan.setdefault(k, ad)

    # 2. Büyük harfli kısaltmalar (AWS, GCP, API, SQL vb. — birim kısaltmaları hariç)
    for m in _KISALTMA_OZEL_RE.finditer(temiz):
        kis = m.group(1)
        if kis not in _BIRIM_KISALTMA_DUR:
            bulunan.setdefault(kis, kis)

    # 3. Çok sözcüklü özel adlar (satır sonunu ASLA aşmaz: `[ \t]+`)
    for m in _COK_SOZCUK_OZEL_RE.finditer(temiz):
        for p in m.group(0).split():
            k = tr_kucuk(p)
            if k not in _UNVAN_DUR and len(k) >= 2:
                bulunan.setdefault(k, p)

    # 4. Cümle içi tekil büyük harfli adlar + cümle başında bilinen kişi/şehir adları
    for m in _OZEL_AD_TOKEN_RE.finditer(temiz):
        ad = m.group(2)
        k = tr_kucuk(ad)
        if k in _UNVAN_DUR or len(k) < 2:
            continue
        if m.group(1) is not None:
            if k in _BILINEN_OZEL_ADLAR:
                bulunan.setdefault(k, ad)
            continue
        if m.start(2) > 0 and temiz[m.start(2) - 1] in "*\"“«([":
            if k in _BILINEN_OZEL_ADLAR:
                bulunan.setdefault(k, ad)
            continue
        bulunan.setdefault(k, ad)

    return bulunan


def korunum_dogrula(orijinal: str, duzenlenmis: str) -> dict[str, Any]:
    """Orijinal ve düzenlenmiş metin arasındaki deterministik korunum kontrolü."""
    ori_norm = nfkc(orijinal)
    duz_norm = nfkc(duzenlenmis)

    # 1. Sayılar + ölçek + birim (Counter ile çokluk duyarlı, `%20` ↔ `yüzde 20` eşit)
    ori_sayac = collections.Counter(_miktar_imzalari_cikar(ori_norm))
    duz_sayac = collections.Counter(_miktar_imzalari_cikar(duz_norm))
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
    dusen_ozel_adlar = sorted(
        ori_ozel[k] for k in set(ori_ozel.keys()) - set(duz_ozel.keys())
    )
    eklenen_ozel_adlar = sorted(
        duz_ozel[k] for k in set(duz_ozel.keys()) - set(ori_ozel.keys())
    )

    # 6. Olumsuzluk (sayı + özne/fiil kökü takası + `-lI ↔ -sIz`)
    ori_olumsuz, ori_bagli = _olumsuzluk_analizi(ori_norm)
    duz_olumsuz, duz_bagli = _olumsuzluk_analizi(duz_norm)
    olumsuzluk_baglam_kaydi: list[str] = []
    if ori_olumsuz == duz_olumsuz and ori_bagli and ori_bagli != duz_bagli:
        ori_soz_kume = set(tr_kucuk(s) for s in sozcukler(ori_norm))
        for ozne_duz, kok_duz in duz_bagli - ori_bagli:
            if ozne_duz in ori_soz_kume and any(kok == kok_duz for _, kok in ori_bagli - duz_bagli):
                olumsuzluk_baglam_kaydi.append(
                    f"'{kok_duz}' fiilinin olumsuzluğu '{ozne_duz}' öznesine kaymış görünüyor"
                )
    li_siz_flips = _li_siz_flip_bul(ori_norm, duz_norm)
    olumsuzluk_uyarisi = (
        ori_olumsuz != duz_olumsuz
        or bool(olumsuzluk_baglam_kaydi)
        or bool(li_siz_flips)
    )

    # 7. İhtiyat / kiplik sayısı (2 → 1 düşüşü de yakalanır!)
    ori_ihtiyat = _ihtiyat_say(ori_norm)
    duz_ihtiyat = _ihtiyat_say(duz_norm)
    kiplik_uyarisi = ori_ihtiyat > 0 and duz_ihtiyat < ori_ihtiyat

    ori_sozcuk = len(sozcukler(duz_yazi_gorunumu(ori_norm).duz_yazi))
    duz_sozcuk = len(sozcukler(duz_yazi_gorunumu(duz_norm).duz_yazi))
    kelime_farki_yuzde = (
        round(((duz_sozcuk - ori_sozcuk) / ori_sozcuk) * 100.0, 1) if ori_sozcuk else 0.0
    )

    uyarilar: list[str] = []
    if eklenen_sayilar:
        uyarilar.append(
            f"Orijinalde olmayan miktar/sayı eklendi: {', '.join(eklenen_sayilar)}"
        )
    if dusen_sayilar:
        uyarilar.append(f"Orijinaldeki miktar/sayı kayboldu: {', '.join(dusen_sayilar)}")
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
    if ori_olumsuz != duz_olumsuz:
        uyarilar.append(
            f"Olumsuzluk (kutup) sayısı değişti ({ori_olumsuz} → {duz_olumsuz}); "
            "anlam tersine dönmüş olabilir."
        )
    if olumsuzluk_baglam_kaydi:
        uyarilar.append(
            f"Olumsuzluk bağlamı değişti: {'; '.join(olumsuzluk_baglam_kaydi)}"
        )
    if li_siz_flips:
        uyarilar.append(f"Ek kutup değişimi tespit edildi: {'; '.join(li_siz_flips)}")
    if kiplik_uyarisi:
        uyarilar.append(
            f"İhtiyat/olasılık ifadesi sayısı azaldı ({ori_ihtiyat} → {duz_ihtiyat}); "
            "iddianın kesinlik derecesi güçlenmiş olabilir."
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
        "olumsuzluk_baglam_kaydi": olumsuzluk_baglam_kaydi,
        "li_siz_flips": li_siz_flips,
        "kiplik_uyarisi": kiplik_uyarisi,
        "uyarilar": uyarilar,
    }


def main(argv: list[str] | None = None) -> int:
    utf8_konsol_ayarla()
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
