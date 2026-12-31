# Yapay Zekâ Türkçesi (AI-Slop) Sözlüğü

LLM'lerin İngilizce ağırlıklı eğitim verisi nedeniyle Türkçede tekrarladığı kalıplar üç katmanda sınıflandırılır.

## Katman 1 — Kesin AI İfşaları (`P0`)

| Kalıp | Neden Sorunlu | Doğal Türkçe Alternatif |
| :--- | :--- | :--- |
| `Günümüzün hızla değişen dünyasında...` | Boş sahneleme girişi | Cümleyi silip asıl konuya gir. |
| `Kritik / hayati / kilit bir rol oynar` | `plays a critical role` çevirisi | Doğrudan ne yaptığını yaz. |
| `Yadsınamaz` | LLM'lerin aşırı kullandığı şişirme sıfat | Sil ya da somut veriyle göster. |
| `Âdeta` / `adeta` | Edebî olmayan metinde yapay abartı | Sil veya yalın anlat. |
| `Derinlemesine` | Tier-1 AI zarfı | Hangi alt konulara bakıldığını say. |
| `Geniş bir yelpaze` | Soyut AI dolgusu | Gerçek örnekleri doğrudan yaz. |
| `Dönüm noktası` | Şişirilmiş önem kalıbı | Tarih veya somut değişikliği belirt. |
| `Kusursuz bir şekilde` | `seamlessly` çevirisi | Zarfı sil; varsa ölçülebilir hız/kalite verisini ekle. |
| `Çığır açan` / `oyun değiştirici` / `dönüştürücü` | Abartılı sıfat / çeviri klişesi | Öncesi-sonrası farkı somutlaştır. |
| `Dijital dönüşüm yolculuğu` / `ilham verici yolculuk` | Plaza + AI klişesi | Hangi sistemin veya sürecin yenilendiğini yaz. |
| `Büyük bir heyecanla duyuruyoruz` | Jenerik açılış | Doğrudan haberi söyle. |
| `Işık tutuyor` | `shed light on` çevirisi | `açıklıyor`, `gösteriyor`, `anlatıyor`. |
| `Kapsamlı bir şekilde ele al` / `kapsamlı rehber` | `comprehensive` çevirisi | Kapsanan gerçek başlıkları belirt. |
| `Büyük önem arz etmekte / taşımaktadır` | Şişirilmiş önem kalıbı | Neden önemli olduğunu tek cümleyle söyle. |

## Katman 2 — Bürokratik ve Çeviri Bağlaçları

`akademik` bağlamda olağan (`BILGI`), diğer bağlamlarda `P1`/`P2` uyarı verir:

- `Bu bağlamda` → sil veya yeni paragrafa geç.
- `Söz konusu` → `bu` veya doğrudan ad.
- `Öte yandan` / `bununla birlikte` → `ama`, `buna karşılık` veya kısa cümle.
- `Sonuç olarak` / `özetle` → özet etiketini sil, yargıyı doğrudan kur.
- `Göz önünde bulundurulduğunda` → `... dikkate alınca`.
- `Unutmamak gerekir ki` / `şunu da belirtmek gerekir ki` → girişi sil.
- `İşte tam da bu noktada` → köprüyü sil.

## Katman 3 — Plaza ve Dolgu İfadeleri

- `Gururla paylaşıyoruz` → başarıyı doğrudan anlat.
- `Fark yaratmaya devam ediyoruz` / `geleceğe şekil vermek` / `sınırları zorlamak` / `bir adım öne çık` → somut sonucu yaz.
- `Harika bir deneyim` / `benzersiz fırsat` → özel kılan ayrıntıyı ver.
- `Son derece kritik` / `oldukça önemlidir` → sıfatı sil, etkiyi göster.
- `Katkı sunmak` → TDK yerleşik deyimi **`katkıda bulunmak`**.
