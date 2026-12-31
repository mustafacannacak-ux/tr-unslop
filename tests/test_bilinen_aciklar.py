"""Denetimde doğrulanan, henüz kapatılmamış açıklar.

Her vaka `expectedFailure` olarak işaretlidir: açık sürdükçe paket yeşil kalır,
açık kapatıldığında "unexpected success" verir. O zaman vakayı buradan çıkarıp
`test_denetim_regresyon.py` dosyasına taşıyın.
"""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from tr_unslop import analiz_et, korunum_dogrula, stilometri_tara  # noqa: E402
from tr_unslop._prose import cumleler  # noqa: E402

# (ad, orijinal, düzenlenmiş): anlam aynı, GECTI beklenir
YANLIS_ALARMLAR = [
    ("su_alti", "Su altı kamerası aldık.", "Su altında çalışan kamera aldık."),
    ("pazar_payi", "Şirketin pazar payı büyük.", "Şirketin piyasadaki payı büyük."),
    ("bilesik_sayi", "Toplam yirmi beş kişi geldi.", "Toplam 25 kişi geldi."),
    ("yaziyla_yuzde", "Kâr yüzde yirmi arttı.", "Kâr %20 arttı."),
    ("binlik_ayirici", "Toplam 1.000 kişi.", "Toplam 1000 kişi."),
    ("ad_fiil_ve", "Kayıt ekleme ve silme kolaylaştı.", "Kayıt eklemek ve silmek kolaylaştı."),
]

AI_KALIPLARI = [
    ("isik_tutmaktadir", "Bu çalışma konuya ışık tutmaktadır."),
]


class BilinenAciklar(unittest.TestCase):
    @unittest.expectedFailure
    def test_sira_sayisi_cumleyi_bolmez(self) -> None:
        self.assertEqual(len(cumleler("Osmanlı 19. yüzyılda büyük bir değişim yaşadı.")), 1)

    @unittest.expectedFailure
    def test_sutun_ham_metne_gore(self) -> None:
        metin = "Bekledik… Sonra âdeta uçtu."
        konum = analiz_et(metin)["bulgular"][0]["konumlar"][0]
        self.assertEqual(konum["sutun"], metin.index("âdeta") + 1)

    @unittest.expectedFailure
    def test_uzun_metinde_dort_ayni_acilis_normal(self) -> None:
        cumle_listesi = [f"Sözcük{i} burada duruyor." for i in range(46)]
        for i in (5, 15, 25, 35):
            cumle_listesi[i] = "Bu " + cumle_listesi[i]
        kimlikler = {b["kural_kimligi"] for b in stilometri_tara(" ".join(cumle_listesi))[1]}
        self.assertNotIn("tekrarli_cumle_baslangici", kimlikler)


def _korunum_testi(orijinal: str, duzenlenmis: str, beklenen: str):
    def test(self: unittest.TestCase) -> None:
        self.assertEqual(korunum_dogrula(orijinal, duzenlenmis)["durum"], beklenen)

    return unittest.expectedFailure(test)


def _p0_testi(metin: str, p0_beklenir: bool):
    def test(self: unittest.TestCase) -> None:
        self.assertEqual(analiz_et(metin)["sayilar"]["P0"] > 0, p0_beklenir)

    return unittest.expectedFailure(test)


for _ad, _o, _d in YANLIS_ALARMLAR:
    setattr(BilinenAciklar, f"test_yanlis_alarm_{_ad}", _korunum_testi(_o, _d, "GECTI"))
for _ad, _m in AI_KALIPLARI:
    setattr(BilinenAciklar, f"test_ai_kacirma_{_ad}", _p0_testi(_m, True))


if __name__ == "__main__":
    unittest.main()
