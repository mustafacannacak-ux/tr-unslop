---
name: tr-unslop
description: Türkçe metinlerdeki Yapay Zekâ Türkçesini (AI-slop), çeviri kokusunu ve TDK hatalarını tespit edip doğal, akıcı insan Türkçesine dönüştürür. Blog, sosyal medya, teknik doküman, kurumsal yazı, akademik metin ve edebî anlatılarda çalışır.
license: MIT
compatibility: Python 3.10+ (sıfır harici bağımlılık); Claude Code, Antigravity, Cursor, Codex ve Google ADK SkillToolset uyumlu
metadata:
  dil: tr
  surum: "0.4.0"
---

# tr-unslop

Türkçe metinlerdeki yapay zekâ izlerini, çeviri kokusunu ve TDK hatalarını **bağlama (register) duyarlı** olarak temizleyen, **deterministik Python tarayıcıları + editoryal yeniden kurulum** mimarili açık kaynak Agent Skill.

İşleme başlamadan önce ilgili komutu (`references/komutlar/`) ve bağlam profilini (`presets/`) aç. Tüm düzenleme ve onarımlarda [çekirdek sözleşme](references/cekirdek-sozlesme.md) geçerlidir.

## Komut Yönlendirme

| Kullanıcı İsteği | Komut Dosyası |
| :--- | :--- |
| `onar`, metni doğallaştır, insanileştir, AI izini sil | [references/komutlar/onar.md](references/komutlar/onar.md) |
| `temizle`, yalnızca sorunlu yerlere nokta atışı dokun | [references/komutlar/temizle.md](references/komutlar/temizle.md) |
| `denetle`, sadece raporla, metni değiştirme | [references/komutlar/denetle.md](references/komutlar/denetle.md) |
| `yaz`, sıfırdan doğal Türkçe üret | [references/komutlar/yaz.md](references/komutlar/yaz.md) |
| `uslup`, verdiğim örneklerin sesini öğren | [references/komutlar/uslup.md](references/komutlar/uslup.md) |

## Bağlam (Register) Profilleri

Her Türkçe metin aynı üslupla yazılmaz. Önce uygun profili seç:

- `blog` → [presets/blog-deneme.md](presets/blog-deneme.md)
- `sosyal-medya` → [presets/sosyal-medya.md](presets/sosyal-medya.md)
- `teknik` → [presets/teknik-dokuman.md](presets/teknik-dokuman.md)
- `kurumsal` → [presets/kurumsal.md](presets/kurumsal.md)
- `akademik` → [presets/akademik-resmi.md](presets/akademik-resmi.md)
- `edebi` → [presets/edebi-anlati.md](presets/edebi-anlati.md)

## Referans Haritası

- Sözlük (Katman 1–3 AI-Türkçesi ve çeviri kalıpları): [references/ai-turkcesi-sozlugu.md](references/ai-turkcesi-sozlugu.md)
- Sözdizimi, ulaç sistemi, `-mAktAdIr` ve TDK kuralları: [references/sentaks-ve-tdk.md](references/sentaks-ve-tdk.md)
- Korunum kontrolü ve yer tutucu kuralları: [references/olgusal-sadakat.md](references/olgusal-sadakat.md)
- 40 puanlık Türkçe değerlendirme rubriği: [references/rubrik.md](references/rubrik.md)
- Öncesi/sonrası örnek çiftleri: [ornekler/once-sonra-ornekler.md](ornekler/once-sonra-ornekler.md)

## Deterministik Kapılar (Tier-0)

Ajan başka bir proje klasöründe çalışıyor olabilir. Bu yüzden `<SKILL_DIZINI>` yer tutucusunu bu `SKILL.md` dosyasının bulunduğu dizinin **tam yolu** ile değiştir:

```bash
# Paket kuruluysa:
tr-unslop --dosya girdi.txt --baglam blog --format markdown
tr-unslop --dosya cikti.txt --baglam blog --karsilastir girdi.txt --kati

# Paket kurulu değilse (herhangi bir çalışma dizininden):
python "<SKILL_DIZINI>/tr_unslop/cli.py" --dosya girdi.txt --baglam blog --format markdown
python "<SKILL_DIZINI>/tr_unslop/cli.py" --dosya cikti.txt --baglam blog --karsilastir girdi.txt --kati
```

Hedef: **`slop_puani <= 20`**, **`P0 == 0`**, **`derece == "GECTI"`** ve **`korunum.durum == "GECTI"`**. En fazla 2 düzeltme turu yap; ardından iddia iddia karşılaştırma ve silme testini uygula.

## İddia İddia Karşılaştırma (Anlamsal Öz-Denetim)

Deterministik `validate_preservation` kontrolü regex tabanlıdır; **`GECTI` sonucu anlamın %100 korunduğunu garanti etmez.** Her yeniden yazım sonunda orijinal ve yeni metni yan yana koyup şu üç soruyu cevapla:

1. **Yeni iddia var mı?** Kaynakta geçmeyen bir olay, sebep, sonuç, nesne veya ölçüm eklendi mi? Varsa sil.
2. **Kim neyi yaptı / kutup korundu mu?** Özne, nesne, olumsuzluk ve ihtiyat kipliği (`-ebilir`, `muhtemelen`, `yaklaşık`) aynı mı?
3. **Kısaltma bilgi düşürdü mü?** Silinen tek şey dolgu ve klişe mi, yoksa gerçek bir olgu da gitti mi?

## Temel Kurallar

1. **Önce cümle mimarisi:** Eş anlamlı kelime değiştirmek çeviri kokusunu silmez; sağa dallanan İngilizce iskeleti sola dallanan, ulaçlı doğal Türkçeye çevir.
2. **Olgusal sadakat:** Kaynakta olmayan hiçbir sayı, tarih, özel ad, olay, nesne veya nedensellik ekleme. Eksik bilgi varsa `[SOMUT VERİ: ...]` yer tutucusu bırak.
3. **Bağlam adaleti:** Akademik metindeki `-mAktAdIr` / `bu bağlamda` ve teknik metindeki yerleşik terimler (`derinlemesine savunma`, `DC-DC dönüştürücü`) hata sayılmaz.
4. **Kod ve alıntı muafiyeti:** Kod bloklarına, satır içi koda ve dengeli tırnak içindeki doğrudan alıntılara (`>= 4` sözcük) stilistik müdahale yapma. `"AI"`, `"YZ"` gibi kısa terim tırnakları arasındaki metin normal taranır.
