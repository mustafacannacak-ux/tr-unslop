"""Ortak düz yazı görünümü ve Türkçe metin yardımcı araçları.

Kod bloklarını, satır içi kodu, dengeli doğrudan alıntıları, URL'leri ve
yer tutucuları tek bir merkezden maskeleyerek tüm tarayıcıların tutarlı
çalışmasını sağlar.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

BAGLAMLAR: tuple[str, ...] = (
    "genel",
    "blog",
    "sosyal-medya",
    "teknik",
    "kurumsal",
    "akademik",
    "edebi",
)

CIDDIYET_AGIRLIKLARI: dict[str, int] = {
    "P0": 14,     # Yüksek güvenilirlikli AI-slop / retorik kalıp
    "P1": 8,      # Yapısal çeviri kokusu / erişilebilirlik / stil hatası
    "P2": 4,      # Ritim, TDK yazım-noktalama veya bağlam dışı bağlaç
    "BILGI": 0,   # Bağlamda doğal kabul edilen gözlem (0 ceza)
}

KOD_BLOGU_RE = re.compile(r"```.*?```", re.DOTALL)
SATIR_ICI_KOD_RE = re.compile(r"`[^`\n]+`")
URL_RE = re.compile(r"https?://\S+")
ETIKET_RE = re.compile(r"#[^\s#.,!?;:()\[\]{}\"'’“”]+")
YER_TUTUCU_RE = re.compile(
    r"\[(?:SOMUT\s+VERİ|PLACEHOLDER|EKSİK|EKSIK|VERİ|KAYNAK)[^\]]*\]",
    re.IGNORECASE,
)
SOZCUK_RE = re.compile(r"[a-zA-ZçğıöşüÇĞİÖŞÜ0-9'-]+")
SAYI_RE = re.compile(r"(?<!#)%\d+(?:[.,]\d+)*|(?<!#)\b\d+(?:[.,]\d+)*%?")

# Dengeli tırnak çiftleri (iki kısa terim tırnağının arasındaki metni yutmaz)
_TIRNAK_DESENLERI: tuple[re.Pattern[str], ...] = (
    re.compile(r'"([^"\n]*)"'),
    re.compile(r"“([^”\n]*)”"),
    re.compile(r"«([^»\n]*)»"),
)

# Yaygın Türkçe kısaltmalar (cümle bölme sırasında yanlış kesmeyi önler)
TR_KISALTMALAR = (
    "vb", "vs", "örn", "bkz", "dr", "prof", "doç", "yrd", "av",
    "yy", "md", "mad", "sf", "sy", "sh", "krş", "st", "dk", "sn",
    "no", "tel", "m", "cm", "mm", "km", "kg", "gr", "tl", "usd",
)
KISALTMA_RE = re.compile(
    r"\b(?:" + "|".join(TR_KISALTMALAR) + r")\.",
    re.IGNORECASE,
)
ONDALIK_RE = re.compile(r"(\d)\.(\d)")


@dataclass(frozen=True)
class MetinGorunumu:
    """Tarayıcıların paylaştığı temizlenmiş metin katmanları."""

    ham: str
    norm: str
    kodsuz: str
    alintisiz: str
    duz_yazi: str
    yer_tutucular: list[str]
    urller: list[str]
    etiketler: list[str]


def nfkc(metin: str) -> str:
    """Unicode NFKC normalizasyonu uygular (stilize matematiksel fontları açar)."""
    return unicodedata.normalize("NFKC", metin or "")


def baglam_dogrula(baglam: str) -> str:
    """Verilen bağlam (register) adını doğrular."""
    deger = (baglam or "genel").strip().lower()
    if deger not in BAGLAMLAR:
        raise ValueError(
            f"Geçersiz bağlam: '{baglam}'. Geçerli değerler: {', '.join(BAGLAMLAR)}"
        )
    return deger


def sozcukler(metin: str) -> list[str]:
    """Türkçe karakter duyarlı sözcük listesi döndürür."""
    return SOZCUK_RE.findall(metin)


def alintilari_maskele(metin: str) -> str:
    """Dengeli tırnak çiftlerini tarar; yalnızca >= 4 sözcüklü alıntıları maskeler.

    `"AI"` veya `"YZ"` gibi kısa terim tırnakları olduğu gibi bırakılır ve
    kapanış tırnakları tüketildiğinden aradaki düz yazı asla yutulmaz.
    """
    sonuc = metin
    for desen in _TIRNAK_DESENLERI:
        def _degistir(m: re.Match[str]) -> str:
            if len(sozcukler(m.group(1))) >= 4:
                return " "
            return m.group(0)

        sonuc = desen.sub(_degistir, sonuc)
    return sonuc


def dogrudan_alintilari_cikar(metin: str) -> list[str]:
    """Dengeli tırnak çiftleri içindeki doğrudan alıntıları (>= 2 sözcük veya >= 10 karakter) döndürür."""
    alintilar: list[str] = []
    for desen in _TIRNAK_DESENLERI:
        for m in desen.finditer(metin):
            icerik = m.group(1).strip()
            if len(sozcukler(icerik)) >= 2 or len(icerik) >= 10:
                alintilar.append(m.group(0).strip())
    return alintilar


def _kodlari_maskele(metin: str) -> str:
    """Kod bloklarını ve satır içi kodu boşlukla değiştirir."""
    temiz = KOD_BLOGU_RE.sub("\n", metin)
    temiz = SATIR_ICI_KOD_RE.sub(" ", temiz)
    return temiz


def _duz_yazi_cikar(kodsuz: str) -> str:
    """Başlık, tablo satırı, alıntı bloğu, URL, hashtag ve yer tutucuları çıkarır."""
    satirlar: list[str] = []
    for satir in kodsuz.splitlines():
        s = satir.strip()
        if not s:
            satirlar.append("")
            continue
        if s.startswith("#") and re.match(r"^#{1,6}\s+", s):
            continue
        if s.startswith("|") and s.endswith("|"):
            continue
        if re.fullmatch(r"[\s*\-_=~•|>]+", s):
            continue
        if s.startswith(">"):
            continue
        satirlar.append(s)

    birlesik = "\n".join(satirlar)
    birlesik = YER_TUTUCU_RE.sub(" ", birlesik)
    birlesik = URL_RE.sub(" ", birlesik)
    birlesik = ETIKET_RE.sub(" ", birlesik)
    return birlesik


def duz_yazi_gorunumu(metin: str) -> MetinGorunumu:
    """Bir metinden tüm tarayıcıların kullanacağı ortak görünümü üretir."""
    ham = metin or ""
    norm = nfkc(ham)
    kodsuz = _kodlari_maskele(norm)
    yer_tutucular = YER_TUTUCU_RE.findall(norm)
    urller = URL_RE.findall(norm)
    etiketler = [
        e.strip(".,!?;:()[]")
        for e in ETIKET_RE.findall(kodsuz)
        if not re.match(r"^#{1,6}$", e)
    ]
    duz_yazi = _duz_yazi_cikar(kodsuz)
    alintisiz = alintilari_maskele(duz_yazi)

    return MetinGorunumu(
        ham=ham,
        norm=norm,
        kodsuz=kodsuz,
        alintisiz=alintisiz,
        duz_yazi=duz_yazi,
        yer_tutucular=yer_tutucular,
        urller=urller,
        etiketler=etiketler,
    )


def paragraflar(duz_yazi: str) -> list[str]:
    """Boş olmayan ve yalnızca ayırıcı olmayan paragrafları döndürür."""
    sonuc: list[str] = []
    for parca in re.split(r"\n\s*\n", duz_yazi):
        temiz = parca.strip()
        if not temiz or re.fullmatch(r"[\s*\-_=~•]+", temiz):
            continue
        sonuc.append(temiz)
    return sonuc


def satir_paragraflari(duz_yazi: str) -> list[str]:
    """Satır bazlı kısa paragraf/blok listesi döndürür (mikro-paragraf analizi için)."""
    sonuc: list[str] = []
    for satir in duz_yazi.splitlines():
        temiz = satir.strip()
        if not temiz or re.fullmatch(r"[\s*\-_=~•]+", temiz):
            continue
        sonuc.append(temiz)
    return sonuc


def cumleler(duz_yazi: str) -> list[str]:
    """Türkçe kısaltma ve ondalık sayılara duyarlı cümle bölücü."""
    sonuc: list[str] = []
    for satir in duz_yazi.splitlines():
        temiz = satir.strip()
        if not temiz:
            continue
        if re.match(r"^(?:[-•*▪▸►→]|\d+\.)\s+", temiz):
            continue
        korunmus = KISALTMA_RE.sub(lambda m: m.group(0).replace(".", "<NKT>"), temiz)
        korunmus = ONDALIK_RE.sub(r"\1<NKT>\2", korunmus)
        for parca in re.split(r"(?<=[.!?])\s+", korunmus):
            geri = parca.replace("<NKT>", ".").strip()
            if len(sozcukler(geri)) >= 2:
                sonuc.append(geri)
    return sonuc


def tr_kucuk(metin: str) -> str:
    """Türkçe İ/I uyumlu küçük harf dönüşümü."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def bulgu(
    ciddiyet: str,
    kategori: str,
    kural_kimligi: str,
    eslesme: str,
    aciklama: str,
    oneri: str,
    tekrar: int = 1,
) -> dict[str, object]:
    """Standart Türkçe bulgu sözlüğü üretir."""
    return {
        "ciddiyet": ciddiyet,
        "kategori": kategori,
        "kural_kimligi": kural_kimligi,
        "eslesme": (eslesme or "").strip()[:100],
        "aciklama": aciklama,
        "oneri": oneri,
        "tekrar": max(1, int(tekrar)),
    }
