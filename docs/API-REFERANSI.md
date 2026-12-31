# tr-unslop API ve CLI Referansı (`v0.6.1`)

Bu belge `tr-unslop` paketinin kararlı Python API imzalarını, dönüş şemalarını, komut satırı (CLI) bayraklarını, çıkış kodlarını ve genişletme protokollerini tanımlar.

---

## 1. Kurulum Seçenekleri

```bash
# Çekirdek paket (sıfır harici bağımlılık, Python >= 3.10)
pip install -e .

# İsteğe bağlı eklentiler
pip install -e ".[morph]"   # Zeyrek Türkçe biçimbilim çözümleyici
pip install -e ".[nli]"     # mDeBERTa-v3 çok dilli NLI (SummaC-ZS)
pip install -e ".[dev]"     # build + twine
pip install -e ".[all]"     # morph + nli
```

---

## 2. Üst Düzey Python API (`import tr_unslop`)

Paketin doğrudan dışa aktardığı semboller: `__version__`, `analiz_et`, `derece_hesapla`, `korunum_dogrula`, `stilometri_tara`, `nli_korunum_dogrula`.

### 2.1 `analiz_et(metin: str, baglam: str = "genel") -> dict[str, Any]`

Bir Türkçe metni kalıp, yapı/TDK, ritim ve stilometri katmanlarında analiz eder.

| Parametre | Tür | Varsayılan | Açıklama |
| :--- | :--- | :--- | :--- |
| `metin` | `str` | — | Analiz edilecek UTF-8 Türkçe metin. |
| `baglam` | `str` | `"genel"` | `"genel"`, `"blog"`, `"sosyal-medya"`, `"teknik"`, `"kurumsal"`, `"akademik"`, `"edebi"`. Geçersiz değer `ValueError` fırlatır. |

**Örnek:**
```python
from tr_unslop import analiz_et

sonuc = analiz_et(
    "Günümüzün hızla değişen dünyasında bu araç kritik bir rol oynuyor.",
    baglam="blog",
)
print(sonuc["slop_puani"], sonuc["derece"], sonuc["sayilar"])
```

**Dönüş Şeması:**
```json
{
  "slop_puani": 28,
  "ham_puan": 28.0,
  "uzunluk_olcegi": 1.0,
  "derece": "DUZELTME_ONERILIR",
  "baglam": "blog",
  "metrikler": {
    "karakter_sayisi": 66,
    "sozcuk_sayisi": 10,
    "paragraf_sayisi": 1,
    "cumle_sayisi": 1,
    "ortalama_cumle_uzunlugu": 10.0,
    "en_kisa_cumle": 10,
    "en_uzun_cumle": 10,
    "burstiness_cov": 0.0,
    "sozcuk_cesitliligi_ttr": 1.0,
    "kanitsallik_mis_sayisi": 0,
    "yer_tutucu_sayisi": 0,
    "yer_tutucular": [],
    "mattr_50": 1.0,
    "baglac_yogunlugu_100": 0.0,
    "cumle_basi_cesitliligi": 1.0,
    "paragraf_uzunluk_cov": null,
    "ek_cesitliligi_entropi": 2.322
  },
  "sayilar": {"P0": 2, "P1": 0, "P2": 0, "BILGI": 0},
  "bulgular": [
    {
      "ciddiyet": "P0",
      "kategori": "kalip",
      "kural_kimligi": "tr_gunumuz_hizla",
      "eslesme": "Günümüzün hızla değişen dünyasında",
      "aciklama": "...",
      "oneri": "...",
      "tekrar": 1,
      "konumlar": [{"satir": 1, "sutun": 1, "eslesme": "Günümüzün hızla değişen dünyasında"}]
    }
  ],
  "ozet": "Puan: 28/100 (DUZELTME_ONERILIR) ..."
}
```

### 2.2 `derece_hesapla(puan: int, p0_sayisi: int = 0) -> str`

0–100 arası slop puanını ve `P0` sayısını Türkçe dereceye çevirir:
- `puan > 45` → `"YUKSEK_SLOP"`
- `puan > 20` veya `p0_sayisi > 0` → `"DUZELTME_ONERILIR"`
- aksi hâlde → `"GECTI"`

### 2.3 `korunum_dogrula(...) -> dict[str, Any]`

```python
korunum_dogrula(
    orijinal: str,
    duzenlenmis: str,
    *,
    bicimbilim: bool = False,
    bicimbilim_cozumleyici: BicimbilimCozumleyici | None = None,
    nli: bool = False,
    nli_model: str = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli",
    nli_skorlayici: NLISkorlayici | None = None,
) -> dict[str, Any]
```

| Parametre | Tür | Varsayılan | Açıklama |
| :--- | :--- | :--- | :--- |
| `orijinal` | `str` | — | Kaynak metin. |
| `duzenlenmis` | `str` | — | Yeniden yazılmış metin. |
| `bicimbilim` | `bool` | `False` | `True` ise `ZeyrekCozumleyici` kullanır (`tr-unslop[morph]` yoksa `ImportError`). |
| `bicimbilim_cozumleyici` | `BicimbilimCozumleyici \| None` | `None` | Özel biçimbilim çözümleyici enjeksiyonu. |
| `nli` | `bool` | `False` | `True` ise SummaC-ZS çok dilli NLI kontrolünü çalıştırır (`tr-unslop[nli]` yoksa `ImportError`). |
| `nli_model` | `str` | `"MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"` | Hugging Face NLI model kimliği. |
| `nli_skorlayici` | `NLISkorlayici \| None` | `None` | Test veya özel servis için `(oncul, hipotez) -> dict[str, float]` fonksiyonu. |

**Önemli dönüş alanları:** `durum` (`"GECTI"` \| `"INCELEME_GEREKIR"`), `orijinal_sozcuk`, `duzenlenmis_sozcuk`, `kelime_farki_yuzde`, `dusen_sayilar`, `eklenen_sayilar`, `sayi_eslesme_uyarisi`, `sayi_takaslari`, `kod_uyarisi`, `dusen_kodlar`, `eklenen_kodlar`, `dusen_urller`, `eklenen_urller`, `dusen_alintilar`, `eklenen_alintilar`, `dusen_aylar`, `eklenen_aylar`, `dusen_gunler`, `eklenen_gunler`, `dusen_ozel_adlar`, `eklenen_ozel_adlar`, `olumsuzluk_uyarisi`, `olumsuzluk_baglam_kaydi`, `li_siz_flips`, `kiplik_uyarisi`, `uyarilar` ve etkinse `nli`.

### 2.4 `stilometri_tara(metin: str, baglam: str = "genel") -> tuple[dict[str, Any], list[dict[str, object]]]`

Yalnızca hafif Türkçe stilometri metriklerini (`mattr_50`, `baglac_yogunlugu_100`, `cumle_basi_cesitliligi`, `paragraf_uzunluk_cov`, `ek_cesitliligi_entropi`) ve varsa `P2`/`BILGI` bulgularını döndürür.

### 2.5 `nli_korunum_dogrula(...) -> dict[str, Any]`

```python
nli_korunum_dogrula(
    orijinal: str,
    duzenlenmis: str,
    *,
    model_adi: str = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli",
    celiski_esigi: float = 0.70,
    destek_esigi: float = 0.35,
    skorlayici: NLISkorlayici | None = None,
) -> dict[str, Any]
```

**Dönüş alanları:** `durum` (`"GECTI"` \| `"UYARI"`), `model`, `celiskiler`, `desteksizler`, `cumle_skorlari`.

**Özel NLI skorlayıcı enjeksiyonu örneği:**
```python
from tr_unslop import korunum_dogrula

def sahte_nli(oncul: str, hipotez: str) -> dict[str, float]:
    return {"entailment": 0.90, "contradiction": 0.02, "neutral": 0.08}

sonuc = korunum_dogrula("Sistem hızlandı.", "Uygulama hızlandı.", nli_skorlayici=sahte_nli)
print(sonuc["durum"], sonuc["nli"]["durum"])
```

---

## 3. Alt Düzey Modüller ve Genişletme Arayüzleri

| Modül / Fonksiyon | İmza | Amaç |
| :--- | :--- | :--- |
| `tr_unslop.phrase_scan.kalip_tara` | `(metin: str, baglam: str = "genel") -> list[dict[str, object]]` | Tek kaynak `kaliplar.json` taraması ve kümeleme yükseltmesi |
| `tr_unslop.structure_scan.yapi_tara` | `(metin: str, baglam: str = "genel") -> list[dict[str, object]]` | `-mAktAdIr`, sentaks ve TDK kontrolleri |
| `tr_unslop.rhythm_scan.ritim_tara` | `(metin: str, baglam: str = "genel") -> tuple[dict[str, Any], list[dict[str, object]]]` | Burstiness `CoV`, `TTR` ve kanıtsallık metrikleri |
| `tr_unslop._prose.duz_yazi_gorunumu` | `(metin: str) -> MetinGorunumu` | Ofset-korumalı `norm`, `kodsuz`, `alintisiz`, `duz_yazi`, `urller`, `yer_tutucular` |
| `tr_unslop.morph_backend.varsayilan_cozumleyici` | `(tercih_zeyrek: bool = False) -> BicimbilimCozumleyici` | `KuralTabanliCozumleyici` veya `ZeyrekCozumleyici` döndürür |

### `BicimbilimCozumleyici` Protokolü

```python
from typing import Protocol

class BicimbilimCozumleyici(Protocol):
    def olumsuz_emir_mi(
        self, sozcuk: str, sonraki_sozcuk: str | None = None, cumle_sonu_mu: bool = False
    ) -> bool: ...

    def ad_fiil_mi(
        self, sozcuk: str, sonraki_sozcuk: str | None = None, cumle_sonu_mu: bool = False
    ) -> bool: ...

    def fiilimsi_orani(self, metin: str) -> float: ...
```

---

## 4. CLI Referansı (`tr-unslop` / `python -m tr_unslop`)

| Argüman / Bayrak | Tür / Seçenekler | Varsayılan | Açıklama |
| :--- | :--- | :--- | :--- |
| `dosyalar` (konumsal) | `dosya1 [dosya2 ...]` | — | Bir veya daha fazla UTF-8 dosya yolu (`--metin`/`--dosya` ile birlikte kullanılamaz). |
| `--metin` | `str` | — | Doğrudan taranacak metin (`--dosya` ile karşılıklı dışlayıcı). |
| `--dosya` | `str` | — | Tek UTF-8 dosya yolu. Hiçbiri verilmezse `stdin` okunur. |
| `--baglam` | `genel\|blog\|sosyal-medya\|teknik\|kurumsal\|akademik\|edebi` | `genel` | Yazım bağlamı (register). |
| `--format` | `markdown\|json` | `markdown` | Çoklu dosyada JSON çıktısı liste (`[{"dosya": ..., ...}]`) döner. |
| `--karsilastir` | `str` | `None` | Korunum kontrolü için orijinal UTF-8 dosya yolu. |
| `--bicimbilim` | bayrak | `False` | Korunum kontrolünde Zeyrek biçimbilimini etkinleştirir. |
| `--nli` | bayrak | `False` | Korunum kontrolünde SummaC-ZS NLI denetimini etkinleştirir. |
| `--nli-model` | `str` | `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` | Kullanılacak Hugging Face NLI model adı. |
| `--kati` | bayrak | `False` | Katı CI kapısı: puan `> 20`, `P0 > 0` veya korunum `!= "GECTI"` ise çıkış kodu `1`. |

### Çıkış Kodları

- **`0`:** Başarılı (`--kati` kapalıysa her zaman; açıksa tüm dosyalar geçti).
- **`1`:** `--kati` modunda en az bir dosyada eşik aşıldı veya korunum uyarısı çıktı.
- **`2`:** Geçersiz argüman, okunamayan dosya (bulunamadı, klasör, UTF-8 değil) veya eksik isteğe bağlı paket. Neden `stderr`e yazılır.

### Yaygın Kullanım Örnekleri

```bash
# Tek dosya, Markdown rapor
tr-unslop --dosya taslak.md --baglam blog

# stdin üzerinden JSON çıktısı
cat taslak.txt | tr-unslop --baglam teknik --format json

# Çoklu dosya CI / pre-commit kapısı
tr-unslop --kati yazi1.md yazi2.md

# Korunum + isteğe bağlı NLI ve biçimbilim
tr-unslop --dosya cikti.txt --karsilastir girdi.txt --bicimbilim --nli --kati
```

---

## 5. Hata Türleri ve Ajan Entegrasyonu

- **`ValueError`:** Geçersiz `--baglam` / `baglam` değeri verildiğinde fırlatılır.
- **`ImportError`:** `--bicimbilim` veya `--nli` seçildiğinde ilgili opsiyonel paket (`zeyrek` veya `transformers`+`torch`) kurulu değilse kurulum yönergesiyle birlikte fırlatılır.
- **Google ADK `SkillToolset`:**
  ```python
  from google.adk.skills import load_skill_from_dir
  from google.adk.tools.skill_toolset import SkillToolset

  skill = load_skill_from_dir("./tr-unslop")
  toolset = SkillToolset(skills=[skill])
  ```
- **`pre-commit` (`.pre-commit-config.yaml`):**
  ```yaml
  repos:
    - repo: https://github.com/mustafacannacak-ux/tr-unslop
      rev: v0.6.1
      hooks:
        - id: tr-unslop
  ```
