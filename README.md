# tr-unslop

**Türkçe metinlerdeki Yapay Zekâ Türkçesini (AI-slop), çeviri kokusunu ve TDK hatalarını tespit edip doğal insan Türkçesine dönüştüren sıfır bağımlılıklı Python paketi ve Agent Skill.**

Blog, sosyal medya, teknik doküman, kurumsal yazı, akademik metin ve edebî anlatıların **tamamında** bağlama (register) duyarlı çalışır. Claude Code, Antigravity, Cursor, Codex ve Google ADK `SkillToolset` ile doğrudan kullanılabilir.

---

## Nasıl Çalışır?

`tr-unslop` iki katmanlı hibrit bir mimari kullanır:

```mermaid
flowchart LR
    A["Türkçe Taslak Metin"] --> B["Tier-0 Deterministik Tarayıcılar"]
    B --> B1["phrase_scan.py<br/>AI Sözlüğü & Çekimler"]
    B --> B2["structure_scan.py<br/>Sentaks & TDK"]
    B --> B3["rhythm_scan.py<br/>Burstiness & TTR"]
    B1 & B2 & B3 --> C["Normalize Skor (0-100) + Rapor"]
    C --> D["Editoryal Onarım<br/>(SKILL.md + presets/ + references/)"]
    D --> E["validate_preservation.py<br/>Korunum Kontrolü"]
    E --> F["Doğrulanmış Doğal Türkçe Çıktı"]
```

1. **Ortak Metin Görünümü (`tr_unslop/_prose.py`):** Kod bloklarını, satır içi kodu, URL'leri ve **dengeli** tırnak çiftleri içindeki doğrudan alıntıları (`>= 4` sözcük) ayırır. `"AI"`, `"YZ"` gibi kısa terim tırnakları arasındaki düz metni yutmadan tarar.
2. **Bağlama Duyarlı Tarama:**
   - Akademik makalede `-mAktAdIr`, `bu bağlamda`, `söz konusu` ve `sonuç olarak` **olağan (`BILGI`, 0 puan)** kabul edilir; blog veya sosyal medyada aynı kalıplar puan düşürür.
   - Teknik metinlerde `derinlemesine savunma` ve `DC-DC dönüştürücü` gibi yerleşik terimler yanlış pozitif üretmez.
3. **Tekrar Ağırlıklı ve Uzunluğa Göre Normalize Puan (0–100):**
   - İlk eşleşme tam ağırlık alır (`P0=14`, `P1=8`, `P2=4`, `BILGI=0`).
   - Aynı kuralın sonraki her tekrarı `+0.5 × ağırlık` ekler.
   - 100 sözcükten uzun metinlerde puan `1 / ((sözcük / 100) ^ 0.4)` ile ölçeklenir; raporda hem `ham_puan` hem normalize `slop_puani` ve `tekrar` adedi gösterilir.
   - Dereceler: `0–20` ve `P0 == 0` → **`GECTI`** · `21–45` veya `P0 > 0` → **`DUZELTME_ONERILIR`** · `46–100` → **`YUKSEK_SLOP`**.
   - **Tekil sözcük / kümeleme kalibrasyonu:** `âdeta`, `derinlemesine`, `dönüm noktası` ve `dönüştürücü` tek başınayken **`P2`** sayılır (uzun temiz bir insan metnini düşürmez); aynı metinde kümelendiklerinde **`kalip_kumelenmesi` (`P1`)** eklenir. Tüm kalıp listesi tek kaynak **`tr_unslop/veri/kaliplar.json`** dosyasından yüklenir.
   - **Konum ve UTF-8:** Bulgular 1-tabanlı `satir`/`sutun` konumu (`konumlar`) içerir ve CLI çıktısı `cp1252` gibi konsollarda da UTF-8 olarak güvenle çalışır.
4. **Deterministik Korunum Kontrolü (`tr_unslop/validate_preservation.py`):**
   - **Neleri kontrol eder?**
     - Sayılar, yüzdeler (`%20` ↔ `yüzde 20`), ölçekler (`milyon`/`milyar`), birimler (`dakika`/`saat`) ve iki sayı arasında bağlam takası (`A %20, B %35` → `A %35, B %20`)
     - **Kod blokları ve satır içi kod** (birebir korunum: `rm -rf build` → `rm -rf /` yakalanır)
     - **URL'ler** (cümle sonu noktalaması temizlenmiş) ve dengeli tırnak içindeki doğrudan alıntılar
     - **Ay ve gün adları** (`ocak` → `mart` yakalanır; `Perşembe` → `perşembe` yanlış alarm vermez)
     - Çok sözcüklü, cümle içi, kısaltmalı ve cümle başında kesmeli **özel adlar** (`Ayşe Kaya` → `Ali Demir`, `Ankara'da` → `İzmir'de`, `AWS` → `GCP`)
     - **Olumsuzluk (kutup) — tablolar ve `>` alıntı blokları dahil:** `-memeli`, `-mezse`, `-mese`, `-meyip`, olumsuz emir, `-mAdAn`, `-mAdIğI`, `-mAyAn`, özne-fiil kökü takası ve `-lI` ↔ `-sIz` zıtlıkları
     - **İhtiyat/olasılık** ifadelerinin sayıca korunması (`-ebilir/-abilir`, `olabilir`, `muhtemelen`, `olası`, `yaklaşık`, `tahminen`, `görünüyor` — tekilleştirilmiş eşleştirme ile `olabilir` 1 kez sayılır)
   - **Önemli uyarı:** **`GECTI` sonucu anlamın korunduğunu garanti etmez.** Bu kontrol regex ve biçimbilim tabanlı yapısal sapmaları yakalar; örtük anlamsal çelişkiler, yeni soyut kavram eklemeleri veya ince anlam kaymaları için `SKILL.md`'deki **iddia iddia karşılaştırma** adımı ve insan incelemesi gerekir.

---

## Örnek Girdi ve Çıktı

### Blog Taslağı (`blog`)

**Girdi** (`ornekler/ornek-girdiler/blog_ai_taslak.txt` — **`100/100 YUKSEK_SLOP`**):
> Günümüzün hızla değişen dünyasında üretken yapay zekâ, içerik üretiminde kritik bir rol oynamaktadır!
>
> Bu araçlar sadece hız sağlamakla kalmıyor, aynı zamanda yaratıcılık konusunda da geniş bir yelpaze sunarak âdeta bir dönüm noktası oluşturuyor. Öte yandan, bu bağlamda derinlemesine düşünüldüğünde kalitenin korunması büyük önem taşımaktadır — unutmamak gerekir ki herşey doğru kullanımla başlar, ve sonuç olarak fark yaratan içerikler ortaya çıkar.

**Çıktı** (**`0/100 GECTI`** · Korunum kontrolü: **`GECTI`**):
> Üretken yapay zekâ içerik üretimini hızlandırıyor ve yaratıcılık tarafında farklı seçenekler sunuyor.
>
> Yine de kaliteyi korumak önemli. Doğru kullanıldığında iyi içerikler üretmeye yardımcı olur.

Tüm 6 bağlam (`blog`, `sosyal-medya`, `teknik`, `kurumsal`, `akademik`, `edebi`) için kaynak bilgisine sadık ölçülmüş örnekler: [ornekler/once-sonra-ornekler.md](ornekler/once-sonra-ornekler.md).

---

## Bağlam (Register) Matrisi

| Bağlam (`--baglam`) | `-mAktAdIr` | `bu bağlamda` / `söz konusu` | Kalın Etiketli Liste | Devrik Cümle |
| :--- | :---: | :---: | :---: | :---: |
| `blog` | Uyarı (`P1`) | Uyarı (`P1`) | Uyarı (`P1`) | Seyrek serbest |
| `sosyal-medya` | Uyarı (`P1`) | Uyarı (`P1`) | Uyarı (`P1`) | Seyrek serbest |
| `teknik` | Uyarı (`P2`) | Uyarı (`P1`) | **İzinli** | Önerilmez |
| `kurumsal` | Uyarı (`P2`) | Uyarı (`P1`) | Uyarı (`P1`) | Önerilmez |
| `akademik` | **Olağan** (`BILGI`)* | **Olağan** (`BILGI`) | Uyarı (`P1`) | Yasak |
| `edebi` | Uyarı (`P1`) | Uyarı (`P1`) | Uyarı (`P1`) | Serbest |

*\*Akademik metinde yalnızca art arda 3+ cümle `-mAktAdIr` ile biterse `P2` uyarısı verilir.*

---

## Hızlı Başlangıç

### 1. Kurulum (Önerilen — Sıfır Harici Bağımlılık)

```bash
pip install -e .
tr-unslop --dosya ornekler/ornek-girdiler/blog_ai_taslak.txt --baglam blog
```

### 2. Kurulumsuz Doğrudan Çalıştırma

Python 3.10+ dışında hiçbir paket gerekmez (Windows PowerShell'de UTF-8 için `$env:PYTHONUTF8 = "1"`):

```bash
# Depo kökünden modül olarak:
python -m tr_unslop --dosya ornekler/ornek-girdiler/blog_ai_taslak.txt --baglam blog

# Başka bir dizinden doğrudan dosya yoluyla:
python "<SKILL_DIZINI>/tr_unslop/cli.py" --dosya girdi.txt --baglam teknik --format json

# Yeniden yazılan metni orijinaliyle karşılaştır (CI kapısı: --kati)
tr-unslop --dosya cikti.txt --baglam blog --karsilastir girdi.txt --kati
```

### 3. Agent Skill Olarak Kullanım (`agentskills.io`)

`SKILL.md` standardına uyduğu için Claude Code, Antigravity, Cursor, Codex veya Google ADK `SkillToolset` ile doğrudan kullanılabilir:

- **Claude Code / Antigravity / Cursor:** Depoyu ilgili `skills/tr-unslop/` dizinine klonlayın.
- **Google ADK:**
  ```python
  from google.adk.skills import load_skill_from_dir
  from google.adk.tools.skill_toolset import SkillToolset

  skill = load_skill_from_dir("./tr-unslop")
  toolset = SkillToolset(skills=[skill])
  ```

Desteklenen komutlar: `onar` (tam onarım), `temizle` (cerrahi minimal-diff), `denetle` (salt rapor), `yaz` (sıfırdan doğal üretim), `uslup` (örnek metinlerden ses öğrenme).

---

## Klasör Yapısı

```text
tr-unslop/
├── SKILL.md                          # Agent Skill giriş noktası (v0.5.0)
├── tr_unslop/                        # Sıfır bağımlılıklı Python paketi ve CLI
│   ├── veri/kaliplar.json            # Tek kaynak AI-Türkçesi kalıp sözlüğü
│   ├── sozluk_uret.py                # JSON sözlükten Markdown üretici
│   ├── __init__.py
│   ├── __main__.py                   # `python -m tr_unslop` giriş noktası
│   ├── cli.py                        # Ana CLI ve normalize puanlama
│   ├── _prose.py                     # Ortak görünüm, dengeli tırnak ve sözcük araçları
│   ├── phrase_scan.py                # AI-Türkçesi sözlüğü, çekim ve teknik istisnalar
│   ├── structure_scan.py             # Sentaks, -mAktAdIr, yapı ve TDK tarayıcısı
│   ├── rhythm_scan.py                # Burstiness CoV, TTR ve kanıtsallık metrikleri
│   └── validate_preservation.py      # Sayı/bağlam, URL, alıntı, özel ad, kutup ve kiplik kontrolü
├── docs/URUN-ILKELERI.md             # Ürün ve tasarım ilkeleri
├── presets/                          # 6 Türkçe yazım bağlamı profili
├── references/                       # Sözlük, sentaks/TDK, korunum, rubrik ve komutlar
├── ornekler/                         # Çalıştırılabilir örnek girdiler ve öncesi/sonrası çiftler
├── evals/                            # Pozitif, negatif, korunum ve SKILL.md eval kapıları
└── tests/                            # Birim ve CLI entegrasyon testleri
```

---

## Test ve Değerlendirme (Eval)

CI matrisi GitHub Actions üzerinde **Ubuntu ve Windows** × **Python 3.10, 3.11, 3.12** ortamlarında koşar:

```bash
python -m unittest discover -s tests -v
python evals/eval_calistir.py
python evals/derlem_olcum.py
```

### Sentetik Regresyon Derlemi (`evals/derlem.json`)

`evals/derlem.json` 6 bağlamdan derlenmiş **40 sentetik regresyon paragrafı** içerir (bilinen kalıpları ve bildirilen kaçırmaları gerilemeye karşı korur). **Bu bir kör gerçek-dünya testi değildir.** Gerçek dünya kesinlik/duyarlılık ölçümü için 2022 öncesi insan metinleri ve farklı modellerden nötr istemlerle üretilmiş, kural yazımında görülmemiş (holdout) bir derlem oluşturulması önerilir.

Kural bazında isabet ve yanlış alarm tablosunu görmek için `python evals/derlem_olcum.py` çalıştırabilirsiniz.

---

## Katkıda Bulunma ve Kaynaklar

Yeni bir Yapay Zekâ Türkçesi kalıbı keşfettiğinizde [Yeni Kalıp Öner](.github/ISSUE_TEMPLATE/yeni-ai-kalibi.yml) şablonuyla hem pozitif (AI) hem negatif (doğal insan Türkçesi) örnek paylaşabilirsiniz.

Mimari ve dilbilimsel yaklaşım olarak şu açık kaynak MIT projelerden ilham alınmıştır:
- [`theclaymethod/unslop`](https://github.com/theclaymethod/unslop) — deterministik tarayıcı katmanı, çekirdek düzenleme sözleşmesi, alıntı muafiyeti ve korunum kontrolü.
- [`yucezerey/turkish-anti-ai-skill`](https://github.com/yucezerey/turkish-anti-ai-skill) — Türkçe sola dallanma, ulaç sistemi, `-mAktAdIr` / `-DIr` ayrımı ve TDK odaklı anti-slop çerçevesi.

## Lisans

[MIT](LICENSE)
