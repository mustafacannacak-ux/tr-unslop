"""tr-unslop birim ve CLI entegrasyon testleri."""

from __future__ import annotations

import json
import os
import pathlib
import py_compile
import subprocess
import sys
import tempfile
import unittest

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from tr_unslop import analiz_et, korunum_dogrula  # noqa: E402
from tr_unslop._prose import alintilari_maskele, cumleler, duz_yazi_gorunumu  # noqa: E402
from tr_unslop.phrase_scan import kalip_tara  # noqa: E402
from tr_unslop.rhythm_scan import ritim_tara  # noqa: E402
from tr_unslop.structure_scan import yapi_tara  # noqa: E402


class TestProseVeMuafiyetler(unittest.TestCase):
    def test_kod_blogu_ve_alinti_muafiyeti(self) -> None:
        metin = (
            'Konuşmacı "Günümüzün hızla değişen dünyasında yadsınamaz bir rol oynar." dedi.\n\n'
            "```python\n"
            "# kritik bir rol oynamaktadır\n"
            'x = "kusursuz bir şekilde"\n'
            "```\n\n"
            "Toplantıda 40 kişi yer aldı."
        )
        gorunum = duz_yazi_gorunumu(metin)
        self.assertNotIn("yadsınamaz", gorunum.alintisiz)
        self.assertNotIn("kritik bir rol", gorunum.kodsuz)
        sonuc = analiz_et(metin, baglam="blog")
        self.assertEqual(sonuc["derece"], "GECTI", sonuc["ozet"])
        self.assertEqual(sonuc["sayilar"]["P0"], 0)

    def test_kisa_tirnaklar_arasi_metin_yutulmaz(self) -> None:
        metin = 'Buna "AI" diyoruz; günümüzün hızla değişen dünyasında kritik bir rol oynuyor, yani "YZ" önemli.'
        maskeli = alintilari_maskele(metin)
        self.assertIn("kritik bir rol oynuyor", maskeli)
        sonuc = analiz_et(metin, baglam="blog")
        kimlikler = {b["kural_kimligi"] for b in sonuc["bulgular"]}
        self.assertIn("tr_gunumuz_hizla", kimlikler)
        self.assertIn("tr_kritik_rol", kimlikler)

    def test_turkce_kisaltma_cumle_bolme(self) -> None:
        metin = "Prof. Dr. Ayşe Kaya toplantıya katıldı. Saat 14.30'da sunum başladı. Ortalama süre 3.5 dakika sürdü."
        self.assertEqual(len(cumleler(metin)), 3)


class TestCekimYanlisPozitifVeBaglam(unittest.TestCase):
    def test_unlu_daralmasi_ve_istege_bagli_bir(self) -> None:
        for ifade, beklenen_kural in (
            ("Bu araç kritik bir rol oynuyor.", "tr_kritik_rol"),
            ("Ekibimiz sınırları zorluyoruz.", "tr_sinirlari_zorla"),
            ("Kalite büyük önem taşıyor.", "tr_buyuk_onem_arz"),
        ):
            bulgular = kalip_tara(ifade, baglam="genel")
            kimlikler = {b["kural_kimligi"] for b in bulgular}
            self.assertIn(beklenen_kural, kimlikler, f"Yakalanmadı: {ifade}")

    def test_teknik_yanlis_pozitifler_gecer(self) -> None:
        metin = (
            "Devredeki DC-DC dönüştürücü verimli çalışır. "
            "Siber güvenlik mimarisi derinlemesine savunma prensibine dayanır."
        )
        sonuc = analiz_et(metin, baglam="teknik")
        self.assertEqual(sonuc["derece"], "GECTI", sonuc["ozet"])
        self.assertEqual(sonuc["sayilar"]["P0"], 0)
        self.assertEqual(sonuc["slop_puani"], 0)

    def test_akademik_ve_blog_farki(self) -> None:
        metin = (
            "Bu bağlamda söz konusu veriler incelenmektedir. "
            "Öte yandan, bulgular tutarlılık göstermektedir. "
            "Sonuç olarak ek analiz önerilir."
        )
        akademik = analiz_et(metin, baglam="akademik")
        blog = analiz_et(metin, baglam="blog")
        self.assertEqual(akademik["derece"], "GECTI", akademik["ozet"])
        self.assertGreater(blog["slop_puani"], akademik["slop_puani"])

    def test_edebi_adeta_bilgi_blog_p0(self) -> None:
        metin = "Rüzgâr âdeta yüzümüze fısıldıyordu."
        self.assertEqual(kalip_tara(metin, baglam="edebi")[0]["ciddiyet"], "BILGI")
        self.assertEqual(kalip_tara(metin, baglam="blog")[0]["ciddiyet"], "P0")

    def test_ardisik_uc_maktadir_akademikte_uyari(self) -> None:
        metin = (
            "Bu model verileri sınıflandırmaktadır. "
            "Sistem hata oranlarını düşürmektedir. "
            "Yöntem farklı kümelerde sınanmaktadır."
        )
        kimlikler = {b["kural_kimligi"] for b in yapi_tara(metin, baglam="akademik")}
        self.assertIn("maktadir_tekrari", kimlikler)

    def test_tekrar_agirligi_ve_uzunluk_normalizasyonu(self) -> None:
        tek = "Bu araç yadsınamaz bir fayda sağlar."
        cok = " ".join([tek] * 10)
        r_tek = analiz_et(tek, baglam="blog")
        r_cok = analiz_et(cok, baglam="blog")
        self.assertGreater(r_cok["ham_puan"], r_tek["ham_puan"])
        self.assertEqual(
            [b["tekrar"] for b in r_cok["bulgular"] if b["kural_kimligi"] == "tr_yadsinamaz"],
            [10],
        )

        # Uzun temiz metinde tek bulgu ölçeklenir
        uzun_dolgu = " ".join(["Doğal bir cümle yazdık ve konuyu sade anlattık."] * 40)
        r_kisa = analiz_et(tek, baglam="blog")
        r_uzun = analiz_et(f"{tek} {uzun_dolgu}", baglam="blog")
        self.assertLess(r_uzun["uzunluk_olcegi"], 1.0)
        self.assertLess(r_uzun["slop_puani"], r_kisa["slop_puani"])

    def test_ritim_dusuk_burstiness_yakalanir(self) -> None:
        metin = (
            "Bu sistem verileri hızlıca işler. "
            "Ayrıca kayıtları güvenle saklar. "
            "Raporları düzenli olarak hazırlar. "
            "Sonuçları ekibe anında gönderir."
        )
        metrikler, bulgular = ritim_tara(metin, baglam="blog")
        self.assertLess(metrikler["burstiness_cov"], 0.35)
        self.assertTrue(any(b["kural_kimligi"] == "dusuk_burstiness" for b in bulgular))


class TestKorunumVeCLI(unittest.TestCase):
    def test_korunum_tum_aciklar(self) -> None:
        # Olumsuzluk tersleme
        k_neg = korunum_dogrula("Maliyetler artmadı.", "Maliyetler arttı.")
        self.assertEqual(k_neg["durum"], "INCELEME_GEREKIR")
        self.assertTrue(k_neg["olumsuzluk_uyarisi"])

        # Sayı takası
        k_swap = korunum_dogrula("A %20, B %35 arttı.", "A %35, B %20 arttı.")
        self.assertEqual(k_swap["durum"], "INCELEME_GEREKIR")
        self.assertTrue(k_swap["sayi_eslesme_uyarisi"])

        # Özel ad değişimi
        k_ad = korunum_dogrula("Ayşe Kaya toplantıya katıldı.", "Ali Demir toplantıya katıldı.")
        self.assertEqual(k_ad["durum"], "INCELEME_GEREKIR")
        self.assertIn("Ayşe", k_ad["dusen_ozel_adlar"])
        self.assertIn("Ali", k_ad["eklenen_ozel_adlar"])

        # Tekil ihtiyat sözcükleri
        for ori, duz in (
            ("Sonuç muhtemelen değişecek.", "Sonuç değişecek."),
            ("Olası gecikme planı etkiler.", "Gecikme planı etkiler."),
            ("Katılım yaklaşık 40 kişiydi.", "Katılım 40 kişiydi."),
        ):
            k_iht = korunum_dogrula(ori, duz)
            self.assertEqual(k_iht["durum"], "INCELEME_GEREKIR", f"Kaçtı: {ori} -> {duz}")
            self.assertTrue(k_iht["kiplik_uyarisi"])

        # Uydurma sayı + düşen URL + kiplik
        k_mix = korunum_dogrula(
            "Yeni sürüm gecikmeyi %20 azaltabilir. https://ornek.com/v1",
            "Yeni sürüm gecikmeyi %35 azaltır.",
        )
        self.assertIn("%35", k_mix["eklenen_sayilar"])
        self.assertIn("%20", k_mix["dusen_sayilar"])
        self.assertIn("https://ornek.com/v1", k_mix["dusen_urller"])
        self.assertTrue(k_mix["kiplik_uyarisi"])

    def test_cli_modul_ve_dosya_yolu_calisir(self) -> None:
        env = {**os.environ, "PYTHONUTF8": "1"}
        girdi_kotu = KOK / "ornekler" / "ornek-girdiler" / "blog_ai_taslak.txt"

        # python -m tr_unslop
        proc_mod = subprocess.run(
            [sys.executable, "-m", "tr_unslop", "--dosya", str(girdi_kotu), "--baglam", "blog", "--format", "json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            cwd=str(KOK),
            check=True,
        )
        veri = json.loads(proc_mod.stdout)
        self.assertEqual(veri["derece"], "YUKSEK_SLOP")
        self.assertIn("ham_puan", veri)
        self.assertIn("uzunluk_olcegi", veri)

        # Başka bir dizinden doğrudan cli.py çağrısı (SKILL.md taşınabilirlik testi)
        cli_path = KOK / "tr_unslop" / "cli.py"
        with tempfile.TemporaryDirectory() as tmpdir:
            proc_kati = subprocess.run(
                [sys.executable, str(cli_path), "--dosya", str(girdi_kotu), "--baglam", "blog", "--kati"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=env,
                cwd=tmpdir,
            )
            self.assertEqual(proc_kati.returncode, 1)

    def test_py_compile_tum_moduller(self) -> None:
        for py in (KOK / "tr_unslop").glob("*.py"):
            py_compile.compile(str(py), doraise=True)
        py_compile.compile(str(KOK / "evals" / "eval_calistir.py"), doraise=True)


if __name__ == "__main__":
    unittest.main()
