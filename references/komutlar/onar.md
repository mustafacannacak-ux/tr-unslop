# Komut: `onar` (Tam Türkçe Onarım)

1. Metnin bağlamını (`blog`, `sosyal-medya`, `teknik`, `kurumsal`, `akademik`, `edebi`) belirle ve `presets/` dosyasını oku.
2. `tr-unslop --dosya girdi.txt --baglam <baglam>` (veya `python "<SKILL_DIZINI>/tr_unslop/cli.py" --dosya girdi.txt --baglam <baglam>`) çalıştır.
3. Önce `P0` (AI ifşaları, negatif paralellik), sonra `P1` (sentaks, `-mAktAdIr`, kalın madde, Unicode font), ardından `P2` (TDK, ritim, üçlü liste) sorunlarını onar.
4. İngilizce iskeleti sola dallanan, ulaçlı doğal Türkçe cümle mimarisiyle yeniden kur.
5. Çıktıyı `tr-unslop --dosya cikti.txt --baglam <baglam> --karsilastir girdi.txt --kati` (veya `python "<SKILL_DIZINI>/tr_unslop/cli.py" ...`) ile doğrula (en fazla 2 tur).
6. Silme testini uygula. Kullanıcı özellikle rapor istemediyse temizlenmiş metni ve kısaca skor değişimini döndür.
