# Değişiklik Günlüğü (CHANGELOG)

## [Yayımlanmamış]

- `yucezerey/turkish-anti-ai-skill` projesinden uyarlanan kurallar açıkça belirtildi, lisans bildirimi `THIRD_PARTY_NOTICES.md` dosyasına eklendi.
- Bu projenin anlatımına çok yakın kalan kural ve örnekler yeniden yazıldı.

## [0.6.0] - 2026-12-31

İlk herkese açık sürüm.

- **Tarayıcı:** yapay zekâ klişeleri, çeviri kokan cümleler, ritim ve TDK yazım hataları için 0-100 arası puan, satır/sütun konumu ve öneri.
- **Yazı türleri:** `genel`, `blog`, `sosyal-medya`, `teknik`, `kurumsal`, `akademik` ve `edebi`.
- **Korunum denetimi:** düzeltilen metinde sayı, tarih, özel ad, kod, alıntı, olumsuzluk ve olasılık ifadelerinin değişip değişmediğini karşılaştırır.
- **Agent Skill:** `onar`, `temizle`, `denetle`, `yaz` ve `uslup` komutları.
- **Komut satırı ve Python API:** çoklu dosya, JSON çıktı, `--kati` CI kapısı ve `pre-commit` kancası.
- **İsteğe bağlı katmanlar:** `[morph]` (Zeyrek biçimbilim) ve `[nli]` (çelişki denetimi).
- **Ölçüm setleri:** sentetik regresyon derlemi ile 34 insan ve 24 yapay zekâ metninden oluşan karşılaştırma derlemi.
