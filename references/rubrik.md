# Türkçe Değerlendirme Rubriği (40 Puan)

8 ölçüt × 1–5 puan. **Geçer not: ≥ 32/40 (%80)**.

| # | Ölçüt | 5 Puan | 1 Puan |
| :---: | :--- | :--- | :--- |
| 1 | **Doğrudanlık** | İlk cümlede konuya girer; sahneleme ve dolgu yok | *"Günümüzde..."* açılışları, geciken ana fikir |
| 2 | **Türkçe Sözdizimi** | Doğal sola dallanma, ulaç, vurgu yuvası | İngilizce SVO iskeleti, sağa dallanan `ki` yığınları |
| 3 | **Sözcük Doğallığı** | Sade fiil ve somut adlar; AI sözlüğü temiz | `kritik rol`, `yadsınamaz`, `çığır açan`, `âdeta` |
| 4 | **Ritim (Burstiness)** | CoV ≥ 0.40; kısa ve uzun cümleler nefesli dağılır | Mekanik tekdüze cümle uzunlukları |
| 5 | **Bağlam (Register) Uyumu** | Seçili profile (`blog`, `akademik`, `teknik` vb.) tam uygun | Blogda `-mAktAdIr`, akademide sohbet dili |
| 6 | **TDK ve Noktalama** | Em-dash yok, `ve` virgülü yok, yazım hatasız | Cümle içi `—`, `, ve`, `herşey / bir çok` |
| 7 | **Olgusal Sadakat** | Sayı, URL, alıntı, kod ve kiplik %100 korunmuş | Uydurma sayı, kesinlik güçlendirme veya kayıp bilgi |
| 8 | **Kesinlik ve Öz** | Silme testini geçmeyen tek kelime kalmamış | Gereksiz tekrar, pedagojik özet kuyruğu |

---

## LAMP-TR: Tarayıcıyı Kandırma (Goodhart) Karşıtı Kör Değerlendirme

Chakrabarty vd. (CHI 2025, *Can AI writing be salvaged?*, [arXiv:2409.14509](https://arxiv.org/abs/2409.14509)) bulgularına göre otomatik LLM hakem puanları insan editör yargısıyla çok düşük korelasyon gösterebilir. Aynı şekilde `tr-unslop` puanının `0/100`'e inmesi de tek başına metnin gerçekten doğal, akıcı ve sadık olduğunu kanıtlamaz (model tarayıcıyı memnun etmek için kuru, kopuk veya eksik bilgi veren bir çıktı üretebilir).

Bu yüzden büyük kural/prompt değişikliklerinden sonra `evals/lamp_tr_degerlendir.py` raporuyla birlikte **kör (etiketsiz) insan değerlendirmesi** uygulanır:

| Eksen | Soru | 1 (Zayıf) | 5 (Mükemmel) |
| :--- | :--- | :--- | :--- |
| **Akıcılık** | Cümleler Türkçe gibi akıyor mu? | Kopuk, robotik veya kesik | Birinci sınıf insan editörü gibi akıcı |
| **Doğallık** | Yapay kalıp hissi kalktı mı? | Hâlâ çeviri/AI kokuyor | Özgün ve doğal üslup |
| **Anlam Sadakati** | Orijinaldeki her bilgi ve ihtiyat korundu mu? | Uydurma/çelişki/kayıp var | Sıfır sapma |
| **Ton Uyumu** | Bağlam (`blog`, `teknik`, `kurumsal` vb.) korundu mu? | Aşırı resmî veya aşırı gündelik | Hedef okurla tam uyumlu |

**Kabul Kuralı:** `once → sonra` çiftinde otomatik `slop_puani` düşerken **insan doğallık + akıcılık** puanı artmalı ve **anlam sadakati ≥ 4/5** kalmalıdır.
