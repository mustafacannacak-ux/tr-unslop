"""Bağımsız denetimde bulunup kapatılan açıkların kalıcı regresyon testleri."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from tr_unslop import analiz_et, korunum_dogrula, nli_korunum_dogrula  # noqa: E402

# Anlam değişiyor: INCELEME_GEREKIR beklenir
KACIRMALAR = [
    ("olumsuz_ad_fiil", "Parolanın paylaşılmaması gerekir.", "Parolanın paylaşılması gerekir."),
    ("olumsuz_mastar", "Veriyi silmemek önemli.", "Veriyi silmek önemli."),
    ("cumle_basi_olumsuz_fiil", "Artmadı. Rapor bunu gösteriyor.", "Arttı. Rapor bunu gösteriyor."),
    ("genis_zaman_1_tekil", "Bunu yapmam.", "Bunu yaparım."),
    ("genis_zaman_1_cogul", "Verileri paylaşmayız.", "Verileri paylaşırız."),
    ("olumsuz_yeterlik", "Sistem açılmayabilir.", "Sistem açılabilir."),
    ("degilse", "Hazır değilse başlat.", "Hazırsa başlat."),
    ("doymuyor", "Pazar doymuyor.", "Pazar doyuyor."),
    ("ay_adi_ekli", "Proje ocakta başladı ve bitti.", "Proje martta başladı ve bitti."),
    ("gun_adi_ekli", "Toplantı pazartesiye kaldı artık.", "Toplantı cumaya kaldı artık."),
    ("eksi_isareti", "Sıcaklık -5 derece.", "Sıcaklık 5 derece."),
    ("ust_simge", "Yük 10² birim.", "Yük 102 birim."),
    ("kod_nfkc", "`x²` yaz.", "`x2` yaz."),
    ("eklenen_alinti", "Müdür memnun.", 'Müdür memnun: "bu yıl harika sonuçlar elde ettik".'),
    ("tabloda_ozel_ad", "| Sorumlu |\n|---|\n| Ayşe Kaya |", "| Sorumlu |\n|---|\n| Ali Demir |"),
    ("olumsuz_emir_cogul", "Bunu unutmayalım.", "Bunu unutalım."),
    ("maksizin", "İzin almaksızın girdi.", "İzin alarak girdi."),
    ("ne_ne", "Ne hız ne kalite arttı.", "Hız ve kalite arttı."),
    ("diyse", "Rapor gelmediyse bekle.", "Rapor geldiyse bekle."),
    ("iyorsa", "Sistem çalışmıyorsa ara.", "Sistem çalışıyorsa ara."),
    ("mazdi", "Eskiden olmazdı.", "Eskiden olurdu."),
    ("yumusayan_ay", "Aralığın sonunda biter.", "Kasımın sonunda biter."),
]

# Anlam aynı: GECTI beklenir
ESDEGERLER = [
    ("firmadan", "Firmadan bilgi aldık.", "Şirketten bilgi aldık."),
    ("namaz", "Sabah namaz vakti erken.", "Sabah ibadet vakti erken."),
    ("iyelikli_ad_fiil", "Benim gelmem gerek.", "Gelişim şart."),
    ("gereklilik", "Kaynak paylaşılmaması gerekir.", "Kaynak paylaşılmamalı."),
    ("klise", "Unutmamak gerekir ki hız önemlidir.", "Hız önemlidir."),
    ("pazar_yeri", "Pazara gidip elma aldık.", "Çarşıya gidip elma aldık."),
    ("eksi_yazi", "Sıcaklık eksi 5 derece.", "Sıcaklık -5 derece."),
    ("aralik", "Fiyat 10-20 lira.", "Fiyat 10-20 lira arasında."),
    ("stilize_rakam", "𝟮𝟬𝟮𝟰 yılında başladı.", "2024 yılında başladı."),
    ("tirnak_bicimi", 'Müdür "sonuç iyi oldu" dedi.', "Müdür “sonuç iyi oldu” dedi."),
    ("terim_tirnagi", "Terim yapay zekâ olarak geçer.", 'Terim "yapay zekâ" olarak geçer.'),
    ("tablo_basligi", "| Ad Soyad |\n|---|\n| Ayşe Kaya |", "| Sorumlu Kişi |\n|---|\n| Ayşe Kaya |"),
]

# (metin, P0 beklenir mi)
P0_VAKALARI = [
    ("Bu doğru değil. Bu yüzden toplantıyı erteledik.", False),
    ("Bu bir hata değil. Bu yüzden geri almadık.", False),
    ("Bu bir sorun değil çünkü yedek sunucu hazırdır.", False),
    ("Bu bir sorun değil, yedek vardır.", False),
    ("Bu sadece bir araç değil. Bu bir devrim.", True),
    ("Bu bir ürün değil, bir deneyimdir.", True),
    ("Bu araç sadece hız sağlamakla kalmıyor, aynı zamanda kaliteyi artırıyor.", True),
    ("Hız kazandırmakla kalmaz, aynı zamanda maliyeti düşürür.", True),
]


class DenetimRegresyon(unittest.TestCase):
    def test_anlam_degisimleri_yakalanir(self) -> None:
        for ad, orijinal, duzenlenmis in KACIRMALAR:
            with self.subTest(ad):
                self.assertEqual(korunum_dogrula(orijinal, duzenlenmis)["durum"], "INCELEME_GEREKIR")

    def test_esdeger_metinler_gecer(self) -> None:
        for ad, orijinal, duzenlenmis in ESDEGERLER:
            with self.subTest(ad):
                sonuc = korunum_dogrula(orijinal, duzenlenmis)
                self.assertEqual(sonuc["durum"], "GECTI", sonuc["uyarilar"])

    def test_negatif_paralellik_sinirlari(self) -> None:
        for metin, beklenen in P0_VAKALARI:
            with self.subTest(metin):
                self.assertEqual(analiz_et(metin)["sayilar"]["P0"] > 0, beklenen)

    def test_nli_celiski_destekle_tartilir_ve_maddeler_denetlenir(self) -> None:
        metin = "Eski sürüm çok hızlıydı. Yeni sürüm çok yavaş."

        def skorla(oncul: str, hipotez: str) -> dict[str, float]:
            if oncul == hipotez:
                return {"entailment": 0.99, "contradiction": 0.0}
            return {"entailment": 0.05, "contradiction": 0.90}

        self.assertEqual(nli_korunum_dogrula(metin, metin, skorlayici=skorla)["durum"], "GECTI")
        self.assertEqual(
            len(nli_korunum_dogrula(metin, "Yeni sürüm çok hızlı.", skorlayici=skorla)["celiskiler"]), 1
        )
        ekli = nli_korunum_dogrula(metin, metin + "\n\n- Şirket kapandı.", skorlayici=skorla)
        self.assertEqual(ekli["durum"], "UYARI")


if __name__ == "__main__":
    unittest.main()
