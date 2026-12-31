"""Bağımsız denetimde bulunup kapatılan açıkların kalıcı regresyon testleri."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from tr_unslop import analiz_et, korunum_dogrula, nli_korunum_dogrula, stilometri_tara  # noqa: E402
import tr_unslop  # noqa: E402
from tr_unslop import cli  # noqa: E402
from tr_unslop._prose import cumleler  # noqa: E402
from tr_unslop.validate_preservation import _yuzde_normalize  # noqa: E402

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

# İki yönde de sınanan çiftler: sayı yazımı, eşsesliler ve ad-fiiller
ESDEGER_CIFTLER = [
    ("Su altı kamerası aldık.", "Su altında çalışan kamera aldık."),
    ("Çocuk elmayı yedi.", "Çocuk elmayı bitirdi."),
    ("Şirketin pazar payı büyük.", "Şirketin piyasadaki payı büyük."),
    ("Bu aralık geniş.", "Bu mesafe geniş."),
    ("Toplam yirmi beş kişi geldi.", "Toplam 25 kişi geldi."),
    ("Kâr yüzde yirmi arttı.", "Kâr %20 arttı."),
    ("Çalışanların yüzde yirmisi ayrıldı.", "Çalışanların %20'si ayrıldı."),
    ("Toplam 1.000 kişi.", "Toplam 1000 kişi."),
    ("Yanıt 14 ms sürer.", "Yanıt 14 milisaniye sürer."),
    ("Bütçe 5 bin TL.", "Bütçe 5.000 lira."),
    ("Bütçe iki buçuk milyon dolar.", "Bütçe 2,5 milyon dolar."),
    ("Bütçe 2.500.000 dolar.", "Bütçe 2,5 milyon dolar."),
    ("Beş bin üç yüz kişi geldi.", "5.300 kişi geldi."),
    ("Yüz elli kişi geldi.", "150 kişi geldi."),
    ("Yirmi birinci yüzyıl başladı.", "21. yüzyıl başladı."),
    ("Bin kişi geldi.", "1000 kişi geldi."),
    ("Yüzde yüz haklı.", "%100 haklı."),
    ("İki yüz kişi.", "200 kişi."),
    ("Bir milyon kişi.", "1 milyon kişi."),
    ("18 yaş altı giremez.", "18 yaşından küçükler giremez."),
    ("Kayıt ekleme ve silme kolaylaştı.", "Kayıt eklemek ve silmek kolaylaştı."),
    ("- Ekleme\n- Silme", "- Kayıt eklemek\n- Kayıt silmek"),
    ("| Silme |", "| Silmek |"),
    ("Bin bir çeşit ürün var.", "Pek çok ürün var."),
    ("Yüz bir anda kızardı.", "Yüz aniden kızardı."),
]

# Yukarıdaki eşdeğerliklerin gizlememesi gereken gerçek değişiklikler
FARKLI_CIFTLER = [
    ("Altı kişi geldi.", "Kişiler geldi."),
    ("Toplantıda altı karar aldık.", "Toplantıda karar aldık."),
    ("Şirketin altı projesi var.", "Şirketin beş projesi var."),
    ("Skor yedi.", "Skor sekiz."),
    ("Toplam yirmi beş kişi geldi.", "Toplam 20 kişi geldi."),
    ("Kâr yüzde yirmi arttı.", "Kâr %30 arttı."),
    ("Kâr yüzde yirmi arttı.", "Kâr 20 arttı."),
    ("Toplam 1.000 kişi.", "Toplam 100 kişi."),
    ("Bütçe 5 bin TL.", "Bütçe 5 milyon TL."),
    ("Bütçe 5 bin TL.", "Bütçe 5 TL."),
    ("Oran 1,5 oldu.", "Oran 15 oldu."),
    ("Oran 0.125 oldu.", "Oran 125 oldu."),
    ("5 binada yangın çıktı.", "5000 yangın çıktı."),
    ("Yanıt 14 ms sürer.", "Yanıt 14 sn sürer."),
    ("Fiyat 5 dolar.", "Fiyat 5 euro."),
    ("Toplantı pazar yapılacak.", "Toplantı cuma yapılacak."),
    ("Toplantı pazar yapılacak.", "Toplantı yapılacak."),
    ("Pazar günü geldi.", "Geldi."),
    ("Aralık ayında bitti.", "Bitti."),
    ("Parolayı silme ve değiştirme.", "Parolayı sil ve değiştir."),
    ("Dosyayı silme ve bekle.", "Dosyayı sil ve bekle."),
    ("- Parolayı paylaşma", "- Parolayı paylaş"),
    ("- Asla silme", "- Asla sil"),
    ("- Linke basma", "- Linke bas"),
    ("Silme.", "Sil."),
    ("Üç beş gün.", "35 gün."),
    ("On on beş dakika.", "25 dakika."),
    ("12.05.2024 tarihinde.", "12.06.2024 tarihinde."),
    ("İki buçuk saat.", "İki saat."),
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
    ("Bu çalışma konuya ışık tutmaktadır.", True),
    ("Bu rapor sürece ışık tutmayı amaçlıyor.", True),
    ("Fenerle ışık tuttu ve yolu buldu.", False),
    ("Süreyi kısaltmakla kalmaz, aynı zamanda hataları azaltır.", True),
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

    def test_ciftler_iki_yonde(self) -> None:
        for ciftler, beklenen in ((ESDEGER_CIFTLER, "GECTI"), (FARKLI_CIFTLER, "INCELEME_GEREKIR")):
            for a, b in ciftler:
                for x, y in ((a, b), (b, a)):
                    with self.subTest(f"{x!r} -> {y!r}"):
                        sonuc = korunum_dogrula(x, y)
                        self.assertEqual(sonuc["durum"], beklenen, sonuc["uyarilar"])

    def test_yaziyla_sayi_gidis_donus(self) -> None:
        birler = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
        onlar = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]

        def uc_hane(n: int) -> list[str]:
            y = n // 100
            return [*([birler[y]] if y > 1 else []), *(["yüz"] if y else []), onlar[n // 10 % 10], birler[n % 10]]

        def yaz(n: int) -> str:
            m, b, k = n // 10**6, n // 1000 % 1000, n % 1000
            sozler = [*(uc_hane(m) + ["milyon"] if m else [])]
            sozler += [*(uc_hane(b) if b > 1 else []), *(["bin"] if b else []), *uc_hane(k)]
            return " ".join(s for s in sozler if s)

        for n in [*range(2, 1200), *range(1200, 5_000_000, 7919)]:
            self.assertEqual(_yuzde_normalize(f"Toplam {yaz(n)} kişi geldi."), f"Toplam {n} kişi geldi.")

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


    def test_cumle_bolme_sira_sayisi_ve_kisaltma(self) -> None:
        for metin, beklenen in (
            ("Osmanlı 19. yüzyılda büyük bir değişim yaşadı.", 1),
            ("19. yüzyılda büyük bir değişim yaşandı. Sonuçları ağır oldu.", 2),
            ("Osmanlı\n19. yüzyılda büyük bir değişim yaşadı.", 1),
            ("Kanunun 3. ve 4. maddeleri değişti.", 1),
            ("Tahta II. Abdülhamid geçti.", 1),
            ("Ülke 1. Dünya Savaşı sonrasında kuruldu.", 1),
            ("Kaya vd. bunu gösterdi.", 1),
            ("Kent M.Ö. 300 yılında kuruldu.", 1),
            ("Kitabı M. Kemal yazdı.", 1),
            ("Proje 2024. Sonra her şey değişti burada.", 2),
            ("Şirket büyüdü 2024. Ekip de büyüdü.", 2),
            ("Üç adım var burada.\n1. Elma alın hemen\n2. Armut alın hemen", 1),
        ):
            with self.subTest(metin):
                tum = cumleler(metin)
                self.assertEqual(len(tum), beklenen, tum)

    def test_sutunlar_ham_metne_gore(self) -> None:
        for metin in (
            "Bekledik… Sonra âdeta uçtu.",
            "𝗕𝘂 ﬁkir.\nBekledik… Sonra âdeta uçtu.",
            "Ka\u0302r ½ arttı, âdeta uçtu.",
            "Bir\r\niki… âdeta uçtu.",
        ):
            with self.subTest(metin):
                konum = [b for b in analiz_et(metin)["bulgular"] if b["konumlar"]][-1]["konumlar"][0]
                satir = metin.split("\n")[konum["satir"] - 1]
                self.assertTrue(satir[konum["sutun"] - 1 :].startswith("âdeta"), konum)

    def test_tekrarli_acilis_uzunluga_gore(self) -> None:
        def bulundu(konumlar: tuple[int, ...], toplam: int) -> bool:
            liste = [f"Sözcük{i} burada duruyor." for i in range(toplam)]
            for i in konumlar:
                liste[i] = "Bu " + liste[i]
            bulgular = stilometri_tara(" ".join(liste))[1]
            return "tekrarli_cumle_baslangici" in {b["kural_kimligi"] for b in bulgular}

        self.assertFalse(bulundu((5, 15, 25, 35), 46))
        self.assertTrue(bulundu((5, 6, 8, 10), 46))
        self.assertTrue(bulundu((0, 3, 6, 9), 10))
        self.assertTrue(bulundu(tuple(range(0, 46, 4)), 46))


    def test_cli_okunamayan_dosyada_kisa_hata(self) -> None:
        with tempfile.TemporaryDirectory() as klasor:
            kok = pathlib.Path(klasor)
            (kok / "tr.txt").write_bytes("Şu ağaç çok güzel.".encode("cp1254"))
            (kok / "iyi.txt").write_text("Bugün geldim.", encoding="utf-8")
            iyi = str(kok / "iyi.txt")
            for args, beklenen in (
                (["--dosya", str(kok / "yok.txt")], "bulunamadı"),
                (["--kati", iyi, str(kok / "yok.txt")], "bulunamadı"),
                (["--dosya", iyi, "--karsilastir", str(kok / "yok.txt")], "bulunamadı"),
                (["--dosya", klasor], "klasör"),
                (["--dosya", str(kok / "tr.txt")], "UTF-8"),
            ):
                with self.subTest(args):
                    hata = io.StringIO()
                    with contextlib.redirect_stderr(hata), self.assertRaises(SystemExit) as cikis:
                        cli.main(args)
                    self.assertEqual(cikis.exception.code, 2)
                    self.assertIn(beklenen, hata.getvalue())

    def test_dis_inceleme_bulgulari(self) -> None:
        edilgen = "Çalışmalar planlanmıştır. Ekipler belirlenmiştir. Kaynaklar sağlanacaktır."
        for baglam, metin, kural, beklenen in (
            ("blog", "Süreci baştan uca optimize ederek hızlandık.", "tr_bastan_uca", True),
            ("blog", "Kitabı baştan uca okudum.", "tr_bastan_uca", False),
            ("kurumsal", "Bu yolculukta bize güvenen herkese teşekkürler.", "tr_bu_yolculukta", True),
            ("blog", "Bu yolculukta iki kez mola verdik.", "tr_bu_yolculukta", False),
            ("blog", "Telefon hayatın vazgeçilmez bir parçası oldu.", "tr_vazgecilmez_parca", True),
            ("blog", "Bu hak vazgeçilmezdir.", "tr_vazgecilmez_parca", False),
            ("blog", "Bu gelişme yeni ufuklar açtı.", "tr_yeni_ufuklar", True),
            ("blog", "Bu bir maliyet değildir; aksine bir yatırımdır.", "negatif_paralellik_aksine", True),
            ("blog", "Aksine, hava çok güzeldi.", "negatif_paralellik_aksine", False),
            ("akademik", "Dönüştürücü tabanlı dil modeli kullanıldı.", "tr_donusturucu", False),
            ("akademik", "Dönüştürücü mimarisi incelendi.", "tr_donusturucu", False),
            ("blog", "Dil modeli dönüştürücü bir etki yarattı.", "tr_donusturucu", True),
            ("blog", "Bu dönüştürücü deneyim herkesi etkiledi.", "tr_donusturucu", True),
            ("blog", "Hersey yolunda.", "tdk_hersey", True),
            ("blog", "Hersey'in romanını okudum.", "tdk_hersey", False),
            ("blog", "Suan calisiyor.", "tdk_suan", True),
            ("blog", "Pekcok kisi geldi.", "tdk_pekcok", True),
            ("blog", "Bircok kisi geldi.", "tdk_bircok", False),
            ("kurumsal", edilgen, "edilgen_yigilma", True),
            ("akademik", edilgen, "edilgen_yigilma", False),
            ("kurumsal", "Ali ödülü kazanmıştır. Ayşe evi bulmuştur. Can aracı kullanmıştır.", "edilgen_yigilma", False),
        ):
            with self.subTest(metin, kural=kural):
                kimlikler = {b["kural_kimligi"] for b in analiz_et(metin, baglam)["bulgular"]}
                self.assertEqual(kural in kimlikler, beklenen, kimlikler)

    def test_surum_her_yerde_ayni(self) -> None:
        kok = pathlib.Path(__file__).resolve().parent.parent
        surum = tr_unslop.__version__
        eklenti = json.loads((kok / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(eklenti["version"], surum)
        for dosya, satir in (
            ("pyproject.toml", f'version = "{surum}"'),
            ("SKILL.md", f'surum: "{surum}"'),
            ("CITATION.cff", f'version: "{surum}"'),
        ):
            self.assertIn(satir, (kok / dosya).read_text(encoding="utf-8"), dosya)

    def test_dizin_paketi_guncel_ve_kodsuz(self) -> None:
        kok = pathlib.Path(__file__).resolve().parent.parent
        tanim = importlib.util.spec_from_file_location("dizin", kok / "docs" / "dizin_paketi_uret.py")
        assert tanim is not None and tanim.loader is not None
        modul = importlib.util.module_from_spec(tanim)
        tanim.loader.exec_module(modul)
        beklenen = modul.paket()
        klasor = kok / "claude-dizini"
        mevcut = {p.relative_to(klasor).as_posix() for p in klasor.rglob("*") if p.is_file()}
        self.assertEqual(mevcut, set(beklenen), "python docs/dizin_paketi_uret.py çalıştırın")
        for yol, icerik in beklenen.items():
            with self.subTest(yol):
                if isinstance(icerik, bytes):
                    self.assertEqual((klasor / yol).read_bytes(), icerik)
                    continue
                self.assertEqual((klasor / yol).read_text(encoding="utf-8"), icerik)
                self.assertTrue(yol == "LICENSE" or yol.endswith((".md", ".json")))
                self.assertNotRegex(icerik, r"(?i)python |pip install|\.py\b|```|https?://|www\.|^#!|\$[A-Z{]|&#")

    def test_cli_eksik_paket_ve_bom(self) -> None:
        hata, cikti = io.StringIO(), io.StringIO()
        with mock.patch.object(cli, "analiz_et", side_effect=ImportError("zeyrek gerekli")):
            with contextlib.redirect_stderr(hata):
                self.assertEqual(cli.main(["--metin", "Deneme."]), 2)
        self.assertIn("zeyrek gerekli", hata.getvalue())
        with tempfile.TemporaryDirectory() as klasor:
            yol = pathlib.Path(klasor) / "bom.txt"
            yol.write_text("âdeta uçtu.", encoding="utf-8-sig")
            with contextlib.redirect_stdout(cikti):
                cli.main(["--dosya", str(yol)])
        self.assertIn("S1:1 ", cikti.getvalue())


if __name__ == "__main__":
    unittest.main()
