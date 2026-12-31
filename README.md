# tr-unslop

**Türkçe metninizin nerede "yapay zekâ yazmış gibi" durduğunu gösterir.**

Klişeleri, çeviri kokan cümleleri ve yazım hatalarını bulur, metne 0 ile 100 arasında bir puan verir. Claude Code veya Cursor gibi bir yapay zekâ aracıyla kullanırsanız metni düzelttirir, ardından sayıların, isimlerin ve olumsuzlukların değişip değişmediğini kontrol eder.

Ücretsiz ve açık kaynaklıdır. Komut satırı aracı tamamen bilgisayarınızda çalışır. Bir yapay zekâ aracıyla kullandığınızda ise metniniz o aracın hizmetine gider.

## Örnek

**Önce** (100/100):

> Günümüzün hızla değişen dünyasında üretken yapay zekâ, içerik üretiminde kritik bir rol oynamaktadır!
>
> Bu araçlar sadece hız sağlamakla kalmıyor, aynı zamanda yaratıcılık konusunda da geniş bir yelpaze sunarak âdeta bir dönüm noktası oluşturuyor. Öte yandan, bu bağlamda derinlemesine düşünüldüğünde kalitenin korunması büyük önem taşımaktadır — unutmamak gerekir ki herşey doğru kullanımla başlar, ve sonuç olarak fark yaratan içerikler ortaya çıkar.

**Sonra** (0/100):

> Üretken yapay zekâ içerik üretimini hızlandırıyor ve yaratıcılık tarafında farklı seçenekler sunuyor.
>
> Yine de kaliteyi korumak önemli. Doğru kullanıldığında iyi içerikler üretmeye yardımcı olur.

Düşük puan daha iyidir. Sosyal medya, teknik doküman, kurumsal, akademik ve edebî metin örnekleri için [örnekler sayfasına](https://github.com/mustafacannacak-ux/tr-unslop/blob/main/ornekler/once-sonra-ornekler.md) bakabilirsiniz.

## Nasıl kullanılır?

### Metni düzelttirmek için: Claude Code

Claude Code içinde şu komutu yazın:

```text
/plugin install tr-unslop --marketplace mustafacannacak-ux/tr-unslop
```

Eski sürümlerde bunu iki adımda yapın:

```text
/plugin marketplace add mustafacannacak-ux/tr-unslop
/plugin install tr-unslop@tr-unslop
```

Claude'un eklenti dizininde de `tr-unslop` adıyla bulunur. Dizindeki sürüm yalnızca yönergelerden oluşur: metni Claude okuyarak denetler, puan vermez. Yukarıdaki komut ise tarayıcıyı da içeren tam sürümü kurar.

Sonra Claude'a normal bir cümleyle söyleyin:

> Bu blog yazısını tr-unslop ile onar.

Yeniden yazmadan yalnızca rapor almak isterseniz "tr-unslop ile denetle" deyin. Cursor, Codex ve Antigravity gibi `SKILL.md` destekleyen diğer araçlarda depoyu `git clone` ile o aracın skill klasörüne indirin.

### Yalnızca puan ve rapor için: komut satırı

Python 3.10 veya üstü gerekir.

```bash
pip install tr-unslop
```

```bash
tr-unslop --dosya yazi.txt --baglam blog
```

Bu komut metni değiştirmez. Sorunlu yerleri satır numarası ve öneriyle listeler. Düzeltilmiş metni ilk hâliyle karşılaştırmak için:

```bash
tr-unslop --dosya yeni.txt --baglam blog --karsilastir eski.txt
```

## Yazı türünü belirtin

Bir akademik makalede doğal duran ifade, sosyal medyada yapay kaçar. Örneğin "yapılmaktadır" akademik metinde puan düşürmez, blogda uyarı alır. Bu yüzden `--baglam` ile yazı türünü seçin:

`blog` · `sosyal-medya` · `teknik` · `kurumsal` · `akademik` · `edebi`

Belirtmezseniz `genel` kullanılır.

## Ne yapmaz?

- **Yapay zekâ dedektörü değildir.** Yazarı tahmin etmez, yapay duran kalıpları gösterir. Birini suçlamak veya not vermek için kullanmayın.
- **Kısa ve sade yapay zekâ metinlerini kaçırır.** Klişe yoksa bulacak bir şey de yoktur.
- **Anlamın korunduğunu garanti etmez.** Kontrol sayı, isim ve olumsuzluk gibi somut değişiklikleri yakalar. Son okumayı siz yapın.

## Ne kadar güvenilir?

| Denenen metin | Sonuç |
| :--- | :--- |
| 34 gerçek insan metni (Vikipedi ve akademik özetler) | 1 yanlış alarm |
| 24 yapay zekâ metni | 11'i yakalandı |

Araç, insan metnine haksız uyarı vermemeyi öncelik alır. Kalıplardan biri bu metinlere bakılarak eklendiği için ikinci satır tam bağımsız bir test değildir. Ayrıntılar [geliştirici rehberinde](https://github.com/mustafacannacak-ux/tr-unslop/blob/main/docs/GELISTIRME.md).

## Daha fazlası

- [Nasıl çalışır?](https://github.com/mustafacannacak-ux/tr-unslop/blob/main/docs/NASIL-CALISIR.md) Tarama, puanlama ve anlam kontrolü
- [Komutlar ve Python API](https://github.com/mustafacannacak-ux/tr-unslop/blob/main/docs/API-REFERANSI.md) Tüm seçenekler, CI ve pre-commit kullanımı
- [Geliştirici rehberi](https://github.com/mustafacannacak-ux/tr-unslop/blob/main/docs/GELISTIRME.md) Klasör yapısı, testler ve yayın adımları
- [Kaynaklar](https://github.com/mustafacannacak-ux/tr-unslop/blob/main/docs/REFERANSLAR.md) Dayandığı bilimsel çalışmalar

## Katkıda bulunun

Yapay zekâ metinlerinde sık gördüğünüz bir kalıp mı var? [Yeni kalıp önerin](https://github.com/mustafacannacak-ux/tr-unslop/issues/new?template=yeni-ai-kalibi.yml).

## Teşekkür

Bu proje iki açık kaynak çalışmanın üzerine kuruldu:

- [yucezerey/turkish-anti-ai-skill](https://github.com/yucezerey/turkish-anti-ai-skill) (Yüce Zerey, MIT): Türkçe cümle yapısı ve TDK yazım kuralları, yazı türüne göre ayar yaklaşımı ve bazı tarama kuralları bu projeden uyarlandı.
- [theclaymethod/unslop](https://github.com/theclaymethod/unslop) (MIT): tarayıcı ile yeniden yazımı ayırma, alıntılara dokunmama ve anlam koruma denetimi fikirleri bu projeden geldi.

Lisans bildirimleri [THIRD_PARTY_NOTICES.md](https://github.com/mustafacannacak-ux/tr-unslop/blob/main/THIRD_PARTY_NOTICES.md) dosyasında.

## Lisans

Kod [MIT](https://github.com/mustafacannacak-ux/tr-unslop/blob/main/LICENSE) lisanslıdır. `evals/kor_derlem.json` içindeki Türkçe Vikipedi metinleri [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.tr) kapsamındadır; her kaydın kaynak bağlantısı dosyada yer alır.
