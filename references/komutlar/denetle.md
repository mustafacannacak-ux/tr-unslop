# Komut: `denetle` (Salt Rapor)

Metne dokunmaz; yalnızca teşhis raporu üretir.

1. `tr-unslop --dosya girdi.txt --baglam <baglam> --format markdown` (veya `python "<SKILL_DIZINI>/tr_unslop/cli.py" ...`) çalıştır.
2. Tarayıcının yakalayamadığı **sentaks/çeviri kokusu** noktalarını (sağa dallanma, gereksiz zamir, kof ifade, üçlü liste eğilimi) manuel olarak ekle.
3. Her bulguyu `P0`, `P1`, `P2` veya `BILGI` olarak sınıflandır ve kaynak metni aynen koru.
