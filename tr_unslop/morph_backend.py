#!/usr/bin/env python3
"""Türkçe biçimbilim çözümleyici arayüzü (`tr_unslop.morph_backend`).

Çekirdek paket sıfır bağımlılıklıdır ve varsayılan olarak
`KuralTabanliCozumleyici` kullanır. İsteğe bağlı olarak
`pip install "tr-unslop[morph]"` ile `zeyrek` kurulduğunda
`ZeyrekCozumleyici` kullanılabilir.

Amaç: Yüzey biçimi aynı olan Türkçe olumsuz emir `-mA` ("Parolayı değiştirme.")
ile ad-fiil `-mA` ("değiştirme işlemi") ayrımını yapmak ve sola-dallanma /
fiilimsi yoğunluğunu tahmin etmek.
"""

from __future__ import annotations

import re
from typing import Protocol

if __package__:
    from ._prose import TR_HARF, TR_KUCUK_HARF, sozcukler, tr_kucuk
else:
    from _prose import TR_HARF, TR_KUCUK_HARF, sozcukler, tr_kucuk

# Türkçede sıklıkla ad-fiil (isim) olarak kullanılan -ma/-me sözcükleri
AD_FIIL_ISTISNALARI: frozenset[str] = frozenset(
    {
        "araştırma",
        "uygulama",
        "açıklama",
        "çalışma",
        "planlama",
        "doğrulama",
        "düzenleme",
        "geliştirme",
        "yapılandırma",
        "tanımlama",
        "hesaplama",
        "karşılaştırma",
        "sınıflandırma",
        "sıralama",
        "yönetme",
        "değerlendirme",
        "iyileştirme",
        "güncelleme",
        "indirme",
        "yükleme",
        "yedekleme",
        "kurtarma",
        "eşleştirme",
        "inceleme",
        "izleme",
        "denetleme",
        "destekleme",
        "ölçme",
        "seçme",
        "bölme",
        "çekme",
        "yazma",
        "okuma",
        "arama",
        "oturma",
        "konuşma",
        "yazışma",
        "görüşme",
        "tartışma",
        "sözleşme",
        "anlaşma",
        "uzlaşma",
        "yaklaşma",
        "tarama",
        "kodlama",
        "şifreleme",
        "imzalama",
        "onaylama",
        "yönlendirme",
        "bildirme",
        "oturum",
        "durma",
        "çalıştırma",
        "dönüştürme",
        "birleştirme",
        "ayrıştırma",
    }
)

# Olumsuz emir ile tamlama kurabilen tipik ad-fiil başları
AD_FIIL_TAMAMLAYAN_ADLAR: frozenset[str] = frozenset(
    {
        "işlemi", "işlem", "işlemler", "işlemleri",
        "butonu", "buton", "düğmesi", "tuşu",
        "kılavuzu", "talimatı", "adımı", "adımları",
        "yöntemi", "tekniği", "aracı", "modülü", "özelliği",
        "kuralı", "kuralları", "süreci", "süreçleri", "politikası",
        "izni", "yetkisi", "hakkı", "talebi", "isteği",
        "motoru", "sayfası", "ekranı", "penceresi", "menüsü",
        "alanı", "kutusu", "formu", "dosyası", "klavyesi",
        "tarihi", "zamanı", "süresi", "hızı", "oranı", "kapasitesi",
        "sonucu", "raporu", "kaydı", "listesi", "tablosu",
        "hatası", "uyarısı", "mesajı", "logları", "seçeneği",
        "komutu", "betiği", "fonksiyonu", "parametresi",
        "amacı", "görevi", "riski", "maliyeti", "faydası",
    }
)

# Sık görülen 2. tekil olumsuz emir kök/yüzeyleri (ad-fiil bağlamında değilse)
YAYGIN_OLUMSUZ_EMIRLER: frozenset[str] = frozenset(
    {
        "değiştirme", "silme", "paylaşma", "kapatma", "ekleme",
        "gönderme", "unutma", "atlama", "kullanma", "basma",
        "yazma", "dokunma", "açma", "kaldırma", "durdurma",
        "bozma", "kaçırma", "bırakma", "bekleme", "verme",
        "alma", "yapma", "etme", "gitme", "gelme", "kalma",
        "bakma", "geçme", "kesme", "kırma", "saklama",
        "çalıştırma", "yükleme", "indirme", "kurma", "yollama",
        "tutma", "atama", "taşıma", "uygulama", "girme",
        "çıkma", "dönme", "sorma", "söyleme", "konuşma",
        "karıştırma", "geciktirme", "erteleme", "ihmal",
        "zorlama", "acele", "gösterme", "iletme",
    }
)

# Ad-fiil tamlamasını dışlayan, yalnızca bağlam açıkça ad-fiil olduğunda kullanılan adlar
_GENEL_ISIM_SONRASI_FIIL_OLABILIR = frozenset({"ve", "veya", "ya", "da", "de", "ama", "fakat", "ancak", "çünkü", "sonra", "önce", "hemen", "asla", "sakın"})

_MA_EMIR_RE = re.compile(rf"^[{TR_KUCUK_HARF}]{{2,}}m[ae]$")
_FIILIMSI_RE = re.compile(
    rf"\b[{TR_HARF}]{{2,}}(?:"
    r"arak|erek|"
    r"dıkça|dikçe|dukça|dükçe|tıkça|tikçe|tukça|tükçe|"
    r"ınca|ince|unca|ünce|"
    r"madan|meden|"
    r"ıp|ip|up|üp|"
    r"dığı|diği|duğu|düğü|tığı|tiği|tuğu|tüğü|"
    r"dığın|diğin|duğun|düğün|tığın|tiğin|tuğun|tüğün|"
    r"dığımız|diğimiz|duğumuz|düğümüz"
    r")\b",
    re.IGNORECASE,
)


class BicimbilimCozumleyici(Protocol):
    """Türkçe biçimbilim çözümleyici protokolü."""

    def olumsuz_emir_mi(
        self,
        sozcuk: str,
        sonraki_sozcuk: str | None = None,
        cumle_sonu_mu: bool = False,
    ) -> bool: ...

    def ad_fiil_mi(
        self,
        sozcuk: str,
        sonraki_sozcuk: str | None = None,
        cumle_sonu_mu: bool = False,
    ) -> bool: ...

    def fiilimsi_orani(self, metin: str) -> float: ...


class KuralTabanliCozumleyici:
    """Sıfır bağımlılıklı, bağlam duyarlı Türkçe -mA ayrıştırıcısı ve fiilimsi ölçer."""

    def ad_fiil_mi(
        self,
        sozcuk: str,
        sonraki_sozcuk: str | None = None,
        cumle_sonu_mu: bool = False,
    ) -> bool:
        k = tr_kucuk(sozcuk).strip(".,!?;:()[]\"'’“”")
        sonraki = tr_kucuk(sonraki_sozcuk).strip(".,!?;:()[]\"'’“”") if sonraki_sozcuk else ""

        if not _MA_EMIR_RE.fullmatch(k):
            return False

        # "değiştirme işlemi", "silme butonu", "kullanma kılavuzu" -> kesin ad-fiil
        if sonraki and sonraki in AD_FIIL_TAMAMLAYAN_ADLAR:
            return True

        # Bilinen ad-fiil sözcükleri (örn. "araştırma", "uygulama") cümle sonunda
        # açıkça emir bağlamında değilse ad-fiil kabul edilir.
        if k in AD_FIIL_ISTISNALARI and not (cumle_sonu_mu and k in {"yazma", "çalıştırma", "yükleme", "indirme"}):
            return True

        return False

    def olumsuz_emir_mi(
        self,
        sozcuk: str,
        sonraki_sozcuk: str | None = None,
        cumle_sonu_mu: bool = False,
    ) -> bool:
        k = tr_kucuk(sozcuk).strip(".,!?;:()[]\"'’“”")
        sonraki = tr_kucuk(sonraki_sozcuk).strip(".,!?;:()[]\"'’“”") if sonraki_sozcuk else ""

        if not _MA_EMIR_RE.fullmatch(k):
            return False

        if self.ad_fiil_mi(k, sonraki_sozcuk=sonraki or None, cumle_sonu_mu=cumle_sonu_mu):
            return False

        if k in YAYGIN_OLUMSUZ_EMIRLER:
            if cumle_sonu_mu or not sonraki or sonraki in _GENEL_ISIM_SONRASI_FIIL_OLABILIR:
                return True
            # Bilinen bir tamlama değilse (örn. "silme yoksa") yine emir sayma riski düşüktür
            if sonraki in {"et", "ol", "kal"}:
                return False
            return False

        return False

    def fiilimsi_orani(self, metin: str) -> float:
        """Metindeki yaklaşık fiilimsi / sola-dallanma belirteci oranını döndürür."""
        soz_list = sozcukler(metin)
        if not soz_list:
            return 0.0
        eslesmeler = _FIILIMSI_RE.findall(metin)
        return round(len(eslesmeler) / len(soz_list), 4)


class ZeyrekCozumleyici:
    """İsteğe bağlı `zeyrek` tabanlı Türkçe biçimbilim çözümleyicisi.

    Kurulum: `pip install "tr-unslop[morph]"`
    """

    def __init__(self) -> None:
        try:
            import zeyrek  # type: ignore[import-not-found]
        except ImportError as exc:
            raise ImportError(
                "ZeyrekCozumleyici için opsiyonel 'zeyrek' paketi gerekli. "
                'Kurulum: pip install "tr-unslop[morph]"'
            ) from exc
        self._analyzer = zeyrek.MorphAnalyzer()
        self._yedek = KuralTabanliCozumleyici()

    def _analiz_et(self, sozcuk: str) -> list[str]:
        temiz = sozcuk.strip(".,!?;:()[]\"'’“”")
        sonuc = self._analyzer.analyze(temiz)
        if not sonuc:
            return []
        return [str(p) for p in sonuc[0]]

    def ad_fiil_mi(
        self,
        sozcuk: str,
        sonraki_sozcuk: str | None = None,
        cumle_sonu_mu: bool = False,
    ) -> bool:
        if self._yedek.ad_fiil_mi(sozcuk, sonraki_sozcuk=sonraki_sozcuk, cumle_sonu_mu=cumle_sonu_mu):
            return True
        analizler = self._analiz_et(sozcuk)
        if not analizler:
            return False
        inf2_var = any("Inf2" in a or ("Noun" in a and "Verb" not in a) for a in analizler)
        neg_imp_var = any("Neg" in a and "Imp" in a for a in analizler)
        return inf2_var and not neg_imp_var

    def olumsuz_emir_mi(
        self,
        sozcuk: str,
        sonraki_sozcuk: str | None = None,
        cumle_sonu_mu: bool = False,
    ) -> bool:
        if self._yedek.ad_fiil_mi(sozcuk, sonraki_sozcuk=sonraki_sozcuk, cumle_sonu_mu=cumle_sonu_mu):
            return False
        analizler = self._analiz_et(sozcuk)
        neg_imp_var = any("Neg" in a and "Imp" in a for a in analizler)
        # "Silme zor bir iştir": ardından içerik sözcüğü geliyorsa ad-fiildir
        if neg_imp_var and (
            cumle_sonu_mu
            or not sonraki_sozcuk
            or tr_kucuk(sonraki_sozcuk) in _GENEL_ISIM_SONRASI_FIIL_OLABILIR
        ):
            return True
        return self._yedek.olumsuz_emir_mi(
            sozcuk, sonraki_sozcuk=sonraki_sozcuk, cumle_sonu_mu=cumle_sonu_mu
        )

    def fiilimsi_orani(self, metin: str) -> float:
        return self._yedek.fiilimsi_orani(metin)


def varsayilan_cozumleyici(tercih_zeyrek: bool = False) -> BicimbilimCozumleyici:
    """Biçimbilim çözümleyici döndürür.

    `tercih_zeyrek=True` ise `zeyrek` kurulu olduğunda `ZeyrekCozumleyici`,
    değilse açık bir `ImportError` yerine yalnızca doğrudan çağrıldığında
    `ZeyrekCozumleyici()` hata verir.
    """
    if tercih_zeyrek:
        return ZeyrekCozumleyici()
    return KuralTabanliCozumleyici()
