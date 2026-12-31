# tr-unslop

**Türkçe metinlerdeki Yapay Zekâ Türkçesini (AI-slop), çeviri kokusunu ve TDK hatalarını tespit edip doğal insan Türkçesine dönüştüren sıfır bağımlılıklı Python paketi ve Agent Skill.**

Blog, sosyal medya, teknik doküman, kurumsal yazı, akademik metin ve edebî anlatıların **tamamında** bağlama (register) duyarlı çalışır. Claude Code, Antigravity, Cursor, Codex ve Google ADK `SkillToolset` ile doğrudan kullanılabilir.

## Dokümantasyon ve Kaynaklar

- **PDF Teknik Not (A4):** [docs/tr-unslop-teknik-rapor.pdf](docs/tr-unslop-teknik-rapor.pdf) (4 sayfa, monokrom LaTeX/`booktabs` düzeni, mimari diyagramı, kör ölçüm sonuçları ve kaynakça)
- **GitHub Docs Merkezi:** [docs/README.md](docs/README.md)
- **Nasıl Çalışır?:** [docs/NASIL-CALISIR.md](docs/NASIL-CALISIR.md)
- **Python API ve CLI Referansı:** [docs/API-REFERANSI.md](docs/API-REFERANSI.md)
- **Bilimsel ve Açık Kaynak Referanslar:** [docs/REFERANSLAR.md](docs/REFERANSLAR.md) · [docs/referanslar.bib](docs/referanslar.bib) · [CITATION.cff](CITATION.cff)

---

## Nasıl Çalışır?

`tr-unslop` iki katmanlı hibrit bir mimari kullanır:

```mermaid
flowchart LR
    A["Türkçe Taslak Metin"] --> B["Tier-0 Deterministik Tarayıcılar"]
    B --> B1["phrase_scan.py<br/>AI Sözlüğü & Çekimler"]
    B --> B2["structure_scan.py<br/>Sentaks & TDK"]
    B --> B3["rhythm_scan.py<br/>Burstiness & TTR"]
    B --> B4["stylometry_scan.py<br/>MATTR-50 & Bağlaç"]
    B1 & B2 & B3 & B4 --> C["Normalize Skor (0-100) + Rapor"]
    C --> D["Editoryal Onarım<br/>(SKILL.md + presets/ + references/)"]
    D --> E["validate_preservation.py<br/>(+ isteğe bağlı morph / NLI)"]
    E --> F["Atomik İddia Doğrulama<br/>(FActScore Katman-1)"]
    F --> G["Doğrulanmış Doğal Türkçe Çıktı"]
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
     - **Olumsuzluk (kutup) — tablolar ve `>` alıntı blokları dahil:** `-memeli`, `-mezse`, `-mese`, `-meyip`, olumsuz emir (`paylaşmayın`, `Parolayı değiştirme.` — ad-fiil *"değiştirme işlemi"* hariç), `-mAdAn`, `-mAdIğI`, `-mAyAn`, özne-fiil kökü takası ve `-lI` ↔ `-sIz` zıtlıkları
     - **İhtiyat/olasılık** ifadelerinin sayıca korunması (`-ebilir/-abilir`, `olabilir`, `muhtemelen`, `olası`, `yaklaşık`, `tahminen`, `görünüyor` — tekilleştirilmiş eşleştirme ile `olabilir` 1 kez sayılır; *ölçeklenebilir*, *sürdürülebilir* gibi sözlükselleşmiş sıfatlar hariç)
   - **Önemli uyarı:** **`GECTI` sonucu anlamın korunduğunu garanti etmez.** Bu kontrol regex ve biçimbilim tabanlı yapısal sapmaları yakalar; örtük anlamsal çelişkiler için isteğe bağlı `--nli` (SummaC-ZS) katmanı ve `SKILL.md`'deki **FActScore atomik iddia doğrulama** adımı kullanılır.
5. **Hafif Türkçe Stilometri (`tr_unslop/stylometry_scan.py`, sıfır bağımlılık):**
   - `mattr_50` (50 sözcüklük kayan pencereli sözcük çeşitliliği), `baglac_yogunlugu_100` (100 sözcükte söylem bağlacı sayısı), `cumle_basi_cesitliligi`, `paragraf_uzunluk_cov` ve yalnızca telemetri amaçlı `ek_cesitliligi_entropi` metriklerini üretir.
   - Asla `P0` üretmez; yalnızca uzun metinlerde muhafazakâr eşiklerle `P2` (akademik bağlamda çoğunlukla `BILGI`) verir.
6. **İsteğe Bağlı Biçimbilim ve NLI Katmanları (`[morph]` / `[nli]`):**
   - `tr_unslop/morph_backend.py`: sıfır bağımlılıklı `KuralTabanliCozumleyici` + isteğe bağlı `ZeyrekCozumleyici` (`--bicimbilim`).
   - `tr_unslop/nli_backend.py`: SummaC-ZS (Laban vd., 2022) yaklaşımıyla cümle çifti çelişki ve desteksiz ekleme kontrolü (`--nli`).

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
# Yerel geliştirici kurulumu (çekirdek sıfır bağımlılıklı):
pip install -e .

# İsteğe bağlı eklentiler:
pip install -e ".[morph]"   # Zeyrek tabanlı Türkçe biçimbilim
pip install -e ".[nli]"     # mDeBERTa-v3 çok dilli NLI (SummaC-ZS)
pip install -e ".[all]"     # Tümü

# PyPI yayımlandığında:
# pip install tr-unslop

tr-unslop --dosya ornekler/ornek-girdiler/blog_ai_taslak.txt --baglam blog
# Çoklu dosya / pre-commit kullanımı:
tr-unslop --kati yazi1.md yazi2.md
```

### pre-commit Hook Olarak Kullanım

Depo kökünde hazır `.pre-commit-hooks.yaml` dosyası bulunur. Projenizin `.pre-commit-config.yaml` dosyasına ekleyin:

```yaml
repos:
  - repo: https://github.com/mustafacannacak-ux/tr-unslop
    rev: v0.6.0
    hooks:
      - id: tr-unslop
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
├── SKILL.md                          # Agent Skill giriş noktası (v0.6.0)
├── .pre-commit-hooks.yaml            # Hazır pre-commit hook tanımı
├── CHANGELOG.md                      # Sürüm geçmişi
├── tr_unslop/                        # Sıfır bağımlılıklı Python paketi ve CLI
│   ├── veri/kaliplar.json            # Tek kaynak AI-Türkçesi kalıp sözlüğü
│   ├── sozluk_uret.py                # JSON sözlükten Markdown üretici
│   ├── __init__.py
│   ├── __main__.py                   # `python -m tr_unslop` giriş noktası
│   ├── cli.py                        # Çoklu dosya CLI ve normalize puanlama
│   ├── _prose.py                     # Ortak görünüm, dengeli tırnak ve sözcük araçları
│   ├── phrase_scan.py                # AI-Türkçesi sözlüğü, çekim ve teknik istisnalar
│   ├── structure_scan.py             # Sentaks, -mAktAdIr, yapı ve TDK tarayıcısı
│   ├── rhythm_scan.py                # Burstiness CoV, TTR ve kanıtsallık metrikleri
│   ├── stylometry_scan.py            # MATTR-50, bağlaç yoğunluğu ve entropi
│   ├── morph_backend.py              # Olumsuz emir vs ad-fiil & isteğe bağlı Zeyrek
│   ├── nli_backend.py                # İsteğe bağlı SummaC-ZS çok dilli NLI katmanı
│   └── validate_preservation.py      # Sayı/bağlam, kod, URL, alıntı, özel ad, kutup ve kiplik
├── docs/URUN-ILKELERI.md             # Ürün ve tasarım ilkeleri
├── presets/                          # 6 Türkçe yazım bağlamı profili
├── references/                       # Sözlük, sentaks/TDK, korunum/FActScore, rubrik/LAMP-TR
├── ornekler/                         # Çalıştırılabilir örnek girdiler ve öncesi/sonrası çiftler
├── evals/                            # Regresyon, 2022 öncesi kör derlem, log-odds ve LAMP-TR
└── tests/                            # Birim ve CLI entegrasyon testleri
```

---

## Test ve Değerlendirme (Eval)

CI matrisi GitHub Actions üzerinde **Ubuntu ve Windows** × **Python 3.10, 3.11, 3.12** ortamlarında koşar:

```bash
python -m unittest discover -s tests -v
python evals/eval_calistir.py
python evals/derlem_olcum.py
python evals/log_odds_kalibrasyon.py
python evals/lamp_tr_degerlendir.py
```

### İki Ayrı Değerlendirme Seti (Şeffaf Raporlama)

1. **Sentetik Regresyon Derlemi (`evals/derlem.json`):** 6 bağlamdan derlenmiş **40 sentetik paragraf**; bilinen kalıpları ve önceki sürümlerde bildirilen kaçırmaları gerilemeye karşı korur (`F1=1.000`). **Bu bir kör gerçek-dünya testi değildir.**
2. **2022 Öncesi Gerçek İnsan + Nötr AI Kör Derlemi (`evals/kor_derlem.json`):**
   - **34 gerçek 2022 öncesi Türkçe insan metni:** Türkçe Vikipedi (`rvstart=2022-10-31T23:59:59Z`, CC BY-SA 4.0, 22 paragraf) + OpenAlex (`2015–2021` Türkçe akademik özetleri, 12 özet) — her kayıtta tarih/URL/revid/DOI izlenebilirliği mevcuttur.
   - **24 nötr ve açık üsluplu AI paragrafı** (`notr_istem_ai_ornegi`).
   - **v0.6.0 Ölçümü (`evals/log_odds_kalibrasyon.py`):**

| Metrik | Değer | Yorum |
| :--- | :---: | :--- |
| **2022 Öncesi İnsan FPR** | **0.029** (`1/34`) | Temiz insan metnine yanlış alarm çok düşük (yalnızca `oa_04` akademik özeti) |
| **Kesinlik (Precision)** | **0.917** (`11/12`) | Uyarı verdiğinde yüksek güvenilirlik |
| **Duyarlılık (Recall)** | **0.458** (`11/24`) | Kısa ve klişesiz nötr AI paragraflarının deterministik kurallardan kaçması doğaldır |
| **F1** | **0.611** | Şeffaf kör taban çizgisi |

Derlemi yeniden üretmek veya harici çoklu-LLM JSONL çıktılarını eklemek için: `python evals/kor_derlem_olustur.py --model-jsonl ornekler.jsonl`.

### PyPI Yayını (Trusted Publishing / OIDC)

`.github/workflows/publish.yml` dosyası `v*` etiketlerinde (`git tag v0.6.0 && git push origin v0.6.0`) veya GitHub Release oluşturulduğunda `python -m build`, `twine check dist/*` ve `pypa/gh-action-pypi-publish@release/v1` adımlarını otomatik çalıştırır.

### Bilimsel Dayanaklar

- **Kobak vd. (2025, *Science Advances*)** — *excess vocabulary* ([arXiv:2406.07016](https://arxiv.org/abs/2406.07016)) → `evals/log_odds_kalibrasyon.py`.
- **Chakrabarty vd. (CHI 2025)** — *LAMP / Can AI writing be salvaged?* ([arXiv:2409.14509](https://arxiv.org/abs/2409.14509)) → `evals/lamp_tr_degerlendir.py` ve Goodhart karşıtı rubrik.
- **Liang vd. (2023, *Patterns*)** — ana dili İngilizce olmayan yazarlara yönelik yanlış alarm uyarısı ([arXiv:2304.02819](https://arxiv.org/abs/2304.02819)) → düşük FPR önceliği ve cezasız entropi telemetrisi.
- **Min vd. (EMNLP 2023)** — *FActScore* ([arXiv:2305.14251](https://arxiv.org/abs/2305.14251)) → `SKILL.md` atomik iddia doğrulama protokolü.
- **Laban vd. (TACL 2022)** — *SummaC* ([arXiv:2111.09525](https://arxiv.org/abs/2111.09525)) → `tr_unslop/nli_backend.py`.
- **Homogenizing Effect (2025)** — üslup tekdüzeleşmesi ([arXiv:2508.01491](https://arxiv.org/abs/2508.01491)) → `tr_unslop/stylometry_scan.py`.

---

## Katkıda Bulunma ve Kaynaklar

Yeni bir Yapay Zekâ Türkçesi kalıbı keşfettiğinizde [Yeni Kalıp Öner](.github/ISSUE_TEMPLATE/yeni-ai-kalibi.yml) şablonuyla hem pozitif (AI) hem negatif (doğal insan Türkçesi) örnek paylaşabilirsiniz.

Mimari ve dilbilimsel yaklaşım olarak şu açık kaynak MIT projelerden ilham alınmıştır:
- [`theclaymethod/unslop`](https://github.com/theclaymethod/unslop) — deterministik tarayıcı katmanı, çekirdek düzenleme sözleşmesi, alıntı muafiyeti ve korunum kontrolü.
- [`yucezerey/turkish-anti-ai-skill`](https://github.com/yucezerey/turkish-anti-ai-skill) — Türkçe sola dallanma, ulaç sistemi, `-mAktAdIr` / `-DIr` ayrımı ve TDK odaklı anti-slop çerçevesi.

## Lisans

[MIT](LICENSE)
