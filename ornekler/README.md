# Örnekler

Bu klasördeki metinler `tr-unslop`'un farklı yazım bağlamlarında nasıl çalıştığını göstermek için hazırlanmıştır.

## Hızlı Deneme Komutları

```bash
# Paket kuruluysa:
tr-unslop --dosya ornekler/ornek-girdiler/blog_ai_taslak.txt --baglam blog
tr-unslop --dosya ornekler/ornek-girdiler/teknik_ai_taslak.txt --baglam teknik --format json
tr-unslop --dosya ornekler/ornek-girdiler/kurumsal_ai_taslak.txt --baglam kurumsal

# Paket kurulu değilse (depo kökünden):
python -m tr_unslop --dosya ornekler/ornek-girdiler/blog_ai_taslak.txt --baglam blog
```

Tüm 6 bağlam (`blog`, `sosyal-medya`, `teknik`, `kurumsal`, `akademik`, `edebi`) için ölçülmüş öncesi/sonrası çiftleri: [once-sonra-ornekler.md](once-sonra-ornekler.md).
