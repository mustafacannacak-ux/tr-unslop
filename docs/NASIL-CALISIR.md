# tr-unslop Nasıl Çalışır?

Bu rehber `tr-unslop` (`v0.6.1`) paketinin metni hangi katmanlardan geçirdiğini, puanlamayı nasıl hesapladığını, olgusal korunumu nasıl denetlediğini ve gerçek 2022 öncesi Türkçe metinlerde nasıl performans gösterdiğini açıklar.

---

## 1. İki Katmanlı Hibrit Mimari

`tr-unslop`, deterministik kural/metrik taramasını editoryal yeniden kurulumdan bilinçli olarak ayırır. Tarayıcılar metni değiştirmez; yalnızca somut bulgu, konum ve metrik üretir.

```mermaid
flowchart TD
    A["Türkçe Taslak Metin"] --> B["Ortak Metin Görünümü (_prose.py)<br/>NFKC · ofset-korumalı maskeleme · dengeli tırnak"]
    B --> C1["phrase_scan.py<br/>42 JSON kural · çekim · kümeleme"]
    B --> C2["structure_scan.py<br/>-mAktAdIr · sentaks · TDK"]
    B --> C3["rhythm_scan.py<br/>Burstiness CoV · TTR · -mIş"]
    B --> C4["stylometry_scan.py<br/>MATTR-50 · bağlaç · açılış · entropi"]
    C1 & C2 & C3 & C4 --> D["Puanlama Motoru (cli.py)<br/>Tekrar ağırlığı + uzunluk ölçeği (0-100)"]
    D --> E["Editoryal Onarım (SKILL.md + presets/)"]
    E --> F["Katmanlı Korunum<br/>Tier-0 regex + [morph] + SummaC-ZS [nli]"]
    F --> G["FActScore Katman-1<br/>Atomik iddia doğrulama + silme testi"]
```

---

## 2. Ortak Metin Görünümü (`tr_unslop/_prose.py`)

Tüm tarayıcılar aynı `MetinGorunumu` katmanlarını paylaşır:

- **Unicode NFKC normalizasyonu:** Süslü matematiksel fontları düz Türkçe harflere çevirir.
- **Ofset-korumalı maskeleme:** ```` ``` ```` / `~~~` kod blokları, satır içi kod, URL'ler, hashtag'ler, `[SOMUT VERİ: ...]` yer tutucuları, Markdown başlıkları, tablolar ve `>` alıntı blokları satır sonları korunarak boşlukla maskelenir. Böylece her bulgu gerçek **1-tabanlı `(satir, sutun)`** konumu verir.
- **Dengeli tırnak işleme:** Yalnızca `>= 4` sözcüklü dengeli tırnak çiftleri doğrudan alıntı olarak maskelenir; `"AI"`, `"YZ"` gibi kısa terim tırnaklarının arasındaki düz yazı asla yutulmaz.
- **Türkçe karakter ve satır kaydırma:** `â, î, û` şapkalı harfleri sözcük bütünlüğünde tutulur. Tek satır sonuyla elle kaydırılmış paragraflar tek cümle akışı olarak birleştirilir; `örn.`, `dr.`, `vb.` kısaltmaları ve ondalık sayılar cümleyi bölmez.

---

## 3. Dört Deterministik Tarayıcı Motoru

| Modül | Odak | Başlıca Bulgular / Metrikler | Bağlam (Register) Davranışı |
| :--- | :--- | :--- | :--- |
| `phrase_scan.py` | AI-Türkçesi sözlüğü & çekimler | Tek kaynak `veri/kaliplar.json` (42 kural); ünlü daralması (`oynuyor`, `zorluyoruz`), ünsüz yumuşaması (`tutacağını`), çoğul/eş fiil biçimleri; `kalip_kumelenmesi` (`P1`) | `DC-DC dönüştürücü` gibi teknik terimler muaf; `âdeta` edebîde `BILGI`, diğerlerinde `P2`; `bu bağlamda` / `söz konusu` akademikte `BILGI` |
| `structure_scan.py` | Sentaks & TDK | `-mAktAdIr`, ardışık 3+ `-mAktAdIr`, retorik negatif paralellik (`sadece X değil`, `X'le kalmıyor`), cümle içi em-dash (`—`), `, ve`, `herşey`, `yada`, `herhangibir` | `-mAktAdIr` akademikte olağan (`BILGI`); yalnızca 3+ ardışık kullanımda `P2`. Boş satır sonrası konuşma çizgisi muaf |
| `rhythm_scan.py` | Ritim (Burstiness) | `burstiness_cov` (`>= 4` cümlede `CoV < 0.35`), `sozcuk_cesitliligi_ttr`, `kanitsallik_mis_sayisi` | Akademikte düşük `CoV` `BILGI`; diğer bağlamlarda `P2` |
| `stylometry_scan.py` | Hafif Türkçe stilometri | `mattr_50`, `baglac_yogunlugu_100`, `cumle_basi_cesitliligi`, `paragraf_uzunluk_cov`, `ek_cesitliligi_entropi` | **Asla `P0` üretmez.** `ek_cesitliligi_entropi` yalnızca telemetridir. Uzun metinlerde (`>= 120` sözcük) muhafazakâr `P2`/`BILGI` eşikleri uygular |

### Bağlam (Register) Adaleti

| Bağlam | `-mAktAdIr` | `bu bağlamda` / `söz konusu` | `âdeta` | Düşük `CoV` / `MATTR-50` |
| :--- | :---: | :---: | :---: | :---: |
| `blog` / `sosyal-medya` | `P1` | `P1` | `P2` | `P2` |
| `teknik` | `P2` | `P1` | `P2` | `P2` / `BILGI` |
| `kurumsal` | `P2` | `P1` | `P2` | `P2` |
| `akademik` | `BILGI`* | `BILGI` | `P2` | `BILGI` |
| `edebi` | `P1` | `P1` | `BILGI` | `P2` |

---

## 4. Puanlama Matematiği

Her bulgunun ciddiyet ağırlığı sabittir: **`P0 = 14`**, **`P1 = 8`**, **`P2 = 4`**, **`BILGI = 0`**.

1. **Tekrar ağırlıklı ham puan:** Aynı kural bir metinde $k$ kez eşleştiğinde katkısı:
   $$\text{katkı}(w, k) = w \cdot \bigl(1 + 0.5 \cdot (k - 1)\bigr)$$
2. **Uzunluk normalizasyonu:** $N$ sözcük sayısı olmak üzere:
   $$\text{ölçek}(N) = \begin{cases} 1.0 & N \le 100 \\ \bigl(N / 100\bigr)^{-0.4} & N > 100 \end{cases}$$
3. **Final puan (0–100):**
   $$\text{slop\_puani} = \min\Bigl(100,\; \mathrm{round}\bigl(\text{ham\_puan} \cdot \text{ölçek}(N)\bigr)\Bigr)$$
4. **Derece eşikleri:**
   - **`GECTI`:** `slop_puani <= 20` **ve** `P0 == 0`
   - **`DUZELTME_ONERILIR`:** `21 <= slop_puani <= 45` **veya** `P0 > 0`
   - **`YUKSEK_SLOP`:** `slop_puani > 45`
5. **Kümeleme yükseltmesi:** Yumuşak `P2` kalıpları tek başına uzun temiz insan metnini düşürmez; aynı metinde `>= 2` (`<= 80` sözcük) veya `>= 3` (`> 80` sözcük) farklı `P2` kalıbı birikirse **`kalip_kumelenmesi` (`P1`)** eklenir.

---

## 5. Katmanlı Olgusal Korunum

| Katman | Araç / Bayrak | Ne Yakalar? | Bağımlılık |
| :--- | :--- | :--- | :--- |
| **Tier-0 (Varsayılan)** | `validate_preservation.py` | 1) Sayı/yüzde (`%20` ↔ `yüzde 20`)/ölçek/birim, 2) Sayı-bağlam takası, 3) Kod blokları ve satır içi kod, 4) URL'ler (sondaki noktalama temiz), 5) Doğrudan alıntılar, 6) Ay/gün adları, 7) Özel adlar (cümle başına taşınan adlar hariç), 8) Tablo/`>` dahil olumsuzluk kutbu, özne-fiil takası, `-lI/-sIz` ve cümle-sonu olumsuz emir (`değiştirme` vs `değiştirme işlemi`), 9) Tekilleştirilmiş ihtiyat/kiplik ifadeleri | Sıfır |
| **Tier-1 (Opsiyonel Biçimbilim)** | `--bicimbilim` (`[morph]`) | `ZeyrekCozumleyici` ile `Neg+Imp` vs `Inf2/Noun` biçimbilim ayrımı | `zeyrek` |
| **Tier-1 (Opsiyonel NLI)** | `--nli` (`[nli]`) | SummaC-ZS yaklaşımıyla her düzenlenmiş cümleyi kaynak cümlelere karşı `entailment` / `contradiction` puanlama; çelişki yalnızca destekten güçlüyse uyarı verir | `transformers`, `torch` |
| **Katman-2 (Editoryal Öz-Denetim)** | `SKILL.md` | FActScore esinli **atomik iddia doğrulama**: her iddiayı kaynak cümleye eşle (`DESTEKLENIYOR` / `CELISIYOR` / `DESTEKSIZ`) + silme testi | Ajan / insan |

> **Önemli Sınır:** Regex ve biçimbilim tabanlı `GECTI` sonucu anlamın %100 korunduğunu garanti etmez. Kritik yayınlarda `--nli` katmanı ve FActScore atomik iddia kontrolü birlikte uygulanmalıdır.

---

## 6. Ampirik Değerlendirme ve Bilinen Sınırlar

İki ayrı veri seti şeffaf biçimde ayrılır:

| Veri Seti | Kapsam | Sonuç | Not |
| :--- | :--- | :--- | :--- |
| `evals/derlem.json` | 40 sentetik regresyon paragrafı | `F1 = 1.000` | Bilinen kalıpları gerilemeye karşı korur; **kör test değildir.** |
| `evals/kor_derlem.json` | **34 gerçek 2022 öncesi insan** (22 Türkçe Vikipedi + 12 OpenAlex 2015–2021) + **24 nötr/açık AI paragrafı** | **İnsan FPR = `0.029`** (`1/34`), **Precision = `0.917`**, **Recall = `0.458`**, **F1 = `0.611`** | Dürüst kör taban çizgisi; tek insan FP `oa_04` akademik özetidir. |

**Bilinen sınırlar:**
- Kısa ve klişesiz nötr AI paragrafları (25–42 sözcük), düşük FPR önceliği nedeniyle kural tabanlı tarayıcıdan kaçabilir; bu sınır `log_odds_kalibrasyon.py` raporunda açıkça izlenir.
- Otomatik skorun `0/100`'e inmesi metnin iyi olduğunu tek başına kanıtlamaz (Goodhart riski); `evals/lamp_tr_degerlendir.py` ve `references/rubrik.md` ile kör insan puanlaması önerilir.
