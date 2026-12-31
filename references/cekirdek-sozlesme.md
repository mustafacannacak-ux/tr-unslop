# Çekirdek Düzenleme Sözleşmesi

`tr-unslop` ile yapılan her `onar`, `temizle`, `denetle` ve `yaz` işlemi bu sözleşmeye bağlıdır.

## 1. Bulgular

- Önce metnin tamamını (başlık, gövde, kapanış) oku.
- Sorunlu olan **en küçük aralığı** işaretle; neyi gizlediğini, şişirdiğini, tekrarladığını veya hangi TDK/bağlam kuralını ihlal ettiğini açıkça belirt.
- `tr-unslop` (veya `python "<SKILL_DIZINI>/tr_unslop/cli.py"`) çıktısındaki her bulguyu körü körüne silme: doğrudan alıntıları, teknik/literal kullanımları, ölçülmüş iddiaları ve bağlama doğal ifadeleri koru.

## 2. Yeniden Yazım Kuralları

- **Yalnızca doğrulanmış kusurlara dokun.** `temizle` modunda kusursuz cümleleri **harfiyen (bayt-bayt)** olduğu gibi bırak.
- Bulgu yoksa metni değiştirmeden aynen döndür.
- **Sayı, tarih, özel ad, URL, kod bloğu, doğrudan alıntı, kaynak/atıf, olumsuzluk kutbu ve kiplik (`-ebilir`, `muhtemelen`, `olası`, `yaklaşık`, `görünüyor`)** kesinlikle korunur.
- Klişeyi silince yerine somut veri gerekiyorsa ve kaynakta yoksa veri uydurma; ya yalın söyle ya da `[SOMUT VERİ: ...]` yer tutucusu bırak.
- İkame kelime tiki geliştirme: *"kritik bir rol oynuyor"* silinirken yerine otomatik olarak *"hayati önem taşıyor"* yazma; çoğu zaman doğrudan fiil en temiz çözümdür.

## 3. Zorunlu Doğrulama (Tier-0)

Her yeniden yazım sonrası mutlaka çalıştır:

```bash
# Paket kuruluysa:
tr-unslop --dosya duzenlenmis.txt --baglam <baglam> --karsilastir orijinal.txt --kati

# Kurulmamışsa:
python "<SKILL_DIZINI>/tr_unslop/cli.py" --dosya duzenlenmis.txt --baglam <baglam> --karsilastir orijinal.txt --kati
```

Çıkış kodu `1` dönerse (`slop_puani > 20`, `P0 > 0` veya `korunum.durum != "GECTI"`) bulguları düzeltip tekrar doğrula.

> **Önemli sınır:** `korunum.durum == "GECTI"` anlamın tamamen korunduğunu garanti etmez. Tier-0 geçişinden sonra orijinal ve yeni metindeki her iddiayı tek tek karşılaştırıp yeni olay/nesne/nedensellik eklenmediğini ayrıca doğrula.
