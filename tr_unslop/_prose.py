"""Ortak düz yazı görünümü ve Türkçe metin yardımcı araçları.

Kod bloklarını, satır içi kodu, dengeli doğrudan alıntıları, URL'leri ve
yer tutucuları **karakter ofsetlerini ve satır sonlarını koruyarak** boşlukla
maskeler; böylece tüm tarayıcılar gerçek 1-tabanlı `(satir, sutun)` konum
bilgisi üretebilir.
"""

from __future__ import annotations

import bisect
import os
import re
import sys
import unicodedata
from dataclasses import dataclass
from functools import cached_property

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
    "vd", "hz",
)
KISALTMA_RE = re.compile(
    r"\b(?:" + "|".join(TR_KISALTMALAR) + r")\.",
    re.IGNORECASE,
)
ONDALIK_RE = re.compile(r"(\d)\.(\d)")

# Sıra sayısı noktası cümle bitirmez: "19. yüzyılda", "II. Abdülhamid", "3. ve 4. maddeler".
# Rakamdan sonra büyük harf gelirse ("Yıl 2024. Sonra ...") yalnızca bilinen adlar birleşir.
_SIRA_ADLARI = (
    r"(?:[Yy]üzyıl|[Aa]sır|[Yy]y\b|[Dd]ünya\s+[Ss]avaş|[Hh]ukuk\s+[Dd]airesi|[Cc]eza\s+[Dd]airesi"
    r"|[Cc]umhurbaşkanı|[Uu]luslararası|[Uu]lusal|[Gg]eleneksel|[Oo]lağan)"
)
_SIRA_SAYISI_RE = re.compile(
    rf"(?<![\w.,%])(\d{{1,4}})\.(?=\s+(?:[{TR_KUCUK_HARF}]|\d{{1,4}}\.\s+[{TR_KUCUK_HARF}]|{_SIRA_ADLARI}))"
)
_ROMEN_RE = re.compile(rf"\b([IVX]+)\.(?=\s+[{TR_HARF}])")
_ADIN_ILK_HARFI_RE = re.compile(rf"(?<![\w.'’])([{TR_BUYUK_HARF}])\.(?=\s+[{TR_BUYUK_HARF}][{TR_KUCUK_HARF}])")
_CAG_KISALTMA_RE = re.compile(r"\b([Mİ])\.\s?([ÖS])\.")

# Satır başı madde imi; "19. yüzyılda ..." diye başlayan paragraf liste maddesi değildir
MADDE_IMI_DESENI = (
    r"(?:[-•*▪▸►→]"
    rf"|\d+\.(?!\s+(?:{_SIRA_ADLARI}|(?:madde|bölüm|sınıf|dönem|hafta|gün|yıl|kat|sıra|kez)[{TR_KUCUK_HARF}]*\b)))"
)
_MADDE_SATIRI_RE = re.compile(rf"^{MADDE_IMI_DESENI}\s+")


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

    @cached_property
    def _satir_baslari(self) -> list[int]:
        return [0, *(m.end() for m in re.finditer("\n", self.ham))]

    @cached_property
    def _ham_indeksleri(self) -> list[int] | None:
        """`norm` indeksinden `ham` indeksine eşlem; metinler aynıysa None."""
        return None if self.ham == self.norm else _nfkc_eslemi(self.ham, self.norm)

    def konum(self, indeks: int) -> dict[str, int]:
        """`norm` katmanındaki indeksi ham metnin 1-tabanlı {'satir', 'sutun'} konumuna çevirir."""
        eslem = self._ham_indeksleri
        ham_indeks = indeks if eslem is None else eslem[indeks]
        satir = bisect.bisect_right(self._satir_baslari, ham_indeks)
        return {"satir": satir, "sutun": ham_indeks - self._satir_baslari[satir - 1] + 1}


def _nfkc_eslemi(ham: str, norm: str) -> list[int] | None:
    """NFKC'nin genişlettiği (`…` → `...`) veya birleştirdiği (a + ◌̂ → â) karakterleri izler."""
    eslem: list[int] = []
    parcalar: list[str] = []
    i, n = 0, len(ham)
    while i < n:
        j = i + 1
        while j < n and ham[j] > "\u02ff" and _onceki_ile_birlesir(ham[j]):
            j += 1
        parca = ham[i:j]
        if j > i + 1 or parca > "\x7f":
            parca = unicodedata.normalize("NFKC", parca)
        eslem.extend([i] * len(parca))
        parcalar.append(parca)
        i = j
    eslem.append(n)
    # Beklenmeyen bir birleşme olursa yanlış eşlem yerine `norm` konumuna dönülür
    return eslem if "".join(parcalar) == norm else None


def _onceki_ile_birlesir(karakter: str) -> bool:
    acik = unicodedata.normalize("NFKD", karakter)
    return unicodedata.combining(acik[0]) != 0 or "\u1160" <= acik[0] <= "\u11ff"


def utf8_konsol_ayarla() -> None:
    """cp1252 gibi UTF-8 olmayan konsollarda UnicodeEncodeError çökmesini önler."""
    for akis in (sys.stdout, sys.stderr):
        yeniden_ayarla = getattr(akis, "reconfigure", None)
        if callable(yeniden_ayarla):
            try:
                yeniden_ayarla(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def dosya_oku(yol: str) -> str:
    """CLI için UTF-8 dosya okur; okunamazsa kısa bir hata yazıp çıkış kodu 2 ile sonlanır."""
    try:
        with open(yol, encoding="utf-8-sig") as fh:
            return fh.read()
    except FileNotFoundError:
        neden = "dosya bulunamadı"
    except IsADirectoryError:
        neden = "bu bir klasör, dosya yolu verin"
    except UnicodeDecodeError:
        neden = "dosya UTF-8 değil, UTF-8 olarak kaydedip yeniden deneyin"
    except PermissionError:
        # Windows klasör açmayı da izin hatası olarak bildirir
        neden = "bu bir klasör, dosya yolu verin" if os.path.isdir(yol) else "okuma izni yok"
    except OSError as exc:
        neden = exc.strerror or "dosya okunamadı"
    print(f"Hata: {yol}: {neden}.", file=sys.stderr)
    raise SystemExit(2)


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
            if _MADDE_SATIRI_RE.match(temiz) and not (
                # Elle kaydırılmış satır: "Osmanlı\\n19. yüzyılda"
                akis and re.match(rf"\d+\.\s+[{TR_KUCUK_HARF}]", temiz) and akis[-1][-1].isalpha()
            ):
                if akis:
                    sonuc.extend(_bloktan_cumleler(" ".join(akis)))
                    akis = []
                continue
            akis.append(temiz)
        if akis:
            sonuc.extend(_bloktan_cumleler(" ".join(akis)))
    return sonuc


def cumle_parcalari(metin: str) -> list[str]:
    """Kısaltma, ondalık ve sıra sayısı noktalarını atlayarak tek bloğu cümlelere böler."""
    korunmus = _CAG_KISALTMA_RE.sub(r"\1<NKT>\2<NKT>", metin)
    korunmus = KISALTMA_RE.sub(lambda m: m.group(0).replace(".", "<NKT>"), korunmus)
    korunmus = ONDALIK_RE.sub(r"\1<NKT>\2", korunmus)
    for desen in (_SIRA_SAYISI_RE, _ROMEN_RE, _ADIN_ILK_HARFI_RE):
        korunmus = desen.sub(r"\1<NKT>", korunmus)
    parcalar = (p.replace("<NKT>", ".").strip() for p in re.split(r"(?<=[.!?])\s+", korunmus))
    return [p for p in parcalar if p]


def _bloktan_cumleler(metin: str) -> list[str]:
    return [p for p in cumle_parcalari(metin) if len(sozcukler(p)) >= 2]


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
