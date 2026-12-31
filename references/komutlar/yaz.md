# Komut: `yaz` (Sıfırdan Doğal Türkçe Üretim)

1. İstenen bağlam profilini (`presets/`) aç.
2. Metni İngilizce düşünüp çevirmeden, ilk cümleden itibaren doğrudan Türkçe cümle mimarisiyle kur (sahneleme girişi yok, ulaçlı ve çeşitli uzunlukta cümleler).
3. Verilmeyen somut sayıları/örnekleri uydurma; gerekiyorsa `[SOMUT VERİ: ...]` bırak.
4. İlk taslağı `tr-unslop --dosya taslak.txt --baglam <baglam> --kati` (veya `python "<SKILL_DIZINI>/tr_unslop/cli.py" ...`) ile kontrol et; `GECTI` ve `P0 == 0` olana dek düzelt (en fazla 2 tur).
5. Silme testinden geçir ve teslim et.
