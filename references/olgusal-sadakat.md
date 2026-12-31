# Korunum Kontrolü ve Olgusal Sadakat Kuralları

Metni doğallaştırmak asla bilgi uydurma gerekçesi olamaz.

## Değiştirilemez Ögeler

1. **Sayılar, yüzdeler, ölçekler, birimler ve bağlam eşleşmeleri** (`14 dakika` → `14 saat`, `5 milyon TL` → `5 milyar TL`, `A %20, B %35` → `A %35, B %20` yakalanır; `%20` ↔ `yüzde 20` eşdeğer sayılır).
2. **URL'ler, komutlar, dosya yolları, kod blokları ve satır içi kod** (birebir korunur).
3. **Doğrudan alıntılar** (`"..."`, `“...”`, `«...»`) ve atıf sahipleri.
4. **Ay, gün ve özel adlar** (`ocak` → `mart`, `Ayşe Kaya` → `Ali Demir`, `Ankara'da` → `İzmir'de`, `AWS` → `GCP`).
5. **Olumsuzluk (kutup) ve `-lI/-sIz`:** `artmadı` → `arttı`, `artmamaktadır` → `artmaktadır`, `dosya silinmemeli` → `silinmeli`, `parolanızı paylaşmayın` → `paylaşın`, `parolayı değiştirme.` → `değiştir.` (ad-fiil *"değiştirme işlemi"* hariç), `Satışlar arttı ama kâr artmadı` → `Satışlar artmadı ama kâr arttı` ve `sorunlu` → `sorunsuz` yakalanır.
6. **Kiplik ve ihtiyat:** `artırabilir` → `artırır`, `muhtemelen`, `olası`, `yaklaşık`, `görünüyor` ifadelerinin veya iki `-ebilir`den birinin silinmesi yakalanır.

## Katmanlı Doğrulama

### Katman 0 — Deterministik Korunum (Sıfır Bağımlılık)

```bash
python -m tr_unslop.validate_preservation orijinal.txt duzenlenmis.txt
```

- **Otomatik yakaladıkları:** sayı çokluğu ve yakın bağlam takası, kod/URL farkları, değişen dengeli alıntılar, düşen/eklenen ay, gün ve özel adlar, olumsuzluk sayısı ve bağlam kaymaları (cümle-sonu olumsuz emirler dahil) ve ihtiyat ifadelerinin kaybolması.
- **Sınırları:** Örtük anlamsal çelişkiler, nedensellik kaymaları veya kaynakta olmayan yeni soyut kavramların eklenmesi regex ile her zaman tespit edilemez.

### Katman 1 — İsteğe Bağlı Biçimbilim (`--bicimbilim`) ve NLI (`--nli`)

- **`tr-unslop[morph]` (`zeyrek`):** Yüzey biçimi aynı olan olumsuz emir `-mA` (`Neg+Imp`) ile ad-fiil `-mA` (`Inf2/Noun`) ayrımını bağlamsal biçimbilimle güçlendirir.
- **`tr-unslop[nli]` (`transformers` + `torch`):** SummaC-ZS (Laban vd., 2022) yaklaşımıyla yeniden yazılmış her cümleyi kaynak cümlelere karşı NLI ile tarar; çelişki ve desteksiz eklemeleri raporlar.

```bash
tr-unslop --dosya cikti.txt --karsilastir girdi.txt --bicimbilim --nli --kati
```

### Katman 2 — Atomik İddia Doğrulama (FActScore Esintili Öz-Denetim)

Min vd. (EMNLP 2023, *FActScore*) yaklaşımından esinlenerek her yeniden yazım sonunda şu adımları uygula:

1. **Atomik iddialara böl:** Düzenlenmiş metindeki her olgusal önermeyi tekil, bağımsız bir iddiaya ayır (ör. *"X aracı kurulumu kısalttı"*, *"Y sürümü Mayıs'ta çıktı"*).
2. **Kaynak cümleyle eşle:** Her atomik iddianın karşılığını orijinal metinde göster.
   - `DESTEKLENIYOR` → tut.
   - `CELISIYOR` → orijinale döndür.
   - `DESTEKSIZ` (kaynakta yok) → sil veya gerekiyorsa `[SOMUT VERİ: ...]` bırak.
3. **Kutup ve kiplik kontrolü:** Özne-nesne yönü, olumsuzluk ve ihtiyat derecesi (`-ebilir`, `muhtemelen`, `yaklaşık`) kaynakla birebir örtüşmeli.

| Atomik İddia (Yeni Metin) | Kaynak Karşılığı | Karar |
| :--- | :--- | :---: |
| *<örnek iddia 1>* | *<orijinal cümle>* | `DESTEKLENIYOR` |
| *<örnek iddia 2>* | — | `SİL / [SOMUT VERİ]` |

## Eksik Bilgi Protokolü

Klişe çoğu zaman eksik bir bilgiyi örter. Klişe kalkınca boşluk görünür hâle gelirse iki yol vardır:

- **Cümle bilgisiz de ayakta duruyorsa** kaynağın söylediği kadarını yaz ve geç.
- **Okur o bilgiyi arayacaksa** yazara soru olarak bırak: `[SOMUT VERİ: kaç kullanıcı / hangi ölçüt?]`.

Boşluğu tahminle doldurmak üçüncü bir yol değildir.
