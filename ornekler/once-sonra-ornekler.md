# Öncesi / Sonrası Türkçe Örnekler

Tüm 6 yazım bağlamı (`blog`, `sosyal-medya`, `teknik`, `kurumsal`, `akademik`, `edebi`) için gerçek `tr-unslop` v0.2.0 çıktıları ve `tr_unslop.validate_preservation` sonuçları. Her çıktı yalnızca kaynak metindeki bilgileri kullanır; kaynakta olmayan hiçbir kavram, örnek veya ölçüm eklenmez.

## Özet Tablo

| Bağlam | Önce Puan (Derece) | Önce `P0/P1/P2` | Sonra Puan (Derece) | Sonra `P0/P1/P2` | Korunum Kontrolü |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `blog` | **100** (`YUKSEK_SLOP`) | `7/4/3` | **0** (`GECTI`) | `0/0/0` | `GECTI` |
| `sosyal-medya` | **100** (`YUKSEK_SLOP`) | `6/4/1` | **0** (`GECTI`) | `0/0/0` | `GECTI` |
| `teknik` | **56** (`YUKSEK_SLOP`) | `2/2/1` | **0** (`GECTI`) | `0/0/0` | `GECTI` |
| `kurumsal` | **76** (`YUKSEK_SLOP`) | `4/2/1` | **0** (`GECTI`) | `0/0/0` | `GECTI` |
| `akademik` | **22** (`DUZELTME_ONERILIR`) | `1/0/2` | **0** (`GECTI`) | `0/0/0` | `GECTI` |
| `edebi` | **48** (`YUKSEK_SLOP`) | `2/1/3` | **0** (`GECTI`) | `0/0/0` | `GECTI` |

---

## 1. Blog / Deneme (`blog`)

**Girdi** (`ornekler/ornek-girdiler/blog_ai_taslak.txt` — `100/100 YUKSEK_SLOP`):
> Günümüzün hızla değişen dünyasında üretken yapay zekâ, içerik üretiminde kritik bir rol oynamaktadır!
>
> Bu araçlar sadece hız sağlamakla kalmıyor, aynı zamanda yaratıcılık konusunda da geniş bir yelpaze sunarak âdeta bir dönüm noktası oluşturuyor. Öte yandan, bu bağlamda derinlemesine düşünüldüğünde kalitenin korunması büyük önem taşımaktadır — unutmamak gerekir ki herşey doğru kullanımla başlar, ve sonuç olarak fark yaratan içerikler ortaya çıkar.

**Çıktı** (`0/100 GECTI`, korunum `GECTI`):
> Üretken yapay zekâ içerik üretimini hızlandırıyor ve yaratıcılık tarafında farklı seçenekler sunuyor.
>
> Yine de kaliteyi korumak önemli. Doğru kullanıldığında iyi içerikler üretmeye yardımcı olur.

**Neler Değişti?**
- Yalnızca kaynaktaki bilgiler (*üretken yapay zekâ, hız, yaratıcılık seçenekleri, kaliteyi koruma, doğru kullanım*) tutuldu; kaynakta olmayan hiçbir kavram eklenmedi.
- Sahneleme açılışı, AI kalıpları (`kritik bir rol oynamaktadır`, `geniş bir yelpaze`, `âdeta`, `dönüm noktası`, `derinlemesine`, `büyük önem taşımaktadır`, `unutmamak gerekir ki`, `bu bağlamda`, `öte yandan`, `sonuç olarak`), `-mAktAdIr` ekleri ve TDK hataları (`—`, `herşey`, `, ve`) temizlendi.

---

## 2. Sosyal Medya (`sosyal-medya`)

**Girdi** (`100/100 YUKSEK_SLOP`):
> 𝐁ü𝐲ü𝐤 𝐛𝐢𝐫 𝐡𝐞𝐲𝐞𝐜𝐚𝐧𝐥𝐚 𝐝𝐮𝐲𝐮𝐫𝐮𝐲𝐨𝐫𝐮𝐳! Günümüzün hızla değişen yazılım dünyasında açık kaynak araçlar kritik bir rol oynamaktadır!
>
> Yeni kütüphanemiz sadece hızlı değil, aynı zamanda kusursuz bir şekilde çalışıyor.
>
> - **Kurulum:** Tek komut.
> - **Destek:** Geniş topluluk.
> - **Sonuç:** Oyun değiştirici deneyim.
>
> Bir çok geliştiriciye ışık tutacağına inanıyoruz! #Python #AcikKaynak #Yazilim #Gelistirici #Kod #Teknoloji

**Çıktı** (`0/100 GECTI`, korunum `GECTI`):
> Yeni kütüphanemizi açık kaynak olarak yayımladık.
>
> Tek komutla kuruluyor, hızlı çalışıyor ve topluluk desteğiyle gelişiyor. [SOMUT VERİ: temel kullanım örneği veya bağlantı]
>
> #Python #AcikKaynak #Yazilim

**Neler Değişti?**
- Kaynakta olmayan depo, issue veya ek araç ayrıntıları uydurulmadı; eksik bilgi `[SOMUT VERİ: temel kullanım örneği veya bağlantı]` olarak bırakıldı.
- Unicode kalın font düz UTF-8 metne çevrildi; `büyük bir heyecanla`, `günümüzün hızla değişen`, `kritik bir rol`, `sadece... değil aynı zamanda`, `kusursuz bir şekilde`, `oyun değiştirici`, `ışık tutacağına`, kalın etiketli madde listesi ve `bir çok` temizlendi.

---

## 3. Teknik Doküman (`teknik`)

**Girdi** (`ornekler/ornek-girdiler/teknik_ai_taslak.txt` — `56/100 YUKSEK_SLOP`):
> Bu dokümanda önbellekleme mimarisi kapsamlı bir şekilde ele alınmaktadır.
>
> Veritabanı yükünün azaltılması için uç noktadan gelen isteklerin kusursuz bir şekilde yönlendirilmesinin sağlanması gerekmektedir. Bu çalışma ekibimiz tarafından gerçekleştirilmiştir ve gecikme süresini %38 oranında düşürebilir.
>
> - **Hız:** Yanıt süreleri düşmektedir.
> - **Güvenilirlik:** Hata oranları azalmaktadır.
> - **Ölçeklenebilirlik:** Trafik artışına uyum sağlamaktadır.
>
> ```python
> cache.set("kullanici:42", veri, ttl=300)
> ```

**Çıktı** (`0/100 GECTI`, korunum `GECTI` — `%38`, `-ebilir` kipliği ve kod bloğu korundu):
> Bu bölümde cache mimarisi yer alır.
>
> Veritabanı yükünü azaltmak için endpoint'ten gelen istekleri cache üzerinden yönlendirmeli. Bu çalışmayı ekibimiz yaptı; gecikme süresini %38 düşürebilir.
>
> - **Hız:** Yanıt süreleri düşer.
> - **Güvenilirlik:** Hata oranları azalır.
> - **Ölçeklenebilirlik:** Trafik artışına uyum sağlar.
>
> ```python
> cache.set("kullanici:42", veri, ttl=300)
> ```

**Neler Değişti?**
- Kaynakta olmayan *"ölçümlere göre"* gibi ek ifadeler konulmadı; `%38`, `-ebilir` kipliği, teknik kalın madde listesi ve kod bloğu korundu.
- `kapsamlı bir şekilde ele alınmaktadır`, `kusursuz bir şekilde`, `sağlanması gerekmektedir`, `tarafından gerçekleştirilmiştir` ve `-mAktAdIr` ekleri düzeltildi.

---

## 4. Kurumsal İletişim (`kurumsal`)

**Girdi** (`ornekler/ornek-girdiler/kurumsal_ai_taslak.txt` — `76/100 YUKSEK_SLOP`):
> Büyük bir heyecanla duyuruyoruz ki dijital dönüşüm yolculuğumuzda çığır açan bir adım attık!
>
> Müşteri destek hattımızda yapılan güncelleme sadece bekleme süresini kısaltmıyor, aynı zamanda ekiplere ilham verici bir yolculuk sunuyor. İnceleme süreci destek ekibimiz tarafından gerçekleştirilmiştir ve ortalama yanıt süresi 14 dakikadan 6 dakikaya inmiştir. Detaylar için: https://ornek.com/duyuru
>
> Geleceğe şekil vermeye ve katkı sunmaya devam ediyoruz!

**Çıktı** (`0/100 GECTI`, korunum `GECTI` — `14`, `6` ve URL birebir korundu):
> Müşteri destek hattımızda yaptığımız güncelleme bekleme sürelerini kısalttı.
>
> Destek ekibi talep yönlendirme akışını yeniledi. Ortalama yanıt süresi 14 dakikadan 6 dakikaya indi. Ayrıntılar: https://ornek.com/duyuru

---

## 5. Akademik / Resmî (`akademik`)

**Girdi** (`22/100 DUZELTME_ONERILIR` — `söz konusu`, `bu bağlamda`, `sonuç olarak` ve `-mAktAdIr` akademik bağlamda `BILGI` olarak korundu):
> Bu çalışmada üniversite öğrencilerinin yapay zekâ destekli yazım araçlarını kullanım alışkanlıkları incelenmektedir. Söz konusu araçların yadsınamaz bir etkisi olduğu görülmüştür. Araştırma bulguları sadece hız artışına değil, aynı zamanda üslup tekdüzeleşmesine de işaret etmektedir. Bu bağlamda, 120 katılımcıyla elde edilen veriler değerlendirilmektedir. Sonuç olarak, ders içi rehberlik mekanizmalarının geliştirilmesi önerilmektedir.

**Çıktı** (`0/100 GECTI`, korunum `GECTI` — `120` korundu, akademik ton bozulmadı):
> Bu çalışmada üniversite öğrencilerinin yapay zekâ destekli yazım araçlarını kullanım alışkanlıkları incelenmektedir. Söz konusu araçların belirgin bir etkisi olduğu görülmüştür. Araştırma bulguları hız artışının yanı sıra üslup tekdüzeleşmesine de işaret etmektedir. Bu bağlamda, 120 katılımcıdan elde edilen veriler değerlendirilmiştir. Sonuç olarak, ders içi rehberlik mekanizmalarının geliştirilmesi önerilmektedir.

---

## 6. Edebî / Anlatı (`edebi`)

**Girdi** (`48/100 YUKSEK_SLOP`):
> Günümüzün hızla değişen şehir hayatında sabah vapuru büyük önem taşımaktadır. Rüzgâr sadece yüzümüze çarpmıyor, aynı zamanda içimizdeki yorgunluğu da silip götürüyordu — martılar ise herşeyden habersizce dönüp duruyordu, ve sonuç olarak güne yeniden başlamak kolaylaşıyordu.

**Çıktı** (`0/100 GECTI`, korunum `GECTI`):
> Şehirde sabah vapurunun yeri ayrıydı. Rüzgâr yüzümüze çarpıp içimizdeki yorgunluğu siliyordu. Martılar her şeyden habersizce dönüp dururken güne yeniden başlamak kolaylaşıyordu.

**Neler Değişti?**
- Yalnızca kaynaktaki imgeler (*şehir, sabah vapuru, rüzgâr, yüz, yorgunluk, martılar, güne yeniden başlamak*) korundu; hiçbir yeni nesne veya sahne eklenmedi.
- `günümüzün hızla değişen`, `büyük önem taşımaktadır`, negatif paralellik, `—`, `herşey`, `, ve` ve `sonuç olarak` temizlendi.
