# Korunum Kontrolü ve Olgusal Sadakat Kuralları

Metni doğallaştırmak asla bilgi uydurma gerekçesi olamaz.

## Değiştirilemez Ögeler

1. **Sayılar, yüzdeler, tarihler ve bağlam eşleşmeleri** (ör. `A %20, B %35` → `A %35, B %20` yapılamaz; tekrar eden sayılar düşürülemez).
2. **URL'ler, komutlar, dosya yolları ve kod blokları.**
3. **Doğrudan alıntılar** (`"..."`, `“...”`, `«...»`) ve atıf sahipleri.
4. **Özel adlar** (ör. `Ayşe Kaya` → `Ali Demir` yapılamaz).
5. **Olumsuzluk (kutup):** `artmadı` → `arttı`, `desteklemiyor` → `destekliyor` gibi anlamı tersine çeviren değişimler yasaktır.
6. **Kiplik ve ihtiyat:** `artırabilir` → `artırır`, `muhtemelen`, `olası`, `yaklaşık`, `görünüyor` gibi ifadelerin silinmesi hatadır.

## Deterministik Kontrolün Kapsamı ve Sınırları

```bash
python -m tr_unslop.validate_preservation orijinal.txt duzenlenmis.txt
```

- **Otomatik yakaladıkları:** sayı çokluğu ve yakın bağlam takası, URL farkları, değişen dengeli alıntılar, düşen/eklenen özel adlar, olumsuzluk sayısı değişimi ve ihtiyat ifadelerinin kaybolması.
- **Sınırları:** Örtük anlamsal çelişkiler, nedensellik kaymaları veya kaynakta olmayan yeni soyut kavramların eklenmesi otomatik olarak her zaman tespit edilemez. Kritik metinlerde insan kontrolü gerekir.

## Eksik Bilgi Protokolü

Bir AI klişesini sildiğinde yerine somut bilgi gerekiyorsa ve bu bilgi kaynakta yoksa:
- Bilgiyi **asla uydurma**.
- Ya klişeyi kaldırıp kaynakta olan kadarını sade biçimde yaz ya da köşeli yer tutucu bırak: `[SOMUT VERİ: kaç kullanıcı / hangi ölçüt?]`.
