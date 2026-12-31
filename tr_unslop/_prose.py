"""Ortak düz yazı görünümü ve Türkçe metin yardımcı araçları.

Kod bloklarını, satır içi kodu, dengeli doğrudan alıntıları, URL'leri ve
yer tutucuları **karakter ofsetlerini ve satır sonlarını koruyarak** boşlukla
maskeler; böylece tüm tarayıcılar gerçek 1-tabanlı `(satir, sutun)` konum
bilgisi üretebilir.
"""

from __future__ import annotations

import re
import sys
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

# Türkçe alfabe (şapkalı â, î, û dahil)
TR_KUCUK_HARF = "a-zçğıöşüâîû"
TR_BUYUK_HARF = "A-ZÇĞİÖŞÜÂÎÛ"
TR_HARF = f"{TR_KUCUK_HARF}{TR_BUYUK_HARF}"

KOD_BLOGU_RE = re.compile(r"```.*?```|~~~.*?~~~", re.DOTALL)
SATIR_ICI_KOD_RE = re.compile(r"`[^`\n]+`")
URL_RE = re.compile(r"https?://\S+")
ETIKET_RE = re.compile(r"#[^\s#.,!?;:()\[\]{}\"'’“”]+")
YER_TUTUCU_RE = re.compile(
    r"\[(?:SOMUT\s+VERİ|PLACEHOLDER|EKSİK|EKSIK|VERİ|KAYNAK)[^\]]*\]",
    re.IGNORECASE,
)
SOZCUK_RE = re.compile(rf"[{TR_HARF}0-9'-]+")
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
    """Tarayıcıların paylaştığı ofset-korumalı metin katmanları."""

    ham: str
    norm: str
    kodsuz: str
    alintisiz: str
    duz_yazi: str
    yer_tutucular: list[str]
    urller: list[str]
    etiketler: list[str]


def utf8_konsol_ayarla() -> None:
    """cp1252 gibi UTF-8 olmayan konsollarda UnicodeEncodeError çökmesini önler."""
    for akis in (sys.stdout, sys.stderr):
        yeniden_ayarla = getattr(akis, "reconfigure", None)
        if callable(yeniden_ayarla):
            try:
                yeniden_ayarla(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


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
    """Türkçe karakter duyarlı (â, î, û dahil) sözcük listesi döndürür."""
    return SOZCUK_RE.findall(metin)


def _boslukla_maskele(metin: str) -> str:
    """Satır sonlarını koruyarak diğer tüm karakterleri boşlukla değiştirir."""
    return re.sub(r"[^\n]", " ", metin)


def konum_bul(metin: str, indeks: int) -> dict[str, int]:
    """0-tabanlı karakter indeksini 1-tabanlı {'satir', 'sutun'} konumuna çevirir."""
    satir = metin.count("\n", 0, indeks) + 1
    son_yeni_satir = metin.rfind("\n", 0, indeks)
    sutun = indeks - son_yeni_satir
    return {"satir": satir, "sutun": sutun}


def alintilari_maskele(metin: str) -> str:
    """Dengeli tırnak çiftlerini tarar; yalnızca >= 4 sözcüklü alıntıları ofset-korumalı maskeler.

    `"AI"` veya `"YZ"` gibi kısa terim tırnakları olduğu gibi bırakılır ve
    kapanış tırnakları tüketildiğinden aradaki düz yazı asla yutulmaz.
    """
    sonuc = metin
    for desen in _TIRNAK_DESENLERI:
        def _degistir(m: re.Match[str]) -> str:
            if len(sozcukler(m.group(1))) >= 4:
                return _boslukla_maskele(m.group(0))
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
    """Kod bloklarını ve satır içi kodu ofsetleri koruyarak boşlukla değiştirir."""
    temiz = KOD_BLOGU_RE.sub(lambda m: _boslukla_maskele(m.group(0)), metin)
    temiz = SATIR_ICI_KOD_RE.sub(lambda m: _boslukla_maskele(m.group(0)), temiz)
    return temiz


def _duz_yazi_cikar(kodsuz: str) -> str:
    """Başlık, tablo, alıntı bloğu, URL, hashtag ve yer tutucuları ofsetleri koruyarak maskeler."""
    satirlar: list[str] = []
    for satir in kodsuz.splitlines(keepends=True):
        govde = satir.rstrip("\r\n")
        son = satir[len(govde):]
        s = govde.strip()
        if not s:
            satirlar.append(satir)
            continue
        if (
            (s.startswith("#") and re.match(r"^#{1,6}\s+", s))
            or (s.startswith("|") and s.endswith("|"))
            or re.fullmatch(r"[\s*\-_=~•|>]+", s)
            or s.startswith(">")
        ):
            satirlar.append(_boslukla_maskele(govde) + son)
            continue
        satirlar.append(satir)

    birlesik = "".join(satirlar)
    birlesik = YER_TUTUCU_RE.sub(lambda m: _boslukla_maskele(m.group(0)), birlesik)
    birlesik = URL_RE.sub(lambda m: _boslukla_maskele(m.group(0)), birlesik)
    birlesik = ETIKET_RE.sub(lambda m: _boslukla_maskele(m.group(0)), birlesik)
    return birlesik


def url_temizle(url: str) -> str:
    """URL sonundaki cümle noktalama işaretlerini (.,;:!?) temizler."""
    return url.rstrip(".,;:!?)]\"'”»")


def duz_yazi_gorunumu(metin: str) -> MetinGorunumu:
    """Bir metinden tüm tarayıcıların kullanacağı ortak ofset-korumalı görünümü üretir."""
    ham = metin or ""
    norm = nfkc(ham)
    kodsuz = _kodlari_maskele(norm)
    yer_tutucular = YER_TUTUCU_RE.findall(norm)
    urller = [url_temizle(u) for u in URL_RE.findall(norm)]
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
    """Türkçe kısaltma, ondalık sayı ve elle satır kaydırmaya duyarlı cümle bölücü.

    Aynı paragraf içinde tek satır sonuyla elle kaydırılmış satırları boşlukla
    birleştirir; yalnızca boş satırlar (`\\n\\n`) ve liste satırları ayırıcıdır.
    """
    sonuc: list[str] = []
    for blok in re.split(r"\n\s*\n", duz_yazi):
        akis: list[str] = []
        for satir in blok.splitlines():
            temiz = satir.strip()
            if not temiz:
                continue
            if re.match(r"^(?:[-•*▪▸►→]|\d+\.)\s+", temiz):
                if akis:
                    sonuc.extend(_bloktan_cumleler(" ".join(akis)))
                    akis = []
                continue
            akis.append(temiz)
        if akis:
            sonuc.extend(_bloktan_cumleler(" ".join(akis)))
    return sonuc


def _bloktan_cumleler(metin: str) -> list[str]:
    korunmus = KISALTMA_RE.sub(lambda m: m.group(0).replace(".", "<NKT>"), metin)
    korunmus = ONDALIK_RE.sub(r"\1<NKT>\2", korunmus)
    parcalar: list[str] = []
    for parca in re.split(r"(?<=[.!?])\s+", korunmus):
        geri = parca.replace("<NKT>", ".").strip()
        if len(sozcukler(geri)) >= 2:
            parcalar.append(geri)
    return parcalar


def tr_kucuk(metin: str) -> str:
    """Türkçe İ/I/Â/Î/Û uyumlu küçük harf dönüşümü."""
    return (
        metin.replace("İ", "i")
        .replace("I", "ı")
        .replace("Â", "â")
        .replace("Î", "î")
        .replace("Û", "û")
        .lower()
    )


def bulgu(
    ciddiyet: str,
    kategori: str,
    kural_kimligi: str,
    eslesme: str,
    aciklama: str,
    oneri: str,
    tekrar: int = 1,
    konumlar: list[dict[str, object]] | None = None,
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
        "konumlar": konumlar or [],
    }
