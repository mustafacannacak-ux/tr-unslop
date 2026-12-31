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
from tr_unslop._prose import alintilari_maskele, cumleler, duz_yazi_gorunumu, sozcukler  # noqa: E402
from tr_unslop.phrase_scan import kalip_tara  # noqa: E402
from tr_unslop.rhythm_scan import ritim_tara  # noqa: E402
from tr_unslop.structure_scan import yapi_tara  # noqa: E402
from tr_unslop.validate_preservation import _ihtiyat_say, _olumsuzluk_analizi  # noqa: E402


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

    def test_sapkali_harfler_bolunmez(self) -> None:
        self.assertEqual(sozcukler("Hâlâ âdeta kârlı bir îcat."), ["Hâlâ", "âdeta", "kârlı", "bir", "îcat"])

    def test_tilde_kod_blogu_muafiyeti(self) -> None:
        metin = (
            "Örnek yapılandırma:\n\n"
            "~~~python\n"
            "# günümüzün hızla değişen dünyasında kritik bir rol oynar\n"
            "~~~\n\n"
            "Değişiklik yeniden başlatınca etkinleşir."
        )
        sonuc = analiz_et(metin, baglam="teknik")
        self.assertEqual(sonuc["derece"], "GECTI", sonuc["ozet"])
        self.assertEqual(sonuc["sayilar"]["P0"], 0)

    def test_elle_satir_kaydirma_ritmi_bozmaz(self) -> None:
        tek_satir = (
            "Kısa cümle.\n"
            "Burada oldukça uzun, birkaç ayrıntıyı tek nefeste toplayan ve konuyu açan bir cümle yer alıyor.\n"
            "Bir diğer kısa not.\n"
            "Son cümle ise dengeyi kurup okuru yumuşakça bir sonraki paragrafa taşıyan orta uzunlukta bir yargıdır."
        ).replace("\n", " ")
        kaydirilmis = (
            "Kısa cümle. Burada oldukça uzun, birkaç ayrıntıyı tek nefeste toplayan\n"
            "ve konuyu açan bir cümle yer alıyor. Bir diğer kısa not. Son cümle ise\n"
            "dengeyi kurup okuru yumuşakça bir sonraki paragrafa taşıyan orta\n"
            "uzunlukta bir yargıdır."
        )
        self.assertEqual(len(cumleler(tek_satir)), 4)
        self.assertEqual(len(cumleler(kaydirilmis)), 4)
        m1, _ = ritim_tara(tek_satir, baglam="blog")
        m2, _ = ritim_tara(kaydirilmis, baglam="blog")
        self.assertEqual(m1["burstiness_cov"], m2["burstiness_cov"])


class TestCekimYanlisPozitifVeBaglam(unittest.TestCase):
    def test_unlu_daralmasi_ve_istege_bagli_bir(self) -> None:
        for ifade, beklenen_kural in (
            ("Bu araç kritik bir rol oynuyor.", "tr_kritik_rol"),
            ("Ekibimiz sınırları zorluyoruz.", "tr_sinirlari_zorla"),
            ("Kalite büyük önem taşıyor.", "tr_buyuk_onem_arz"),
            ("Bu rapor sürece ışık tutacağını gösteriyor.", "tr_isik_tut"),
            ("Projeye birlikte katkı sunacağız.", "tr_katki_sunmak"),
            ("Önemli dönüm noktalarından geçiyoruz.", "tr_donum_noktasi"),
            ("Ekip kritik bir rol üstleniyor.", "tr_kritik_rol"),
            ("Veri güvenliği büyük bir öneme sahiptir.", "tr_buyuk_onem_arz"),
            ("Bu modül kritik bir role sahip.", "tr_kritik_rol"),
        ):
            bulgular = kalip_tara(ifade, baglam="genel")
            kimlikler = {b["kural_kimligi"] for b in bulgular}
            self.assertIn(beklenen_kural, kimlikler, f"Yakalanmadı: {ifade}")

        yapi_bulgular = {b["kural_kimligi"] for b in yapi_tara("Yada herhangibir dosya seçin.", baglam="genel")}
        self.assertIn("tdk_yada", yapi_bulgular)
        self.assertIn("tdk_herhangibir", yapi_bulgular)

    def test_konusma_cizgisi_bos_satir_sonrasi_muaf(self) -> None:
        diyalog = "Kapı açıldı.\n\n— Merhaba, geç kaldım."
        kimlikler = {b["kural_kimligi"] for b in yapi_tara(diyalog, baglam="edebi")}
        self.assertNotIn("tdk_uzun_cizgi", kimlikler)

        cumle_ici = "Bu cümle — ara söz — uzadı."
        kimlikler_ici = {b["kural_kimligi"] for b in yapi_tara(cumle_ici, baglam="blog")}
        self.assertIn("tdk_uzun_cizgi", kimlikler_ici)

    def test_tekil_adeta_uzun_metni_dusurmez_kumeleme_uyarir(self) -> None:
        temiz_blok = (
            "Sabah erken kalktım ve sokağa çıktım. "
            "Fırından taze ekmek kokusu geliyordu; köşedeki bakkal kepenklerini yeni kaldırmıştı. "
            "Durakta beklerken iki eski arkadaşla karşılaşıp kısaca sohbet ettik. "
            "Sonra otobüse binip pencereden yağmurun ıslattığı yolları izledim. "
        )
        uzun_metin = (temiz_blok * 15) + "Komşu kadın âdeta uçarak geldi."
        sonuc = analiz_et(uzun_metin, baglam="blog")
        self.assertEqual(sonuc["sayilar"]["P0"], 0, sonuc["ozet"])
        self.assertEqual(sonuc["derece"], "GECTI", sonuc["ozet"])

        kume_metin = "Bu adım âdeta bir dönüm noktası ve derinlemesine bir değişim yarattı."
        kume_sonuc = analiz_et(kume_metin, baglam="blog")
        kimlikler = {b["kural_kimligi"] for b in kume_sonuc["bulgular"]}
        self.assertIn("kalip_kumelenmesi", kimlikler)

    def test_sohbet_artigi_ve_iki_cumle_paralellik(self) -> None:
        for ornek, beklenen in (
            ("Harika bir soru! Elbette yardımcı olabilirim.", "tr_sohbet_artigi"),
            ("Hadi gelin birlikte keşfedelim! İster yeni başlayan olun, ister deneyimli olun.", "tr_hadi_gelin"),
            ("Bu sadece bir güncelleme değil. Bu bir devrim.", "negatif_paralellik_iki_cumle"),
        ):
            sonuc = analiz_et(ornek, baglam="genel")
            self.assertNotEqual(sonuc["derece"], "GECTI", f"Geçmemeliydi: {ornek}")
            kimlikler = {b["kural_kimligi"] for b in sonuc["bulgular"]}
            self.assertIn(beklenen, kimlikler)

    def test_tek_p0_derece_kati_tutarliligi(self) -> None:
        sonuc = analiz_et("Bu araç kritik bir rol oynuyor.", baglam="genel")
        self.assertEqual(sonuc["slop_puani"], 14)
        self.assertEqual(sonuc["sayilar"]["P0"], 1)
        self.assertEqual(sonuc["derece"], "DUZELTME_ONERILIR")

    def test_bulgu_konum_bilgisi_satir_sutun(self) -> None:
        metin = "İlk satır temiz.\nBurada yadsınamaz bir etki var.\nSon satırda yadsınamaz tekrar."
        bulgular = kalip_tara(metin, baglam="blog")
        yad = next(b for b in bulgular if b["kural_kimligi"] == "tr_yadsinamaz")
        self.assertEqual(yad["tekrar"], 2)
        self.assertEqual(yad["konumlar"][0]["satir"], 2)
        self.assertEqual(yad["konumlar"][0]["sutun"], 8)
        self.assertEqual(yad["konumlar"][1]["satir"], 3)
        self.assertEqual(yad["konumlar"][1]["sutun"], 13)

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

    def test_edebi_adeta_bilgi_blog_p2(self) -> None:
        metin = "Rüzgâr âdeta yüzümüze fısıldıyordu."
        self.assertEqual(kalip_tara(metin, baglam="edebi")[0]["ciddiyet"], "BILGI")
        self.assertEqual(kalip_tara(metin, baglam="blog")[0]["ciddiyet"], "P2")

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

        # Yeni v0.3.0 korunum senaryoları
        self.assertEqual(korunum_dogrula("14 dakika sürdü.", "14 saat sürdü.")["durum"], "INCELEME_GEREKIR")
        self.assertEqual(korunum_dogrula("5 milyon TL bütçe.", "5 milyar TL bütçe.")["durum"], "INCELEME_GEREKIR")
        self.assertEqual(korunum_dogrula("Ankara'da toplandık.", "İzmir'de toplandık.")["durum"], "INCELEME_GEREKIR")
        self.assertEqual(
            korunum_dogrula("Satışlar arttı ama kâr artmadı.", "Satışlar artmadı ama kâr arttı.")["durum"],
            "INCELEME_GEREKIR",
        )
        self.assertEqual(korunum_dogrula("Maliyet artmamaktadır.", "Maliyet artmaktadır.")["durum"], "INCELEME_GEREKIR")
        self.assertEqual(korunum_dogrula("Sistem sorunlu çalışıyor.", "Sistem sorunsuz çalışıyor.")["durum"], "INCELEME_GEREKIR")
        self.assertEqual(
            korunum_dogrula("Hız artabilir ve hata azalabilir.", "Hız artabilir ve hata azalır.")["durum"],
            "INCELEME_GEREKIR",
        )
        # Yanlış pozitif olmaması gerekenler
        self.assertEqual(korunum_dogrula("Gelir %20 arttı.", "Gelir yüzde 20 arttı.")["durum"], "GECTI")
        self.assertEqual(
            korunum_dogrula("Bu bir araştırmadır ve Ramazan ayında yapıldı.", "Bu bir araştırmadır, Ramazan ayında yapıldı.")["durum"],
            "GECTI",
        )

        # v0.4.0 regresyonları (olumsuz emir, -mAdAn, -mAdIğI, -mAyAn, yazıyla sayı, cümle başı ad, kısaltma)
        for ori, duz in (
            ("Parolanızı kimseyle paylaşmayın.", "Parolanızı kimseyle paylaşın."),
            ("Onay almadan sistemi kapatın.", "Onay alarak sistemi kapatın."),
            ("Testin geçmediğini gördük.", "Testin geçtiğini gördük."),
            ("Çalışmayan modülü kaldırdık.", "Çalışan modülü kaldırdık."),
            ("Kurulum üç gün sürer.", "Kurulum beş gün sürer."),
            ("Ahmet raporu hazırladı.", "Mehmet raporu hazırladı."),
            ("Veriler AWS üzerinde tutulur.", "Veriler GCP üzerinde tutulur."),
        ):
            self.assertEqual(
                korunum_dogrula(ori, duz)["durum"],
                "INCELEME_GEREKIR",
                f"Kaçırıldı: {ori} -> {duz}",
            )

        # v0.4.0 yanlış alarm düzeltmeleri
        self.assertEqual(_ihtiyat_say("Hata kayıtları açmış olabilir."), 1)
        self.assertEqual(
            korunum_dogrula("Hata kayıtları açmış olabilir.", "Hata kayıtları muhtemelen açtı.")["durum"],
            "GECTI",
        )
        self.assertEqual(_olumsuzluk_analizi("Sistem veriyi gömüyor.")[0], 0)
        self.assertEqual(
            korunum_dogrula("# Araçlar\n\nYeni sistem hızlı çalışır.", "Yeni sistem hızlı çalışır.")["durum"],
            "GECTI",
        )

        # v0.5.0 korunum regresyonları
        for ori, duz in (
            ("Dosya silinmemeli.", "Dosya silinmeli."),
            ("Ödeme gelmezse hesap askıya alınır.", "Ödeme gelirse hesap askıya alınır."),
            ("Kaydetmeyip çıktı.", "Kaydedip çıktı."),
            ("Komut:\n```bash\nrm -rf build\n```", "Komut:\n```bash\nrm -rf /\n```"),
            ("| Görev | Durum |\n| --- | --- |\n| Ödeme | onaylanmadı |", "| Görev | Durum |\n| --- | --- |\n| Ödeme | onaylandı |"),
            ("Etkinlik ocak ayında yapılacak.", "Etkinlik mart ayında yapılacak."),
        ):
            self.assertEqual(
                korunum_dogrula(ori, duz)["durum"],
                "INCELEME_GEREKIR",
                f"Kaçırıldı: {ori} -> {duz}",
            )
        # v0.5.0 yanlış alarm düzeltmeleri
        self.assertEqual(
            korunum_dogrula("Ayrıntılar için https://ornek.com/rapor.", "Ayrıntılar: https://ornek.com/rapor")["durum"],
            "GECTI",
        )
        self.assertEqual(
            korunum_dogrula("Toplantı Perşembe günü yapılacak.", "Toplantı perşembe günü yapılacak.")["durum"],
            "GECTI",
        )

    def test_cp1252_konsolda_cokmez(self) -> None:
        env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "tr_unslop",
                "--metin",
                "Günümüzün hızla değişen dünyasında kritik bir rol oynuyor — hâlâ.",
                "--baglam",
                "blog",
            ],
            capture_output=True,
            env=env,
            cwd=str(KOK),
            check=True,
        )
        cikti = proc.stdout.decode("utf-8")
        self.assertIn("tr-unslop Raporu", cikti)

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
