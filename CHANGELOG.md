# Değişiklik Günlüğü (CHANGELOG)

## [Yayımlanmamış]

### Değişenler
- **README:** ilk kez gelen okur için sadeleştirildi; klasör yapısı, testler ve yayın adımları `docs/GELISTIRME.md` sayfasına taşındı.

### Düzeltilenler
- **Olumsuzluk korunumu:** `-mAmAk`, `-mAmAsI`, `-mAyIz`, `-mAm`, `-mAyAlIm`, `-mAyAbilir`, `-mAksIzIn`, `-mAdIysA`, `-mIyorsA`, `değilse`, `ne … ne` ve cümle başındaki olumsuz fiiller artık yakalanır; `firmadan`, `kademeden`, `namaz` olumsuz sayılmaz.
- **Sayı, kod, tarih ve alıntı korunumu:** ekli ay/gün adları (`ocakta` → `martta`), üs (`10²` ↔ `102`), eksi işareti, normalize edilmeden karşılaştırılan kod, tablo hücresindeki özel adlar ve kaynakta olmayan yeni alıntılar (`eklenen_alintilar`) denetlenir. Düz ve kıvrık tırnak eşdeğerdir.
- **Negatif paralellik:** "Bu doğru değil. Bu yüzden …" gibi insan cümleleri `P0` almaz; `X'le kalmıyor, aynı zamanda Y` yakalanır. Kör derlem: Recall `0.375` → `0.458`, F1 `0.529` → `0.611`, FPR `0.029` (değişmedi).
- **Sayı yazımı yanlış alarmları:** `yirmi beş` ↔ `25`, `beş bin üç yüz` ↔ `5.300`, `iki buçuk milyon` ↔ `2,5 milyon`, `yüzde yirmi` ↔ `%20`, `1.000` ↔ `1000` ve `ms` ↔ `milisaniye` eşdeğer sayılır.
- **Eşsesli yanlış alarmları:** `su altı`, `elmayı yedi`, `pazar payı`, `bu aralık` sayı/gün/ay sayılmaz; `ekleme ve silme kolaylaştı` ile noktasız `- Silme` maddeleri olumsuz emir sayılmaz.
- **Cümle bölme:** `19. yüzyılda`, `II. Abdülhamid`, `M. Kemal`, `M.Ö. 300` ve `vd.` cümleyi bölmez; sıra sayısıyla başlayan paragraf liste maddesi sayılmaz. Bu, sıra sayısı içeren metinlerin ritim ölçümünü (CoV) değiştirir.
- **Konumlar:** satır/sütun, `…` gibi NFKC ile genişleyen karakterlerde de ham metne göre verilir.
- **Tekrarlı cümle açılışı:** uzun metinde eşik cümle sayısıyla ölçeklenir (en az %20 veya 8 cümlede 4 tekrar).
- **`tr_isik_tut`:** `ışık tutmaktadır`, `tutmak`, `tutması`, `tutmayı` biçimleri de yakalanır.
- **NLI:** çelişki yalnızca destek puanını aştığında raporlanır; liste maddeleri de denetlenir.

## [0.6.0] - 2026-12-31

### Eklenenler
- **Hafif Türkçe Stilometri (`tr_unslop/stylometry_scan.py`):** Sıfır bağımlılıkla `mattr_50` (kayan pencereli sözcük çeşitliliği), `baglac_yogunlugu_100` (söylem bağlacı yoğunluğu), `cumle_basi_cesitliligi`, `paragraf_uzunluk_cov` ve yalnızca telemetri amaçlı `ek_cesitliligi_entropi` metrikleri eklendi. Muhafazakâr eşiklerle yalnızca `P2` veya akademik bağlamda `BILGI` üretir (asla `P0` üretmez).
- **Biçimbilim Katmanı (`tr_unslop/morph_backend.py`):** Olumsuz emir `-mA` (*"Parolayı değiştirme."*) ile ad-fiil `-mA` (*"değiştirme işlemi"*) ayrımını bağlama göre yapan sıfır bağımlılıklı `KuralTabanliCozumleyici`, fiilimsi oranı ölçümü ve isteğe bağlı `ZeyrekCozumleyici` (`pip install "tr-unslop[morph]"`) eklendi. `validate_preservation` artık bağlam uygun olumsuz emir düşmelerini de yakalar.
- **İsteğe Bağlı Çok Dilli NLI Korunum Katmanı (`tr_unslop/nli_backend.py`):** SummaC-ZS (Laban vd., 2022) yaklaşımıyla cümle çifti çelişki ve desteksiz ekleme kontrolü eklendi (`pip install "tr-unslop[nli]"`). CLI bayrakları: `--bicimbilim`, `--nli`, `--nli-model`.
- **Gerçek 2022 Öncesi Türkçe Kör Derlem ve Log-Odds Kalibrasyonu:** `evals/kor_derlem_olustur.py` (Türkçe Vikipedi `rvstart=2022-10-31T23:59:59Z` + OpenAlex `2015-2021` Türkçe özetleri), `evals/kor_derlem.json` ve Kobak vd. (2025) / Monroe vd. (2008) düzeltilmiş log-odds z-skoru tabanlı `evals/log_odds_kalibrasyon.py` eklendi.
- **FActScore Katman-1 Atomik İddia Doğrulama:** `SKILL.md` ve `references/olgusal-sadakat.md` içine yeniden yazılan her iddianın kaynak cümleye eşlendiği zorunlu atomik iddia kontrol protokolü eklendi.
- **LAMP-TR Yeniden Yazım Kalite Değerlendirmesi:** `references/rubrik.md` içine tarayıcıyı kandırma (Goodhart) riskine karşı kör insan değerlendirme ölçütleri; `evals/lamp_tr_ornekler.json` ve `evals/lamp_tr_degerlendir.py` araçları eklendi.
- **Çoklu Dosya CLI ve `.pre-commit-hooks.yaml`:** `tr-unslop --kati a.md b.md` desteği ve hazır `pre-commit` hook tanımı eklendi.
- **PyPI Dağıtım Hazırlığı:** `pyproject.toml` içine `[project.urls]`, `[project.optional-dependencies]` (`morph`, `nli`, `dev`, `all`), Python 3.13 sınıfı ve `.github/workflows/publish.yml` (Trusted Publishing / OIDC) eklendi.

## [0.5.0]
- Kod blokları (` ``` ` / `~~~`), satır içi kod, tablo ve `>` alıntı blokları için korunum genişletmeleri.
- Ay/gün adı kontrolü, tek-kaynak `tr_unslop/veri/kaliplar.json` sözlüğü ve Markdown üretici (`sozluk_uret.py`).
- Tekil yumuşak sözcükler için `P2` kalibrasyonu ve `kalip_kumelenmesi` (`P1`) yükseltmesi.

## [0.4.0]
- Genişletilmiş olumsuzluk, yazıyla sayı, kısaltmalı özel ad korunumu ve 40 paragraflık sentetik regresyon derlemi.
- Elle satır kaydırılmış paragraflar için doğru cümle bölme ve dengeli tırnak maskeleme.

## [0.3.0]
- Birim/ölçek, özne-fiil kutup, özel ad korunumu, Türkçe çekim genişletmeleri, 1-tabanlı `(satir, sutun)` konum bilgisi ve UTF-8 konsol koruması.

## [0.2.0]
- İlk halka açık sürüm: sıfır bağımlılıklı Türkçe AI-slop tarayıcı, 6 bağlam profili ve `SKILL.md` Agent Skill paketi.
