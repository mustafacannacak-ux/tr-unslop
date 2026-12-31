---
name: tr-unslop
description: Türkçe metinde yapay duran kalıpları, çeviri kokan cümleleri ve TDK yazım hatalarını bulur; istenirse metni bilgisini değiştirmeden düzeltir. Kullanıcı Türkçe bir yazıyı doğallaştırmak, düzeltmek veya denetletmek istediğinde kullan.
license: MIT
---

# tr-unslop

Türkçe bir metni, içindeki bilgiyi değiştirmeden doğal okunur hâle getirir.

## Ne istendiğini belirle

| İstek | Yapılacak |
| :--- | :--- |
| "Onar", "düzelt", "doğallaştır" | Metnin tamamını aşağıdaki adımlarla yeniden yaz. |
| "Temizle", "az dokun" | Yalnızca sorunlu cümleleri değiştir, kalanları aynen bırak. |
| "Denetle", "raporla" | Metne dokunma, bulguları listele. |
| "Yaz" | Verilen bilgilerle sıfırdan yaz, sonra 2. ve 4. adımı kendi metnine uygula. |

## Adımlar

1. **Yazı türünü seç** ve ilgili profili oku: [blog](presets/blog-deneme.md), [sosyal medya](presets/sosyal-medya.md), [teknik](presets/teknik-dokuman.md), [kurumsal](presets/kurumsal.md), [akademik](presets/akademik-resmi.md), [edebî](presets/edebi-anlati.md). Tür belli değilse metinden çıkar, karışıksa sor.
2. **Kalıpları ara.** [Sözlükteki](references/ai-turkcesi-sozlugu.md) kalıpları metinde tek tek kontrol et. `P0` her zaman düzeltilir, `P1` çoğunlukla düzeltilir, `P2` ancak birkaçı bir aradaysa sorundur, `BILGI` o yazı türünde olağandır.
3. **Cümleleri düzelt.** [Cümle yapısı ve yazım kurallarını](references/sentaks-ve-tdk.md) uygula. Bir klişeyi başka bir klişeyle değiştirme; çoğu zaman yalın fiil yeterlidir.
4. **Bilgiyi karşılaştır.** Eski ve yeni metni yan yana koyup aşağıdaki listeyi denetle. Fark varsa eski metindekine dön.
5. **Teslim et.** Düzeltilmiş metni ver, ardından önemli değişiklikleri birkaç maddede açıkla.

## Değişmemesi gerekenler

- Sayılar, yüzdeler, birimler, tarihler, ay ve gün adları
- Kişi, kurum, yer ve ürün adları
- Bağlantılar, kod ve doğrudan alıntılar
- Olumsuzluk: "artmadı" ile "arttı" karışmasın, olumsuzluk başka özneye kaymasın
- Olasılık ve ihtiyat: "artırabilir" ile "artırır" aynı şey değildir

Kaynakta olmayan sayı, örnek, neden ya da kişisel anı ekleme. Okurun arayacağı bir bilgi eksikse yerine `[SOMUT VERİ: ne gerekiyor?]` yaz ve kullanıcıya söyle.

## Rapor biçimi

Yalnızca denetim istendiğinde her bulgu için şunları ver: metindeki ifade, düzeyi (`P0`, `P1`, `P2`), neden sorunlu olduğu ve önerin. Sorun yoksa bunu açıkça söyle, bulgu uydurma.

## Sınırlar

- Bu sürümde otomatik tarayıcı ve puan yoktur. Kontrolü sen okuyarak yaparsın; kullanıcıya sayısal bir puan verme.
- Bir metni kimin ya da neyin yazdığını tahmin etme. Bulgular yalnızca üsluba ilişkindir.
