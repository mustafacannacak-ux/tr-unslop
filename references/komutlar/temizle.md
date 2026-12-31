# Komut: `temizle` (Cerrahi Minimal-Diff)

İyi yazılmış insan taslaklarında yazarın sesini bozmadan yalnızca kusurlu aralıklara müdahale etmek içindir.

1. `tr-unslop --dosya girdi.txt --baglam <baglam> --format json` (veya `python "<SKILL_DIZINI>/tr_unslop/cli.py" ...`) çalıştır.
2. Yalnızca **doğrulanmış bulguları** (`konumlar` içindeki `satir`/`sutun` bilgisiyle) içeren en küçük cümle/ifade aralığını düzenle.
3. Bulgusu olmayan tüm cümleleri **harfiyen (bayt-bayt)** koru.
4. `python -m tr_unslop.validate_preservation` (veya `--karsilastir girdi.txt`) ile sayı/bağlam, URL, alıntı, özel ad, olumsuzluk kutbu ve kiplik korunumunu doğrula.
5. Çıktı olarak: önerilen küçük değişiklik listesi (önce → sonra + neden) ve temizlenmiş metni sun.
