#!/usr/bin/env python3
"""Deterministik korunum kontrolü (`tr_unslop.validate_preservation`).

Orijinal ve düzenlenmiş metin arasında şunları karşılaştırır:
  1. Sayılar, yüzdeler (`%20` ↔ `yüzde 20`), ölçekler (`milyon`/`milyar`) ve birimler
  2. Sayı–yakın bağlam eşleşmeleri (ör. `A %20, B %35` → `A %35, B %20`)
  3. Kod blokları (` ``` ` / `~~~`) ve satır içi kod (birebir korunum)
  4. URL'ler (sondaki cümle noktalaması temizlenmiş)
  5. Dengeli tırnak içindeki doğrudan alıntılar
  6. Türkçe ay ve gün adları (`ocak` ↔ `mart`, `Perşembe` ↔ `perşembe` eşdeğer)
  7. Özel adlar (çok sözcüklü, kesmeli, kısaltmalı ve cümle içi/bilinen adlar)
  8. Olumsuzluk (kutup): tablo/`>` alıntı blokları dahil (`-memeli`, `-mezse`,
     `-mese`, `-meyip`, olumsuz emir, `-mAdAn`, `-mAdIğI`, `-mAyAn`, özne-fiil
     kök takası ve `-lI ↔ -sIz` zıtlıkları)
  9. İhtiyat/olasılık ifadelerinin sayıca korunması (`olabilir` 1 kez sayılır)

Not: `GECTI` sonucu anlamın tamamen korunduğunu garanti etmez; regex ve
biçimbilim tabanlı bu kontrol örtük anlamsal çelişkileri yakalayamaz.
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from decimal import Decimal
from typing import Any

if __package__:
    from ._prose import (
        ETIKET_RE,
        KOD_BLOGU_RE,
        SATIR_ICI_KOD_RE,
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
        url_temizle,
        utf8_konsol_ayarla,
    )
    from .morph_backend import AD_FIIL_ISTISNALARI, BicimbilimCozumleyici, varsayilan_cozumleyici
    from .nli_backend import VARSAYILAN_NLI_MODELI, NLISkorlayici, nli_korunum_dogrula
else:
    import pathlib

    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from _prose import (
        ETIKET_RE,
        KOD_BLOGU_RE,
        SATIR_ICI_KOD_RE,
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
        url_temizle,
        utf8_konsol_ayarla,
    )
    from morph_backend import AD_FIIL_ISTISNALARI, BicimbilimCozumleyici, varsayilan_cozumleyici
    from nli_backend import VARSAYILAN_NLI_MODELI, NLISkorlayici, nli_korunum_dogrula

# 1) Yüzde ve yazıyla sayı normalizasyonu
# Eksi işareti yalnızca sayının önünde ve aralık/bileşik dışında ("10-20", "COVID-19") sayılır
_EKSI = r"(?:(?<![\w.,%)\]-])-)?"
_MIKTAR_RE = re.compile(
    rf"(?<!#){_EKSI}%\d+(?:[.,]\d+)*|(?<!#){_EKSI}\b\d+(?:[.,]\d+)*%?"
)
_EKSI_YAZI_RE = re.compile(r"\beksi\s+(?=%?\d)", re.IGNORECASE)
_UST_SIMGE_RE = re.compile(r"(?<=\d)[⁺⁻]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+")
_KESIR_RE = re.compile(r"(?<=\d)(?=[¼½¾⅐-⅞])")
_YUZDE_YAZI_RE = re.compile(r"\byüzde\s+(\d+(?:[.,]\d+)?)", re.IGNORECASE)
_YUZDE_SON_RE = re.compile(r"\b(\d+(?:[.,]\d+)?)\s*%")

_OLCEKLER: tuple[str, ...] = ("trilyon", "milyar", "milyon", "bin", "kat")
_BIRIMLER: tuple[str, ...] = (
    "milisaniye", "saniye", "dakika", "saat", "hafta", "gün", "yıl", "ay",
    "lira", "dolar", "euro", "avro", "try", "usd", "eur", "tl",
    "kilometre", "metre", "santimetre", "milimetre", "litre",
    "kilogram", "gram", "ton", "km", "cm", "mm", "kg", "gr", "lt",
    "gb", "mb", "kb", "tb", "ms", "ghz", "mhz", "khz", "hz",
    "volt", "amper", "watt", "kw", "mw", "sn", "dk",
    "katılımcı", "kullanıcı", "müşteri", "çalışan", "kişi",
    "ekip", "defa", "kez", "adet", "puan", "derece",
)
# Eş birimler tek ada indirilir: "14 ms" ↔ "14 milisaniye"
_BIRIM_ES: dict[str, str] = {
    "milisaniye": "ms", "saniye": "sn", "dakika": "dk", "lira": "tl", "try": "tl",
    "dolar": "usd", "euro": "eur", "avro": "eur", "kilometre": "km", "santimetre": "cm",
    "milimetre": "mm", "kilogram": "kg", "gram": "gr", "litre": "lt",
}
_BIRIM_RE = re.compile(
    r"^(" + "|".join(sorted(_BIRIMLER, key=len, reverse=True)) + r")(?=['’]|$|(?:d[ae]n|t[ae]n|d[ae]|t[ae]|y?l[ae]|y?[ae]|y?[ıiuü]|n?[ıiuü]n|l[ae]r\w*|l[ıiuü]k\w*|l[ıiuü]|s[ıiuü]|k)?$)",
    re.IGNORECASE,
)

# 2) İhtiyat / kiplik (aralık tekilleştirmeli — 'olabilir' 1 kez sayılır)
IHTIYAT_EK_RE = re.compile(
    rf"\b[{TR_KUCUK_HARF}{TR_BUYUK_HARF}]+(?:abilir|ebilir|abileceği|ebileceği)\w*\b",
    re.IGNORECASE,
)
_IHTIYAT_SOZLUKSEL_ISTISNA_RE = re.compile(
    r"^(?:sürdürülebilir|ölçeklenebilir|erişilebilir|kullanılabilir|okunabilir|"
    r"taşınabilir|yönetilebilir|yenilenebilir|ölçülebilir|görülebilir|güvenilir|"
    r"uygulanabilir|doğrulanabilir|anlaşılabilir|paylaşılabilir|genişletilebilir)\w*$",
    re.IGNORECASE,
)
IHTIYAT_SOZ_RE = re.compile(
    r"\b(?:görünüyor|görünmektedir|muhtemelen|olası|olasılıkla|"
    r"tahminen|yaklaşık|belki|sanırım|galiba)\b",
    re.IGNORECASE,
)

# Yazıyla sayılar: "yirmi beş" ↔ 25, "beş bin üç yüz" ↔ 5.300, "iki buçuk milyon" ↔ 2,5 milyon
_BIRLER: dict[str, int] = {
    "bir": 1, "iki": 2, "üç": 3, "dört": 4, "dörd": 4, "beş": 5,
    "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9,
}
_ONLAR: dict[str, int] = {
    "on": 10, "yirmi": 20, "otuz": 30, "kırk": 40, "elli": 50,
    "altmış": 60, "yetmiş": 70, "seksen": 80, "doksan": 90,
}
_BUYUKLER: dict[str, int] = {"bin": 10**3, "milyon": 10**6, "milyar": 10**9, "trilyon": 10**12}


def _sayi_ek_deseni(a: str, i: str) -> str:
    """Ünlü uyumuna göre sayı ekleri; "5 binada" içindeki `bina` böylece `bin` sayılmaz."""
    return (
        rf"(?:y?{a}|[yns]?{i}|s{i}n(?:{i}n|{a}|[dt]{a}n?)|[dt]{a}n?|n?{i}n|l{a}r{i}?"
        rf"|{i}?nc{i}\w*|l{i}(?:k\w*)?|y?l{a})"
    )


_EK_INCE = _sayi_ek_deseni("e", "[iü]")
_EK_KALIN = _sayi_ek_deseni("a", "[ıu]")
_SAYI_OGESI = (
    r"(?:\d+(?:[.,]\d+)*"
    rf"|(?:iki|üç|dört|dörd|beş|yedi|sekiz|yirmi|elli|yetmiş|seksen|bin|bir){_EK_INCE}?"
    rf"|(?:altı|dokuz|on|otuz|kırk|altmış|doksan|milyon|milyar|trilyon|buçuk){_EK_KALIN}?"
    r"|sıfır|yüz)(?!\w)"
)
_SAYI_OBEGI_RE = re.compile(
    rf"(?<![\w.,#]){_SAYI_OGESI}(?:(?:[ \t]+|[ \t]*\n[ \t]*){_SAYI_OGESI})*", re.IGNORECASE
)
_SAYI_KOKU_RE = re.compile(
    "(" + "|".join(sorted((*_BIRLER, *_ONLAR, *_BUYUKLER, "buçuk", "yüz", "sıfır"), key=len, reverse=True)) + ")"
)
_BINLIK_RE = re.compile(r"[1-9]\d{0,2}(?:\.\d{3})+(?:,\d+)?")
_SONRAKI_SOZ_RE = re.compile(rf"\s+([{TR_HARF}]+)")
_ONCEKI_SOZ_RE = re.compile(rf"([{TR_HARF}]+)\s+$")

# Eşsesli sayılar: "su altı kamerası", "elmayı yedi". `_BELIRSIZ_IM` ile işaretlenen
# sayı, yalnızca karşı metinde başka bir sayı değiştiyse fark sayılır.
_BELIRSIZ_IM = "¦"
_ALTI_ONCESI = {
    "su", "yer", "deniz", "toprak", "zemin", "ayak", "masa", "bilinç", "çatı", "yastık",
    "koltuk", "yaş", "köprü", "merdiven", "deri", "cilt", "dil", "göz", "diz", "bel", "buz",
    "radar", "sıfır", "ortalama", "standart", "tezgah", "tezgâh", "kemer", "güverte",
}
_YEDI_SONRASI = {
    "ve", "ama", "fakat", "ancak", "sonra", "çünkü", "bile", "de", "da", "mi", "ki", "diye",
}

# 3) Türkçe ay ve gün adları (küçük/büyük harf duyarsız takip; özel ad alarmını önler)
_AYLAR: tuple[str, ...] = (
    "ocak", "şubat", "mart", "nisan", "mayıs", "haziran",
    "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık",
)
_GUNLER: tuple[str, ...] = (
    "pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi", "pazar",
)
_AY_GUN_EK = r"((?:[dt][ae](?:n|ki\w*)?|y?[ae]|y?[ıiuü]|n?[ıiuü]n|l[ae]r\w*)?)"
# "ocağın", "aralığa": ünsüz yumuşaması; "martı" (kuş) hariç
_AY_RE = re.compile(
    r"\b(?!martı\b)(" + "|".join(_AYLAR) + r"|ocağ|aralığ)" + _AY_GUN_EK + r"\b",
    re.IGNORECASE,
)
_GUN_RE = re.compile(r"\b(" + "|".join(_GUNLER) + r")" + _AY_GUN_EK + r"\b", re.IGNORECASE)
# Ekli biçimi gündelik bir adla da çakışanlar ("pazara", "ocağı", "ekimi"): yalnızca
# karşı metinde başka bir ay/gün belirdiyse değişiklik sayılır.
_BELIRSIZ_AY_GUN = {"ocak", "mart", "ekim", "aralık", "pazar"}
# Komşu sözcüğün gündelik anlamı kesinleştirdiği durumlar: "pazar payı", "güven aralığı"
_GUNDELIK_ONCESI: dict[str, set[str]] = {
    "pazar": {
        "iç", "dış", "hedef", "serbest", "küresel", "yerel", "uluslararası", "niş", "ortak",
        "dijital", "yeni", "büyük", "potansiyel",
    },
    "aralık": {
        "bir", "geniş", "dar", "belirli", "değer", "zaman", "tarih", "fiyat", "yaş", "güven",
        "sayı", "sıcaklık", "frekans",
    },
    "ekim": {"tohum", "saç", "buğday", "ağaç", "organ"},
    "ocak": {"maden", "taş", "kömür", "gazlı", "mutfak"},
}
_GUNDELIK_SONRASI: dict[str, tuple[str, ...]] = {
    "pazar": (
        "pay", "araştırma", "analiz", "lider", "büyüklü", "yeri", "koşul", "fiyat", "segment",
        "taleb", "talep", "hacm", "değer", "strateji", "ekonomi", "trend", "eğilim", "dinami",
        "rekabet", "konum", "potansiyel", "tezgâh", "tezgah",
    ),
    "ekim": ("dikim", "nöbet", "alan", "makine"),
}
_TAKVIM_SONRASI = ("ay", "gün", "sabah", "akşam", "gece", "öğle")

# 4) Olumsuzluk (kutup)
_RETORIK_NEG_PAR_RE = re.compile(
    r"\b(?:sadece|yalnızca)\s+([^.,!?\n]{2,80}?)\s+(?:değil|kalm\w+|\w+m[ıiuü]yor)\s*[,;]?\s+aynı\s+zamanda\b",
    re.IGNORECASE,
)
_RETORIK_KALMIYOR_RE = re.compile(
    r"\b(?:\w+m[ıiuü]yor|kalm(?:az|ayıp|ayarak|amakta\w*))\s*[,;]?\s+aynı\s+zamanda\b",
    re.IGNORECASE,
)
# Silinmesi istenen klişeler: olumsuzlukları içerik taşımaz
_AI_NEGATIF_SIFAT_RE = re.compile(
    r"\byadsınamaz\b|\bunutmamak\s+(?:gerekir|gerekiyor|lazım)(?:\s+ki)?\b", re.IGNORECASE
)

OLUMSUZ_SOZ_RE = re.compile(
    r"\b(?:değil\w*|yok(?:tur|tu|sa|muş)?|hiç(?:bir)?|asla|hayır)\b",
    re.IGNORECASE,
)
# "ne hız ne kalite" bağlacı ("ne zaman ... ne kadar" gibi soru öbekleri hariç)
_NE_DISI = r"(?!(?:kadar|zaman|olursa|var|gibi|yazık|ise|demek|için|tür|şekilde|oldu|olacak|yap\w*)\b)"
_NE_NE_RE = re.compile(
    rf"\bne\s+(?:de\s+)?{_NE_DISI}[^.,!?;:\n]{{1,40}}?,?\s+ne\s+(?:de\s+)?{_NE_DISI}\w"
)
# Kökü -m ile biten olumlu fiiller (gömüyor, yumuyor)
_OLUMLU_M_FIIL_RE = re.compile(r"(?:göm|yum)[ıiuü]yor\w*")

# Metin eşleştirmeden önce `tr_kucuk` ile küçültülür; böylece cümle başı da kapsanır.
_H = f"[{TR_KUCUK_HARF}]"
_OLUMSUZ_FIIL_DESENLERI: tuple[re.Pattern[str], ...] = tuple(
    re.compile(rf"\b({_H}{{2,}}){ek}\b")
    for ek in (
        # Görülen geçmiş (-mAdI, -mAdIysA)
        rf"m[ae]d[ıiuü](?:m|n|k|n[ıiuü]z|l[ae]r|ys[ae]{_H}*)?",
        # Şimdiki (-mIyor, -mIyorsA, -mIyordu)
        rf"m[ıiuü]yor{_H}*",
        # Mastar ve ad-fiil (-mAmAk, -mAmAktA, -mAmAsI, -mAmAyA). Yalın "-mAmA"
        # ("yapmama izin ver") iyelikli olumlu ad-fiille çakıştığından alınmaz.
        rf"m(?:ama|eme)(?:k|s[ıi]|y[ıiae]|l[ae]r|m[ıi]z|n[ıi]z){_H}*",
        # Geniş zaman ve şartı (-mAz, -mAzdI, -mAzsA, -mAzken)
        rf"m[ae]z(?:s[ıi]n(?:[ıi]z)?|l[ae]r|d[ıi]{_H}*|m[ıi]ş{_H}*|s[ae]{_H}*|ken)?",
        # Geniş zaman 1. çoğul (-mAyIz)
        r"m[ae]y[ıi]z",
        # Dilek / şart (-mAsA)
        rf"m[ae]s[ae](?:m|n|k|n[ıi]z|l[ae]r|yd[ıi]{_H}*)?",
        # Gelecek (-mAyAcAk)
        rf"m[ae]y[ae]c[ae][kğ]{_H}*",
        # Duyulan geçmiş (-mAmIş)
        rf"m[ae]m[ıiuü]ş{_H}*",
        # Gereklilik (-mAmAlI)
        rf"m(?:amal[ıi]|emeli){_H}*",
        # Emir / istek (-mAyIn, -mAsIn, -mAyAlIm, -mAyAyIm)
        r"m[ae](?:y[ıi]n(?:[ıi]z)?|s[ıi]n(?:l[ae]r)?|y[ae]l[ıi]m|y[ae]y[ıi]m)",
        # Olumsuz olasılık (-mAyAbilir)
        rf"m[ae]y[ae]bil{_H}*",
        # Ulaçlar (-mAdAn, -mAyIp, -mAyIncA, -mAksIzIn)
        r"m[ae](?:d[ae]n|y[ıi]p|y[ıi]nc[ae]|ks[ıi]z[ıi]n)",
        # Sıfat-fiil ve adlar (-mAdIk, -mAdIğI, -mAyAn, -mAyIş)
        rf"m[ae](?:d[ıiuü][kğ]|y[ae]n|y[ıi]ş){_H}*",
    )
)
# Geniş zaman 1. tekil (-mAm). "Gelmem gerek" olumlu olduğundan yalnızca yan
# cümle sonunda sayılır.
_OLUMSUZ_MAM_RE = re.compile(
    rf"\b({_H}{{2,}})m[ae]m(?=\s*(?:[.!?,;:|\n…]|$)|\s+(?:ama|fakat|ancak|çünkü|ki)\b)"
)

# -ma/-me ile biten gerçek adlar: "firmadan", "kademeden", "sinemam" olumsuz değildir
_MA_ILE_BITEN_ADLAR = {
    "aşama", "cuma", "çeşme", "diploma", "dogma", "drama", "elma", "firma",
    "forma", "hurma", "kademe", "kelime", "klima", "koma", "krema", "mahkeme",
    "paradigma", "plazma", "platforma", "roma", "sinema", "şema", "tema", "travma",
}
_AD_CEKIMI_SONLARI = ("dan", "den", "mam", "mem", "yız", "yiz")
_OLUMSUZ_SANILAN_SOZLER = {"namaz", "tamam", "hamam", "yamamak", "yamaması"}
_MAZ_SOYADLARI = {"yılmaz", "korkmaz", "durmaz", "solmaz", "sönmez", "dönmez", "yenilmez"}

# -lI ↔ -sIz kutup değişimi
_LI_RE = re.compile(rf"\b([{TR_KUCUK_HARF}]{{3,}})(?:lı|li|lu|lü)\b")
_SIZ_RE = re.compile(rf"\b([{TR_KUCUK_HARF}]{{3,}})(?:sız|siz|suz|süz)\b")
_LI_SIZ_ISTISNA = {"gün", "önem", "ilgi", "etki", "fark", "tüm", "aynı"}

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
_AY_GUN_KUME = set(_AYLAR) | set(_GUNLER)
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


def _korunum_norm(metin: str) -> str:
    """NFKC uygular ama sayıya bitişik üs ve kesirleri ayrı tutar (`10²` ≠ `102`)."""
    t = _UST_SIMGE_RE.sub(lambda m: "^" + m.group(0), metin or "")
    return nfkc(_KESIR_RE.sub(" ", t)).replace("\u2212", "-")


def _tirnak_norm(metin: str) -> str:
    """Tırnak biçimlerini (`“ ” « »`) düz tırnağa eşitleyip boşlukları sadeleştirir."""
    return _norm_bosluk(re.sub(r"[“”«»]", '"', metin))


def _sayi_yaz(deger: Decimal) -> str:
    metin = format(deger, "f")
    if "." in metin:
        metin = metin.rstrip("0").rstrip(".")
    return metin.replace(".", ",")


def _rakam_oku(tok: str) -> Decimal | None:
    """`1.000` → 1000, `2,5`/`2.5` → 2.5; tarih ve sürüm gibi çok parçalılar → None."""
    if _BINLIK_RE.fullmatch(tok):
        tok = tok.replace(".", "")
    if len(re.findall(r"[.,]", tok)) > 1:
        return None
    return Decimal(tok.replace(",", "."))


def _essesli_mi(kok: str, onceki: str, sonraki: str, birim_var: bool, tumce_sonu: bool) -> str:
    """Tek başına duran `altı`/`yedi` için "sayi", "degil" veya "belirsiz" döndürür."""
    if kok == "altı" and onceki:
        if onceki == "yaş" or (onceki in _ALTI_ONCESI and not birim_var):
            return "degil"
        if birim_var:
            return "sayi"
        # "kablo altı döşemesi" (iyelikli ad) veya "masanın altı."
        if re.search(r"[aeıioöuü]s[ıiuü]$", sonraki) or (tumce_sonu and re.search(r"[ıiuü]n$", onceki)):
            return "belirsiz"
    if kok == "yedi" and onceki and onceki != "saat" and (tumce_sonu or sonraki in _YEDI_SONRASI):
        return "belirsiz"
    return "sayi"


def _sayi_obegi_cevir(m: re.Match[str]) -> str:
    """Bir sayı öbeğini rakama çevirir; art arda gelen bağımsız sayıları ayrı tutar."""
    metin = m.string
    sonra = metin[m.end() : m.end() + 40]
    s = _SONRAKI_SOZ_RE.match(sonra)
    sonraki = tr_kucuk(s.group(1)) if s else ""
    birim_var = bool(sonraki) and bool(
        _BIRIM_RE.match(sonraki) or re.match(r"(?:kat|kere|yaş|sayfa|madde)", sonraki)
    )
    o = _ONCEKI_SOZ_RE.search(metin[max(0, m.start() - 40) : m.start()])
    onceki = tr_kucuk(o.group(1)) if o else ""

    ogeler = m.group(0).split()
    kucukler = [tr_kucuk(x) for x in ogeler]
    # "yüz bir anda kızardı", "bin bir çeşit": sayı değil
    if kucukler in (["yüz", "bir"], ["bin", "bir"]) and not birim_var:
        return m.group(0)

    sonuc: list[str] = []
    grup: list[str] = []
    toplam, ara = Decimal(0), Decimal(0)
    # `basamak`: bundan küçük basamaklar eklenebilir; `son_buyuk`: son bin/milyon değeri
    basamak, son_buyuk = 10**15, 10**15

    def kapat(son_mu: bool) -> None:
        nonlocal toplam, ara, basamak, son_buyuk
        if not grup:
            return
        ham = " ".join(grup)
        yazim = _sayi_yaz(toplam + ara)
        if len(grup) == 1:
            tek = tr_kucuk(grup[0])
            yuzdeli = onceki == "yüzde" and not sonuc
            if tek[0].isdigit():
                yazim = tek.replace(".", "") if _BINLIK_RE.fullmatch(tek) else tek
            elif yuzdeli:
                pass
            elif tek in ("yüz", "bin"):
                yazim = yazim if son_mu and birim_var else ham
            elif tek == "bir" or (tek not in _BIRLER and tek not in _ONLAR and tek != "sıfır"):
                yazim = ham  # belgisiz "bir" ve tek başına ekli sayılar ("ikinci", "altında")
            elif tek in ("altı", "yedi"):
                tumce_sonu = son_mu and not s and not sonra.startswith(("'", "’"))
                tur = _essesli_mi(
                    tek, onceki if not sonuc else "", sonraki if son_mu else "",
                    son_mu and birim_var, tumce_sonu,
                )
                yazim = {"sayi": yazim, "degil": ham, "belirsiz": yazim + _BELIRSIZ_IM}[tur]
        sonuc.append(yazim)
        grup.clear()
        toplam, ara, basamak, son_buyuk = Decimal(0), Decimal(0), 10**15, 10**15

    for sira, (ham, k) in enumerate(zip(ogeler, kucukler)):
        if k[0].isdigit():
            deger = _rakam_oku(k)
            # "5 bin 300"
            if not (grup and ara == 0 and son_buyuk < 10**15 and deger is not None and deger < son_buyuk):
                kapat(False)
            grup.append(ham)
            if deger is None:
                kapat(sira == len(ogeler) - 1)
            else:
                ara, basamak = deger, 0
            continue
        eslesme = _SAYI_KOKU_RE.match(k)
        assert eslesme is not None
        kok = eslesme.group(1)
        for deneme in range(2):
            uydu = True
            if kok == "sıfır":
                uydu = not grup
                basamak = 0 if uydu else basamak
            elif kok in _BIRLER and basamak > 1:
                ara, basamak = ara + _BIRLER[kok], 1
            elif kok in _ONLAR and basamak > 10:
                ara, basamak = ara + _ONLAR[kok], 10
            elif kok == "yüz" and basamak > 100:
                ara, basamak = ara + 100, 100
            elif kok == "yüz" and basamak == 1 and 2 <= ara <= 9:
                ara, basamak = ara * 100, 100
            elif kok == "buçuk" and ara > 0 and ara == ara.to_integral_value():
                ara, basamak = ara + Decimal("0.5"), 0
            elif kok in _BUYUKLER and _BUYUKLER[kok] < son_buyuk and (ara > 0 or kok == "bin"):
                son_buyuk = basamak = _BUYUKLER[kok]
                toplam, ara = toplam + (ara or 1) * son_buyuk, Decimal(0)
            else:
                uydu = False
            if uydu or deneme:
                break
            kapat(False)
        if not uydu:
            sonuc.append(ham)  # öncesinde sayı olmayan "buçuk", "milyon"
            continue
        grup.append(ham)
        if k != kok:  # ek alan öge öbeği bitirir
            kapat(sira == len(ogeler) - 1)
    kapat(True)
    return " ".join(sonuc)


def _yuzde_normalize(metin: str) -> str:
    t = _SAYI_OBEGI_RE.sub(_sayi_obegi_cevir, nfkc(metin))
    t = _YUZDE_YAZI_RE.sub(r"%\1", t)
    t = _YUZDE_SON_RE.sub(r"%\1", t)
    return _EKSI_YAZI_RE.sub("-", t)


def _kodlari_cikar(metin: str) -> collections.Counter[str]:
    # Unicode normalizasyonu bilinçli olarak yok: kodda `x²` ile `x2` farklıdır.
    ham = (metin or "").replace("\r\n", "\n")
    bloklar = [b.strip() for b in KOD_BLOGU_RE.findall(ham)]
    bloksuz = KOD_BLOGU_RE.sub(" ", ham)
    satir_ici = [s.strip() for s in SATIR_ICI_KOD_RE.findall(bloksuz)]
    return collections.Counter(bloklar + satir_ici)


def _miktar_imzalari_cikar(
    metin: str,
) -> tuple[collections.Counter[str], collections.Counter[str]]:
    """(imzalar, belirsiz) sayaçları; belirsizler (`altı`, `yedi`) ilkinde de sayılır."""
    temiz = URL_RE.sub(" ", _yuzde_normalize(metin))
    temiz = ETIKET_RE.sub(" ", temiz)
    temiz = YER_TUTUCU_RE.sub(" ", temiz)
    tokenler = re.findall(
        rf"{_MIKTAR_RE.pattern}|[{TR_HARF}]+|{_BELIRSIZ_IM}",
        temiz,
    )
    imzalar: collections.Counter[str] = collections.Counter()
    belirsiz: collections.Counter[str] = collections.Counter()
    i = 0
    while i < len(tokenler):
        tok = tokenler[i]
        if not _MIKTAR_RE.fullmatch(tok):
            i += 1
            continue
        parcalar = [tok]
        j = i + 1
        if j < len(tokenler) and not _MIKTAR_RE.fullmatch(tokenler[j]):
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
        if j < len(tokenler) and not _MIKTAR_RE.fullmatch(tokenler[j]):
            aday_birim = tr_kucuk(tokenler[j])
            m_birim = _BIRIM_RE.match(aday_birim)
            if m_birim:
                birim = tr_kucuk(m_birim.group(1))
                parcalar.append(_BIRIM_ES.get(birim, birim))
        imza = " ".join(parcalar)
        imzalar[imza] += 1
        if i + 1 < len(tokenler) and tokenler[i + 1] == _BELIRSIZ_IM:
            belirsiz[imza] += 1
        i += 1
    return imzalar, belirsiz


def _sayi_komsulari(metin: str) -> dict[str, set[str]]:
    temiz = URL_RE.sub(" ", _yuzde_normalize(metin))
    temiz = ETIKET_RE.sub(" ", temiz)
    temiz = YER_TUTUCU_RE.sub(" ", temiz)
    tokenler = re.findall(
        rf"{_MIKTAR_RE.pattern}|[{TR_HARF}]+",
        temiz,
    )
    komsular: dict[str, set[str]] = collections.defaultdict(set)
    for i, tok in enumerate(tokenler):
        if not _MIKTAR_RE.fullmatch(tok):
            continue
        for j in (i - 1, i + 1):
            if 0 <= j < len(tokenler):
                aday = tokenler[j]
                if _MIKTAR_RE.fullmatch(aday):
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


def _ay_gun_cikar(
    metin: str,
) -> tuple[collections.Counter[str], collections.Counter[str], collections.Counter[str]]:
    """(aylar, günler, belirsiz) sayaçlarını döndürür; belirsizler ilk ikisinde de sayılır."""
    temiz = duz_yazi_gorunumu(metin).kodsuz
    temiz = URL_RE.sub(" ", temiz)
    aylar: collections.Counter[str] = collections.Counter()
    gunler: collections.Counter[str] = collections.Counter()
    belirsiz: collections.Counter[str] = collections.Counter()
    for desen, sayac in ((_AY_RE, aylar), (_GUN_RE, gunler)):
        for m in desen.finditer(temiz):
            ad = re.sub(r"ğ$", "k", tr_kucuk(m.group(1)))
            o = _ONCEKI_SOZ_RE.search(temiz[max(0, m.start() - 30) : m.start()])
            s = _SONRAKI_SOZ_RE.match(temiz[m.end() : m.end() + 30])
            onceki = tr_kucuk(o.group(1)) if o else ""
            sonraki = tr_kucuk(s.group(1)) if s else ""
            takvim = not m.group(2) and sonraki.startswith(_TAKVIM_SONRASI)
            if not takvim and (
                onceki in _GUNDELIK_ONCESI.get(ad, ())
                or (not m.group(2) and sonraki.startswith(_GUNDELIK_SONRASI.get(ad, ("\0",))))
            ):
                continue
            sayac[ad] += 1
            # "bu aralık" hem ay hem mesafe olabilir
            gosterme = ad == "aralık" and onceki in {"bu", "şu", "o", "her"} and not takvim
            if ad in _BELIRSIZ_AY_GUN and (m.group(2) or gosterme):
                belirsiz[ad] += 1
    return aylar, gunler, belirsiz


def _sayac_farki(
    eski: collections.Counter[str],
    yeni: collections.Counter[str],
    belirsiz: collections.Counter[str],
) -> list[str]:
    """`eski`de olup `yeni`de olmayanlar; karşılık yoksa belirsiz (eşsesli) olanları eler."""
    fark = eski - yeni
    if not (yeni - eski):
        fark = fark - belirsiz
    return sorted(fark.elements())


def _ad_metni(metin: str) -> str:
    """Özel ad taraması için düz yazı + tablo veri hücreleri (başlık satırı hariç)."""
    gorunum = duz_yazi_gorunumu(metin)
    satirlar = gorunum.kodsuz.splitlines()
    hucreler: list[str] = []
    for i, satir in enumerate(satirlar):
        s = satir.strip()
        if not (len(s) > 1 and s.startswith("|") and s.endswith("|")):
            continue
        sonraki = satirlar[i + 1].strip() if i + 1 < len(satirlar) else ""
        if re.fullmatch(r"[\s|:\-]+", s) or re.fullmatch(r"\|[\s|:\-]*-[\s|:\-]*", sonraki):
            continue
        hucreler.extend(h.strip() for h in s.strip("|").split("|"))
    return "\n".join([gorunum.duz_yazi, *hucreler])


def _ihtiyat_say(metin: str) -> int:
    gor = duz_yazi_gorunumu(metin).alintisiz
    araliklar: set[tuple[int, int]] = set()
    for desen in (IHTIYAT_EK_RE, IHTIYAT_SOZ_RE):
        for m in desen.finditer(gor):
            if desen is IHTIYAT_EK_RE and _IHTIYAT_SOZLUKSEL_ISTISNA_RE.fullmatch(m.group(0)):
                continue
            araliklar.add((m.start(), m.end()))
    return len(araliklar)


_EMIR_TOKEN_RE = re.compile(rf"[{TR_HARF}]+|[.!?…;:\n|]")
_ETIKET_SATIRI_RE = re.compile(r"[ \t]*(?:[-*+•▪►→]|\d+[.)]|#{1,6}|\|)[ \t]*")
_EMIR_ZARFLARI = {"asla", "sakın", "hiç", "lütfen", "artık", "hemen", "bir", "daha", "böyle"}
_YONELMELI_EMIRLER = {"basma", "dokunma", "girme", "bakma", "gitme", "geçme"}


def _ma_sozu_mu(tok: str) -> bool:
    return len(tok) >= 4 and tok[-2:] in ("ma", "me")


def _bagli_ad_fiil_mi(tokenler: list[str], idx: int) -> bool:
    """`ekleme ve silme kolaylaştı`: bağlı -mA dizisi başka bir sözcüğe bağlanıyorsa addır."""
    j = idx
    sinir = min(len(tokenler), idx + 20)  # uzun zincirlerde karesel süreyi önler
    while j + 2 < sinir and tokenler[j + 1] in ("ve", "veya", "ile") and _ma_sozu_mu(tokenler[j + 2]):
        j += 2
    return j > idx and j + 1 < len(tokenler) and tokenler[j + 1][0].isalpha() and (
        tokenler[j + 1] not in {"ama", "fakat", "ancak", "çünkü", "ve", "veya"}
    )


def _etiket_ad_fiili_mi(temiz: str, bas: int, son: int, sonraki: str | None) -> bool:
    """Madde, başlık ve hücredeki noktasız `Silme`, `Kayıt ekleme` işlem adıdır.

    `- Parolayı paylaşma` gibi nesnesi belirtme/yönelme ekli maddeler emirdir.
    """
    if sonraki not in (None, "\n", "|"):
        return False
    satir_basi = temiz.rfind("\n", 0, bas) + 1
    onek = _ETIKET_SATIRI_RE.match(temiz, satir_basi, bas)
    if onek is None:
        return False
    sozler = re.findall(rf"[{TR_HARF}]+", re.split(r"[|.!?:;]", temiz[onek.end() : bas])[-1])
    if not sozler:
        return True
    if _EMIR_ZARFLARI & set(sozler):
        return False
    sol = sozler[-1]
    if re.search(r"[ıiuü]$|[aeıioöuü][yn][ae]$|[dt][ae]n?$", sol):
        return False
    return not (temiz[bas:son] in _YONELMELI_EMIRLER and sol[-1] in "ae")


def _olumsuz_emir_say(
    temiz: str,
    cozumleyici: BicimbilimCozumleyici,
) -> list[tuple[str, str]]:
    """Cümle sonu / bağlam uygun olumsuz 2. tekil emir `-mA` sözcüklerini döndürür.

    `değiştirme işlemi`, `silme butonu`, `araştırma` gibi ad-fiil kullanımlarını
    `cozumleyici.olumsuz_emir_mi(...)` ile eler.
    """
    tokenler = list(_EMIR_TOKEN_RE.finditer(temiz))
    sozler = [m.group(0) for m in tokenler]
    bulunan: list[tuple[str, str]] = []
    for idx, m in enumerate(tokenler):
        tok = m.group(0)
        if not re.fullmatch(rf"[{TR_HARF}]+", tok):
            continue
        k = tr_kucuk(tok)
        if not _ma_sozu_mu(k):
            continue
        if _bagli_ad_fiil_mi(sozler, idx) or _etiket_ad_fiili_mi(
            temiz, m.start(), m.end(), sozler[idx + 1] if idx + 1 < len(sozler) else None
        ):
            continue

        sonraki_soz: str | None = None
        cumle_sonu = True
        if idx + 1 < len(tokenler):
            nxt = tokenler[idx + 1].group(0)
            if nxt in (".", "!", "?", "…", ";", ":", "\n", "|"):
                cumle_sonu = True
                sonraki_soz = None
            else:
                cumle_sonu = False
                sonraki_soz = nxt

        if cozumleyici.olumsuz_emir_mi(tok, sonraki_sozcuk=sonraki_soz, cumle_sonu_mu=cumle_sonu):
            onceki = temiz[max(0, m.start() - 30) : m.start()]
            onceki_parca = re.split(r"[.!?,;:|]|\b(?:ama|fakat|ancak|ve|veya|lakin)\b", onceki)[-1]
            adaylar = re.findall(rf"[{TR_HARF}]+", onceki_parca)
            sol = tr_kucuk(adaylar[-1]) if adaylar else ""
            bulunan.append((sol, k[:-2]))
    return bulunan


def _olumsuzluk_analizi(
    metin: str,
    cozumleyici: BicimbilimCozumleyici | None = None,
) -> tuple[int, set[tuple[str, str]]]:
    """(toplam_olumsuzluk, {(sol_ozne_sozcuk, fiil_koku)}) döndürür.

    Tablo satırlarını ve `>` alıntı bloklarını da kapsar (yalnızca kod ve URL hariç).
    """
    ozgun = URL_RE.sub(" ", duz_yazi_gorunumu(metin).kodsuz)
    for soyadi in re.finditer(rf"(?<=[{TR_KUCUK_HARF}] )[{TR_BUYUK_HARF}]{_H}+m[ae]z\b", ozgun):
        if tr_kucuk(soyadi.group(0)) in _MAZ_SOYADLARI:
            bas, son = soyadi.span()
            ozgun = ozgun[:bas] + "x" * (son - bas) + ozgun[son:]
    temiz = tr_kucuk(ozgun)
    temiz = _RETORIK_NEG_PAR_RE.sub(r"\1 ve", temiz)
    temiz = _RETORIK_KALMIYOR_RE.sub("ve", temiz)
    temiz = _AI_NEGATIF_SIFAT_RE.sub("belirgin", temiz)

    soz_sayisi = len(OLUMSUZ_SOZ_RE.findall(temiz)) + len(_NE_NE_RE.findall(temiz))
    fiil_sayisi = 0
    bagli_kokler: set[tuple[str, str]] = set()
    gorulen_araliklar: set[tuple[int, int]] = set()

    for desen in (*_OLUMSUZ_FIIL_DESENLERI, _OLUMSUZ_MAM_RE):
        for m in desen.finditer(temiz):
            soz = m.group(0)
            if soz in _OLUMSUZ_SANILAN_SOZLER or _OLUMLU_M_FIIL_RE.fullmatch(soz):
                continue
            govde = temiz[m.start(1) : m.end(1) + 2]
            if soz.endswith(_AD_CEKIMI_SONLARI) and govde in _MA_ILE_BITEN_ADLAR:
                continue
            if desen is _OLUMSUZ_MAM_RE and govde in AD_FIIL_ISTISNALARI:
                continue
            aralik = (m.start(), m.end())
            if aralik in gorulen_araliklar:
                continue
            gorulen_araliklar.add(aralik)
            fiil_sayisi += 1
            kok = m.group(1)
            onceki = temiz[max(0, m.start() - 30) : m.start()]
            onceki_parca = re.split(r"[.!?,;:|]|\b(?:ama|fakat|ancak|ve|veya|lakin)\b", onceki)[-1]
            adaylar = re.findall(rf"[{TR_HARF}]+", onceki_parca)
            if adaylar:
                bagli_kokler.add((adaylar[-1], kok))

    emir_sayisi = 0
    aktif_coz = cozumleyici if cozumleyici is not None else varsayilan_cozumleyici(False)
    for sol, kok in _olumsuz_emir_say(temiz, aktif_coz):
        emir_sayisi += 1
        if sol:
            bagli_kokler.add((sol, kok))

    return soz_sayisi + fiil_sayisi + emir_sayisi, bagli_kokler


def _li_siz_flip_bul(orijinal: str, duzenlenmis: str) -> list[str]:
    ori_t = tr_kucuk(duz_yazi_gorunumu(orijinal).kodsuz)
    duz_t = tr_kucuk(duz_yazi_gorunumu(duzenlenmis).kodsuz)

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

    Markdown başlıkları, tablo başlık satırları ve kod blokları taranmaz; tablo veri
    hücreleri ayrı satır sayılır. Ay ve gün adları ayrı takip edildiği için burada atlanır.
    """
    temiz = _ad_metni(metin)
    bulunan: dict[str, str] = {}

    for m in _KESMELI_OZEL_RE.finditer(temiz):
        ad = m.group(1)
        k = tr_kucuk(ad)
        if k not in _UNVAN_DUR and k not in _AY_GUN_KUME and len(k) >= 2:
            bulunan.setdefault(k, ad)

    for m in _KISALTMA_OZEL_RE.finditer(temiz):
        kis = m.group(1)
        if kis not in _BIRIM_KISALTMA_DUR:
            bulunan.setdefault(kis, kis)

    for m in _COK_SOZCUK_OZEL_RE.finditer(temiz):
        parcalar = [p for p in m.group(0).split() if tr_kucuk(p) not in _AY_GUN_KUME]
        if len(parcalar) < 2:
            continue
        for p in parcalar:
            k = tr_kucuk(p)
            if k not in _UNVAN_DUR and len(k) >= 2:
                bulunan.setdefault(k, p)

    for m in _OZEL_AD_TOKEN_RE.finditer(temiz):
        ad = m.group(2)
        k = tr_kucuk(ad)
        if k in _UNVAN_DUR or k in _AY_GUN_KUME or len(k) < 2:
            continue
        if m.group(1) is not None:
            if k in _BILINEN_OZEL_ADLAR:
                bulunan.setdefault(k, ad)
            continue
        if m.start(2) > 0 and temiz[m.start(2) - 1] in "*\"“«([":
            if k in _BILINEN_OZEL_ADLAR:
                bulunan.setdefault(k, ad)
            continue
        # Emoji/sembol ile başlayan satırın ilk sözcüğünü özel ad sayma (örn. "🚀 Büyük heyecanla")
        satir_basi = temiz.rfind("\n", 0, m.start(2)) + 1
        onek = temiz[satir_basi : m.start(2)].strip()
        if onek and not re.search(rf"[{TR_HARF}0-9]", onek):
            if k in _BILINEN_OZEL_ADLAR:
                bulunan.setdefault(k, ad)
            continue
        bulunan.setdefault(k, ad)

    return bulunan


def korunum_dogrula(
    orijinal: str,
    duzenlenmis: str,
    *,
    bicimbilim: bool = False,
    bicimbilim_cozumleyici: BicimbilimCozumleyici | None = None,
    nli: bool = False,
    nli_model: str = VARSAYILAN_NLI_MODELI,
    nli_skorlayici: NLISkorlayici | None = None,
) -> dict[str, Any]:
    """Orijinal ve düzenlenmiş metin arasındaki deterministik (ve isteğe bağlı
    biçimbilim / NLI) korunum kontrolü.
    """
    ori_norm = _korunum_norm(orijinal)
    duz_norm = _korunum_norm(duzenlenmis)

    aktif_cozumleyici: BicimbilimCozumleyici
    if bicimbilim_cozumleyici is not None:
        aktif_cozumleyici = bicimbilim_cozumleyici
    elif bicimbilim:
        aktif_cozumleyici = varsayilan_cozumleyici(tercih_zeyrek=True)
    else:
        aktif_cozumleyici = varsayilan_cozumleyici(tercih_zeyrek=False)

    # 1. Sayılar + ölçek + birim
    ori_sayac, ori_sayi_belirsiz = _miktar_imzalari_cikar(ori_norm)
    duz_sayac, duz_sayi_belirsiz = _miktar_imzalari_cikar(duz_norm)
    dusen_sayilar = _sayac_farki(ori_sayac, duz_sayac, ori_sayi_belirsiz)
    eklenen_sayilar = _sayac_farki(duz_sayac, ori_sayac, duz_sayi_belirsiz)

    # 2. Sayı–bağlam takası
    sayi_takaslari = _sayi_takasi_var_mi(ori_norm, duz_norm)
    sayi_eslesme_uyarisi = bool(sayi_takaslari)

    # 3. Kod blokları ve satır içi kod (birebir korunum)
    ori_kod = _kodlari_cikar(orijinal)
    duz_kod = _kodlari_cikar(duzenlenmis)
    dusen_kodlar = sorted((ori_kod - duz_kod).elements())
    eklenen_kodlar = sorted((duz_kod - ori_kod).elements())
    kod_uyarisi = bool(dusen_kodlar or eklenen_kodlar)

    # 4. URL'ler (sondaki cümle noktalaması temizlenmiş)
    ori_urller = {url_temizle(u) for u in URL_RE.findall(ori_norm)}
    duz_urller = {url_temizle(u) for u in URL_RE.findall(duz_norm)}
    dusen_urller = sorted(ori_urller - duz_urller)
    eklenen_urller = sorted(duz_urller - ori_urller)

    # 5. Doğrudan alıntılar
    ori_alintilar = dogrudan_alintilari_cikar(ori_norm)
    duz_kucuk = _tirnak_norm(duz_norm)
    dusen_alintilar = [a for a in ori_alintilar if _tirnak_norm(a) not in duz_kucuk]
    # Kaynakta (tırnaksız bile) geçmeyen yeni alıntı uydurma sayılır
    ori_kucuk = _tirnak_norm(ori_norm)
    eklenen_alintilar = [
        a
        for a in dogrudan_alintilari_cikar(duz_norm)
        if _tirnak_norm(a).strip('" ').rstrip(".,!?…") not in ori_kucuk
    ]

    # 6. Ay ve gün adları (büyük/küçük harf duyarsız)
    ori_ay, ori_gun, ori_belirsiz = _ay_gun_cikar(ori_norm)
    duz_ay, duz_gun, duz_belirsiz = _ay_gun_cikar(duz_norm)
    dusen_aylar = _sayac_farki(ori_ay, duz_ay, ori_belirsiz)
    eklenen_aylar = _sayac_farki(duz_ay, ori_ay, duz_belirsiz)
    dusen_gunler = _sayac_farki(ori_gun, duz_gun, ori_belirsiz)
    eklenen_gunler = _sayac_farki(duz_gun, ori_gun, duz_belirsiz)

    # 7. Özel adlar (cümle başına taşınan mevcut adları kayıp sayma)
    ori_ozel = _ozel_adlari_cikar(ori_norm)
    duz_ozel = _ozel_adlari_cikar(duz_norm)
    duz_kelime_kume = {tr_kucuk(w) for w in sozcukler(_ad_metni(duz_norm))}
    ori_kelime_kume = {tr_kucuk(w) for w in sozcukler(_ad_metni(ori_norm))}

    def _kok_var_mi(ad_anahtar: str, kelime_kume: set[str]) -> bool:
        if ad_anahtar in kelime_kume:
            return True
        for w in kelime_kume:
            taban = w.split("'", 1)[0].split("’", 1)[0]
            if taban == ad_anahtar:
                return True
        return False

    dusen_ozel_adlar = sorted(
        ori_ozel[k]
        for k in set(ori_ozel.keys()) - set(duz_ozel.keys())
        if not (isinstance(k, str) and _kok_var_mi(k, duz_kelime_kume))
    )
    eklenen_ozel_adlar = sorted(
        duz_ozel[k]
        for k in set(duz_ozel.keys()) - set(ori_ozel.keys())
        if not (isinstance(k, str) and _kok_var_mi(k, ori_kelime_kume))
    )

    # 8. Olumsuzluk (sayı + özne/fiil kökü takası + `-lI ↔ -sIz`, tablo/`>` dahil)
    ori_olumsuz, ori_bagli = _olumsuzluk_analizi(ori_norm, cozumleyici=aktif_cozumleyici)
    duz_olumsuz, duz_bagli = _olumsuzluk_analizi(duz_norm, cozumleyici=aktif_cozumleyici)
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

    # 9. İhtiyat / kiplik sayısı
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
        uyarilar.append(f"Orijinalde olmayan miktar/sayı eklendi: {', '.join(eklenen_sayilar)}")
    if dusen_sayilar:
        uyarilar.append(f"Orijinaldeki miktar/sayı kayboldu: {', '.join(dusen_sayilar)}")
    if sayi_eslesme_uyarisi:
        uyarilar.append(f"Sayıların bağlam eşleşmesi değişti: {'; '.join(sayi_takaslari)}")
    if kod_uyarisi:
        uyarilar.append("Kod bloğu veya satır içi kod değişti ya da silindi.")
    if dusen_urller:
        uyarilar.append(f"Orijinaldeki URL kayboldu: {', '.join(dusen_urller)}")
    if eklenen_urller:
        uyarilar.append(f"Orijinalde olmayan URL eklendi: {', '.join(eklenen_urller)}")
    if dusen_alintilar:
        uyarilar.append(f"{len(dusen_alintilar)} doğrudan alıntı değiştirildi veya silindi.")
    if eklenen_alintilar:
        uyarilar.append(
            f"Orijinalde olmayan doğrudan alıntı eklendi: {', '.join(a[:80] for a in eklenen_alintilar)}"
        )
    if dusen_aylar or eklenen_aylar:
        uyarilar.append(
            f"Ay adı değişti (kayıp: {', '.join(dusen_aylar) or '-'} / eklenen: {', '.join(eklenen_aylar) or '-'})."
        )
    if dusen_gunler or eklenen_gunler:
        uyarilar.append(
            f"Gün adı değişti (kayıp: {', '.join(dusen_gunler) or '-'} / eklenen: {', '.join(eklenen_gunler) or '-'})."
        )
    if dusen_ozel_adlar:
        uyarilar.append(f"Orijinaldeki özel ad kayboldu veya değişti: {', '.join(dusen_ozel_adlar)}")
    if eklenen_ozel_adlar:
        uyarilar.append(f"Orijinalde olmayan özel ad eklendi: {', '.join(eklenen_ozel_adlar)}")
    if ori_olumsuz != duz_olumsuz:
        uyarilar.append(
            f"Olumsuzluk (kutup) sayısı değişti ({ori_olumsuz} → {duz_olumsuz}); "
            "anlam tersine dönmüş olabilir."
        )
    if olumsuzluk_baglam_kaydi:
        uyarilar.append(f"Olumsuzluk bağlamı değişti: {'; '.join(olumsuzluk_baglam_kaydi)}")
    if li_siz_flips:
        uyarilar.append(f"Ek kutup değişimi tespit edildi: {'; '.join(li_siz_flips)}")
    if kiplik_uyarisi:
        uyarilar.append(
            f"İhtiyat/olasılık ifadesi sayısı azaldı ({ori_ihtiyat} → {duz_ihtiyat}); "
            "iddianın kesinlik derecesi güçlenmiş olabilir."
        )

    nli_sonucu: dict[str, Any] | None = None
    if nli or nli_skorlayici is not None:
        nli_sonucu = nli_korunum_dogrula(
            ori_norm,
            duz_norm,
            model_adi=nli_model,
            skorlayici=nli_skorlayici,
        )
        if nli_sonucu["celiskiler"]:
            uyarilar.append(
                f"NLI çelişki uyarısı ({len(nli_sonucu['celiskiler'])} cümle): "
                f"'{nli_sonucu['celiskiler'][0]['hipotez'][:80]}'"
            )
        if nli_sonucu["desteksizler"]:
            uyarilar.append(
                f"NLI desteksiz ekleme uyarısı ({len(nli_sonucu['desteksizler'])} cümle): "
                f"'{nli_sonucu['desteksizler'][0]['hipotez'][:80]}'"
            )

    durum = "INCELEME_GEREKIR" if uyarilar else "GECTI"
    cikti: dict[str, Any] = {
        "durum": durum,
        "orijinal_sozcuk": ori_sozcuk,
        "duzenlenmis_sozcuk": duz_sozcuk,
        "kelime_farki_yuzde": kelime_farki_yuzde,
        "dusen_sayilar": dusen_sayilar,
        "eklenen_sayilar": eklenen_sayilar,
        "sayi_eslesme_uyarisi": sayi_eslesme_uyarisi,
        "sayi_takaslari": sayi_takaslari,
        "kod_uyarisi": kod_uyarisi,
        "dusen_kodlar": dusen_kodlar,
        "eklenen_kodlar": eklenen_kodlar,
        "dusen_urller": dusen_urller,
        "eklenen_urller": eklenen_urller,
        "dusen_alintilar": dusen_alintilar,
        "eklenen_alintilar": eklenen_alintilar,
        "dusen_aylar": dusen_aylar,
        "eklenen_aylar": eklenen_aylar,
        "dusen_gunler": dusen_gunler,
        "eklenen_gunler": eklenen_gunler,
        "dusen_ozel_adlar": dusen_ozel_adlar,
        "eklenen_ozel_adlar": eklenen_ozel_adlar,
        "olumsuzluk_uyarisi": olumsuzluk_uyarisi,
        "olumsuzluk_baglam_kaydi": olumsuzluk_baglam_kaydi,
        "li_siz_flips": li_siz_flips,
        "kiplik_uyarisi": kiplik_uyarisi,
        "uyarilar": uyarilar,
    }
    if nli_sonucu is not None:
        cikti["nli"] = nli_sonucu
    return cikti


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
