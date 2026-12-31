# Geliştirici Rehberi

`tr-unslop` üzerinde çalışmak isteyenler için klasör yapısı, testler, ölçüm setleri ve yayın adımları.

## Klasör Yapısı

```text
tr-unslop/
├── SKILL.md                          # Agent Skill giriş noktası (v0.6.1)
├── .claude-plugin/                   # Claude Code eklenti ve marketplace tanımı
├── claude-dizini/                    # Anthropic dizinine giden kodsuz paket (üretilir)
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
   - **v0.6.1 Ölçümü (`evals/log_odds_kalibrasyon.py`):**

| Metrik | Değer | Yorum |
| :--- | :---: | :--- |
| **2022 Öncesi İnsan FPR** | **0.029** (`1/34`) | Temiz insan metnine yanlış alarm çok düşük (yalnızca `oa_04` akademik özeti) |
| **Kesinlik (Precision)** | **0.917** (`11/12`) | Uyarı verdiğinde yüksek güvenilirlik |
| **Duyarlılık (Recall)** | **0.458** (`11/24`) | Kısa ve klişesiz nötr AI paragraflarının deterministik kurallardan kaçması doğaldır |
| **F1** | **0.611** | Şeffaf kör taban çizgisi |

Derlemi yeniden üretmek veya harici çoklu-LLM JSONL çıktılarını eklemek için: `python evals/kor_derlem_olustur.py --model-jsonl ornekler.jsonl`.

> `kalmıyor` kalıbı bu derlemdeki kaçırmalara bakılarak eklendi. Bu yüzden duyarlılık değeri tam bağımsız bir doğrulama değildir.

## PyPI Yayını (Trusted Publishing / OIDC)

`.github/workflows/publish.yml` dosyası `v*` etiketlerinde (`git tag v0.6.1 && git push origin v0.6.1`) `python -m build`, `twine check dist/*` ve `pypa/gh-action-pypi-publish@release/v1` adımlarını otomatik çalıştırır.

## Anthropic Eklenti Dizini

Dizin, doğrulanmamış kuruluşlardan betik kabul etmediği için oraya `claude-dizini/` klasörü gönderilir. Kural dosyaları değişince klasörü yeniden üretin:

```bash
python docs/dizin_paketi_uret.py
```

## Google ADK ile Kullanım

- **Google ADK:**
  ```python
  from google.adk.skills import load_skill_from_dir
  from google.adk.tools.skill_toolset import SkillToolset

  skill = load_skill_from_dir("./tr-unslop")
  toolset = SkillToolset(skills=[skill])
  ```
