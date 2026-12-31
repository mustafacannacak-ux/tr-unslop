# Yapay Zekâ Türkçesi (AI-Slop) Sözlüğü

> Bu dosya **`tr_unslop/veri/kaliplar.json`** tek kaynağından otomatik üretilmiştir.
> Değişiklik için JSON dosyasını güncelleyip `python -m tr_unslop.sozluk_uret` çalıştırın.

## Katman 1 — Yüksek Güvenilirlikli AI İfşaları (`P0`)

| Kural Kimliği | Varsayılan | Akademik | Örnek Kalıp | Öneri |
| :--- | :---: | :---: | :--- | :--- |
| `tr_gunumuz_hizla` | `P0` | `P0` | `Günümüzün hızla değişen dünyasında` | Bu girişi silip doğrudan asıl konuya veya somut bir gözleme gir. |
| `tr_sohbet_artigi` | `P0` | `P0` | `Harika bir soru! Elbette yardımcı olabilirim` | Sohbet girişini tamamen silip doğrudan içeriğe geç. |
| `tr_hadi_gelin` | `P0` | `P0` | `Hadi gelin birlikte keşfedelim!` | Girişi silip doğrudan konuya başla. |
| `tr_ister_yeni_baslayan` | `P0` | `P0` | `İster yeni başlayan olun, ister deneyimli olun` | Okur grubunu doğrudan ve sade biçimde belirt. |
| `tr_kritik_rol` | `P0` | `P1` | `kritik bir rol oynuyor / üstleniyor / role sahip` | Doğrudan ne yaptığını veya hangi sonucu ürettiğini söyle. |
| `tr_yadsinamaz` | `P0` | `P2` | `yadsınamaz` | Kaldır ya da doğrudan somut kanıtla destekle. |
| `tr_genis_yelpaze` | `P0` | `P2` | `geniş bir yelpaze` | Soyut yelpaze yerine gerçek örnekleri say. |
| `tr_kusursuz_sekilde` | `P0` | `P0` | `kusursuz bir şekilde` | Zarfı sil; varsa hız, hata oranı veya adım sayısındaki düşüşü yaz. |
| `tr_cigir_acan` | `P0` | `P0` | `çığır açan` | Yeniliğin ne olduğunu yalın ve ölçülü anlat. |
| `tr_oyun_degistirici` | `P0` | `P0` | `oyun değiştirici` | Somut etkiyi veya öncesi/sonrası farkı yaz. |
| `tr_dijital_yolculuk` | `P0` | `P0` | `dijital dönüşüm yolculuğu` | Hangi sistemin veya sürecin yenilendiğini somut olarak yaz. |
| `tr_ilham_yolculuk` | `P0` | `P0` | `ilham verici bir yolculuk` | Yaşanan gerçek süreci veya olayı anlat. |
| `tr_buyuk_heyecanla` | `P0` | `P0` | `büyük bir heyecanla duyuruyoruz` | Dolguyu sil, ilk cümlede doğrudan haberi ver. |
| `tr_isik_tut` | `P0` | `BILGI` | `ışık tutuyor / tutacağını` | 'Açıklıyor', 'gösteriyor' veya 'anlatıyor' gibi doğrudan fiil kullan. |
| `tr_kapsamli_ele_al` | `P0` | `P2` | `kapsamlı bir şekilde ele al` | Hangi konuları kapsadığını kısaca söyle. |
| `tr_buyuk_onem_arz` | `P0` | `BILGI` | `büyük bir öneme sahiptir / önem taşıyor` | Neyin neden önemli olduğunu tek bir yalın cümleyle belirt. |

## Katman 2 — Bürokratik ve Çeviri Bağlaçları (Akademikte `BILGI`)

| Kural Kimliği | Varsayılan | Akademik | Örnek Kalıp | Öneri |
| :--- | :---: | :---: | :--- | :--- |
| `tr_unutmamak_gerekir` | `P1` | `BILGI` | `unutmamak gerekir ki` | Girişi atıp asıl yargıyı doğrudan yaz. |
| `tr_iste_bu_noktada` | `P1` | `P1` | `işte tam da bu noktada` | Köprüyü silip bir sonraki fikri doğrudan kur. |
| `tr_goz_onunde_bulundur` | `P1` | `BILGI` | `göz önünde bulundurulduğunda` | Doğal Türkçe kur: '... dikkate alınca' veya ulaçlı kısa yan cümle. |
| `tr_gelecege_sekil` | `P1` | `P1` | `geleceğe şekil vermek` | Bugün değişen somut şeyi yaz. |
| `tr_bu_baglamda` | `P1` | `BILGI` | `bu bağlamda` | Bağlacı sil ya da yeni paragrafla doğal akış kur. |
| `tr_soz_konusu` | `P1` | `BILGI` | `söz konusu` | Yerine 'bu' veya doğrudan adı kullan. |
| `tr_ote_yandan` | `P1` | `BILGI` | `öte yandan` | 'Ama', 'buna karşılık' veya doğrudan yeni cümle dene. |
| `tr_bununla_birlikte` | `P1` | `BILGI` | `bununla birlikte` | 'Ama', 'yine de' veya sade nokta ile böl. |
| `tr_sonuc_olarak` | `P1` | `BILGI` | `sonuç olarak` | Kapanış etiketini sil, yargıyı doğrudan söyle. |
| `tr_ozetle` | `P2` | `BILGI` | `özetle,` | Doğrudan ana mesajla bitir. |

## Katman 3 — Yumuşak / Kümeleme Duyarlı Kalıplar ve Plaza İfadeleri

| Kural Kimliği | Varsayılan | Akademik | Örnek Kalıp | Öneri |
| :--- | :---: | :---: | :--- | :--- |
| `tr_adeta` | `P2` | `P2` | `âdeta / adeta` | Yalnızca gerçekten gerekiyorsa tut; aksi hâlde sil. |
| `tr_derinlemesine` | `P2` | `P2` | `derinlemesine` | Gerekmiyorsa sil veya hangi alt başlıklara bakıldığını yaz. |
| `tr_donum_noktasi` | `P2` | `P2` | `dönüm noktası / noktalarından` | Tarih veya somut değişimle neyin farklılaştığını yaz. |
| `tr_donusturucu` | `P2` | `P2` | `dönüştürücü` | Neyi nasıl değiştirdiğini eylem fiiliyle anlat. |
| `tr_gururla_paylas` | `P1` | `P1` | `gururla paylaşıyoruz` | Başarıyı doğrudan anlat; eylem kendi değerini taşısın. |
| `tr_fark_yaratmaya` | `P1` | `P1` | `fark yaratmaya devam` | Somut bir sonuç veya çağrıyla bitir. |
| `tr_bir_adim_one` | `P1` | `P1` | `bir adım öne çık / geç` | Somut avantajı veya özelliği yaz. |
| `tr_sinirlari_zorla` | `P1` | `P1` | `sınırları zorluyoruz` | Çözülen gerçek zorluğu anlat. |
| `tr_harika_deneyim` | `P2` | `P2` | `harika bir deneyim / benzersiz fırsat` | Neyin özel olduğunu tek bir somut ayrıntıyla göster. |
| `tr_cok_yonlu` | `P2` | `BILGI` | `çok yönlü yaklaşım / dinamik süreç` | Kullanılan gerçek yöntem veya adımları yaz. |
| `tr_son_derece_kritik` | `P2` | `P2` | `son derece kritik / oldukça önemlidir` | Önem derecesini sıfatla değil sonuçla göster. |
| `tr_katki_sunmak` | `P2` | `P2` | `katkı sunmak / sunacağız` | 'Katkıda bulunmak' veya doğrudan eylem fiili kullan. |
| `tr_bastan_uca` | `P2` | `P2` | `baştan uca optimize ederek` | Hangi adımların değiştiğini yaz. |
| `tr_bu_yolculukta` | `P2` | `P2` | `bu yolculukta bize güvenen` | Gerçekte ne yapıldığını söyle: 'bu projede', 'beş yıldır'. |
| `tr_vazgecilmez_parca` | `P2` | `P2` | `vazgeçilmez bir parçası` | Olmayınca neyin aksadığını yaz. |
| `tr_yeni_ufuklar` | `P2` | `P2` | `yeni ufuklar açtı` | Neyin mümkün olduğunu doğrudan söyle. |
