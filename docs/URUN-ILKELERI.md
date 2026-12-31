# Ürün İlkeleri (`tr-unslop`)

Bu belge `tr-unslop`'un neden ve nasıl tasarlandığını açıklar.

## Kimlik

`tr-unslop`, Türkçe yazıda yapay duran kalıpları, çeviri kokusunu ve TDK hatalarını bulan, düzeltmeyi yapan ajanı da denetleyen açık kaynak bir **Agent Skill + sıfır bağımlılıklı Python tarayıcı** paketidir. Sunucu, veritabanı veya harici API gerektirmez; herhangi bir ajanın ya da geliştiricinin terminalinde doğrudan çalışır.

## İki Kanatlı Denge (%70 Temizlik / %30 Yeniden Kurulum)

- **Sol kanat (deterministik temizlik):** `tr_unslop/` altındaki Python tarayıcıları ucuz, hızlı, tekrarlanabilir ve CI dostudur. Kalıp, yapı/TDK, ritim ve deterministik korunum kontrollerini nesnel kurallarla ölçer.
- **Sağ kanat (editoryal yeniden kurulum):** Dil modeli, `presets/` ve `references/` rehberlerini okuyarak cümle kuruluşu, eylemlerin bağlanması ve vurgu gibi deterministik kurallarla tek başına çözülemeyen katmanlarını onarır.
- Sağ kanat her zaman sol kanadın denetimi altındadır: yeniden yazım sonucunda yeni bir AI-slop kalıbı girmesi veya olgu kaybı oluşması başarısızlık sayılır.

## Anayasal Değerlendirme (Eval) İlkesi

Depoya eklenen her yeni kural, `evals/` altında hem yakalanması gereken bir pozitif örnekle hem de temiz insan Türkçesini bozmadığını kanıtlayan negatif örneklerle sınanır. Temiz akademik, edebî, teknik veya günlük metinlere yanlış pozitif üreten kurallar kabul edilmez.

## Sınırlar

- **Yalnızca Türkçe odaklıdır** (yerleşik İngilizce teknik terimler Türkçe fonetiğe göre ek alarak korunur).
- **Kişisel zevk hakemi değildir:** Yalnızca AI-slop, çeviri kokusu, belirgin yapısal monotonluk ve TDK hatalarını hedefler.
- **Olgusal uydurma kesinlikle yasaktır:** Akıcılık uğruna kaynakta olmayan veri, örnek veya kesinlik derecesi eklenemez.
