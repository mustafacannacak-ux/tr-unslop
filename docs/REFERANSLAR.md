# Bilimsel ve Açık Kaynak Referanslar

`tr-unslop` tasarım kararları, değerlendirme yöntemleri ve isteğe bağlı eklenti katmanları doğrudan aşağıdaki hakemli araştırmalara, ön baskılara ve açık kaynak çalışmalara dayanır. Makine tarafından okunabilir kayıtlar için [referanslar.bib](referanslar.bib) ve [../CITATION.cff](../CITATION.cff) dosyalarına bakabilirsiniz.

---

## 1. Aşırı Sözcük (Excess Vocabulary), Tekdüzeleşme ve AI Yazısını Kurtarma

| Çalışma | Yazarlar / Yıl | Bağlantı | `tr-unslop` Karşılığı |
| :--- | :--- | :--- | :--- |
| *Delving into LLM-assisted writing in biomedical publications through excess vocabulary* | Kobak, González-Márquez, Horvát, Lause (2025, *Science Advances*) | [arXiv:2406.07016](https://arxiv.org/abs/2406.07016) · [DOI](https://doi.org/10.1126/sciadv.adt3813) | `evals/log_odds_kalibrasyon.py` (2022 öncesi taban frekansı ile aşırı n-gram karşılaştırması) |
| *Mapping the Increasing Use of LLMs in Scientific Papers* | Liang vd. (2024) | [arXiv:2404.01268](https://arxiv.org/abs/2404.01268) | `tr_unslop/veri/kaliplar.json` (RLHF kaynaklı sözcük yığılma kalıpları) |
| *GPT detectors are biased against non-native English writers* | Liang, Yuksekgonul, Mao, Wu, Zou (2023, *Patterns*) | [arXiv:2304.02819](https://arxiv.org/abs/2304.02819) | Düşük FPR ilkesi (`<= 0.05`) ve cezasız `ek_cesitliligi_entropi` telemetrisi |
| *Art or Artifice? Large Language Models and the False Promise of Creativity* | Chakrabarty, Laban, Agarwal, Muresan, Wu (2024, CHI 2024) | [arXiv:2309.14556](https://arxiv.org/abs/2309.14556) | `references/rubrik.md` (otomatik hakem sınırları ve yaratıcılık/özgünlük ayrımı) |
| *Can AI writing be salvaged? Mitigating Idiosyncrasies and Improving Human-AI Alignment in the Writing Process through Edits* | Chakrabarty vd. (2025, CHI 2025) | [arXiv:2409.14509](https://arxiv.org/abs/2409.14509) | `evals/lamp_tr_degerlendir.py`, `evals/lamp_tr_ornekler.json` ve Goodhart karşıtı kör insan rubriği |
| *The Homogenizing Effect of Large Language Models on Human Expression and Thought* | Sourati, Ziabari, Dehghani (2025) | [arXiv:2508.01491](https://arxiv.org/abs/2508.01491) | `tr_unslop/stylometry_scan.py` (`mattr_50`, bağlaç yoğunluğu, cümle açılış ve paragraf tekdüzeliği) |
| *Fightin' Words: Lexical Feature Selection and Evaluation for Identifying the Content of Political Conflict* | Monroe, Colaresi, Quinn (2008, *Political Analysis*) | [DOI](https://doi.org/10.1093/pan/mpn018) | `evals/log_odds_kalibrasyon.py` (log-odds z-skoru) |
| *Cutting the Gordian Knot: The Moving-Average Type-Token Ratio (MATTR)* | Covington, McFall (2010, *Journal of Quantitative Linguistics*) | [DBLP](https://dblp.org/db/journals/jql/jql17.html) | `tr_unslop/stylometry_scan.py` (`mattr_50`) |

---

## 2. İstatistiksel Tespit, Çok Dilli ve Türkçe Çalışmalar

| Çalışma | Yazarlar / Yıl | Bağlantı | `tr-unslop` Karşılığı |
| :--- | :--- | :--- | :--- |
| *DetectGPT: Zero-Shot Machine-Generated Text Detection using Probability Curvature* | Mitchell, Lee, Khazatsky, Manning, Finn (2023) | [arXiv:2301.11305](https://arxiv.org/abs/2301.11305) | Gelecek isteğe bağlı istatistiksel katman (`[stats]`) referans mimarisi |
| *Fast-DetectGPT: Efficient Zero-Shot Detection of Machine-Generated Text via Conditional Probability Curvature* | Bao, Zhao, Teng, Yang, Zhang (2024) | [arXiv:2310.05130](https://arxiv.org/abs/2310.05130) | Sözlük dışı nötr AI metinleri için sıfır-örnekli yol haritası |
| *Spotting LLMs With Binoculars: Zero-Shot Detection of Machine-Generated Text* | Hans, Schwarzschild, Cherepanova, Kazemi, Saha, Goldblum, Geiping, Goldstein (2024) | [arXiv:2401.12070](https://arxiv.org/abs/2401.12070) | Çapraz-perplexity tespit kıyaslama referansı |
| *MULTITuDE: Large-Scale Multilingual Machine-Generated Text Detection Benchmark* | Macko, Moro, Uchendu, Lucas, Yamashita, Pikuliak, Srba, Le, Lee, Šimko, Bieliková (2023) | [arXiv:2310.13606](https://arxiv.org/abs/2310.13606) | Çok dilli değerlendirme tasarımı |
| *M4GT-Bench: Evaluation Benchmark for Black-Box Machine-Generated Text Detection* | Wang vd. (2024) | [arXiv:2402.11175](https://arxiv.org/abs/2402.11175) | Çok modelli kara-kutu tespit yaklaşımı |
| *From Perceptions To Evidence: Detecting AI-Generated Content In Turkish News Media With A Fine-Tuned Bert Classifier* | Ozdemir (2026) | [arXiv:2602.13504](https://arxiv.org/abs/2602.13504) | Türkçe AI metin tespitinde karışık metin / model geçişi zorluğu gerekçesi |

---

## 3. Olgusal Korunum ve Anlamsal Sadakat (NLI)

| Çalışma | Yazarlar / Yıl | Bağlantı | `tr-unslop` Karşılığı |
| :--- | :--- | :--- | :--- |
| *FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation* | Min, Krishna, Lyu, Lewis, Yih, Koh, Iyyer, Zettlemoyer, Hajishirzi (2023, EMNLP) | [arXiv:2305.14251](https://arxiv.org/abs/2305.14251) | `SKILL.md` ve `references/olgusal-sadakat.md` Katman-2 atomik iddia doğrulama protokolü |
| *AlignScore: Evaluating Factual Consistency with a Unified Alignment Function* | Zha, Yang, Li, Hu (2023, ACL) | [arXiv:2305.16739](https://arxiv.org/abs/2305.16739) | Kaynak–hedef hizalama değerlendirme çerçevesi |
| *SummaC: Re-Visiting NLI-based Models for Inconsistency Detection in Summarization* | Laban, Schnabel, Bennett, Hearst (2022, TACL) | [arXiv:2111.09525](https://arxiv.org/abs/2111.09525) | `tr_unslop/nli_backend.py` (cümle çifti NLI çelişki ve desteksiz ekleme matrisi) |

---

## 4. Türkçe Biçimbilim, Açık Derlemler ve İlham Kaynakları

| Kaynak | Sorumlu / Yıl | Bağlantı | `tr-unslop` Karşılığı |
| :--- | :--- | :--- | :--- |
| **Zemberek-NLP** | Ahmet A. Akın | [ahmetaa/zemberek-nlp](https://github.com/ahmetaa/zemberek-nlp) | Türkçe biçimbilim ve belirsizlik giderme referansı |
| **TRmorph** | Çağrı Çöltekin (2010, 2014, LREC) | [coltekin/TRmorph](https://github.com/coltekin/TRmorph) | Sonlu durumlu Türkçe biçimbilim çözümleme referansı |
| **UD Turkish BOUN** | Türk, Atmaca, Özateş, Berk, Bedir, Köksal, Öztürk Başaran, Güngör, Özgür (2022, *LRE*) | [UniversalDependencies/UD_Turkish-BOUN](https://github.com/UniversalDependencies/UD_Turkish-BOUN) | Türkçe bağımlılık ağaç derlemi ve olumsuz/ek etiketleme referansı |
| **Türkçe Vikipedi (`rvstart=2022-10-31`)** | Wikimedia Katkıcıları (`CC BY-SA 4.0`) | [tr.wikipedia.org](https://tr.wikipedia.org) | `evals/kor_derlem.json` içindeki 22 gerçek 2022 öncesi insan paragrafı |
| **OpenAlex (`language:tr`, 2015–2021)** | OurResearch | [openalex.org](https://openalex.org) | `evals/kor_derlem.json` içindeki 12 Türkçe akademik özet |
| **theclaymethod/unslop** | Açık kaynak (MIT) | [github.com/theclaymethod/unslop](https://github.com/theclaymethod/unslop) | Deterministik tarayıcı + çekirdek sözleşme + alıntı muafiyeti mimarisi |
| **yucezerey/turkish-anti-ai-skill** | Açık kaynak (MIT) | [github.com/yucezerey/turkish-anti-ai-skill](https://github.com/yucezerey/turkish-anti-ai-skill) | Türkçe sola dallanma, ulaç, `-mAktAdIr` ve TDK ilkeleri |
