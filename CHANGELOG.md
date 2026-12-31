# Değişiklik Günlüğü (CHANGELOG)

## [Yayımlanmamış]

- Dizin paketinden web adresleri ve kod çiti çıkarıldı; dizin bunları içeren güncellemeleri otomatik kabul etmiyor.

## [0.6.2] - 2026-12-31

- Dört yeni yumuşak kalıp: `baştan uca optimize …`, `bu yolculukta bize …`, `vazgeçilmez bir parçası`, `yeni ufuklar aç…`.
- `X değil; aksine Y` karşıtlığı ile kurumsal, blog ve sosyal medya metinlerinde art arda 3 edilgen cümle `P2` olarak bildirilir.
- `dönüştürücü tabanlı`, `dönüştürücü mimarisi` gibi yapay zekâ terimleri yanlış alarm vermez.
- `hersey`, `suan`, `pekcok`, `hic bir` gibi Türkçe karaktersiz yazım hataları da yakalanır.
- Anthropic eklenti dizini için kod içermeyen `claude-dizini/` paketi eklendi.

## [0.6.1] - 2026-12-31

- Dosya bulunamadığında, klasör verildiğinde, dosya UTF-8 olmadığında veya isteğe bağlı paket eksik olduğunda hata dökümü yerine kısa bir mesaj gösterilir; çıkış kodu `2` olur.
- Baştaki UTF-8 BOM işareti yok sayılır; Not Defteri ile kaydedilen dosyalarda ilk satırın sütunu kaymaz.
- Claude Code eklentisi olarak kurulabilir: `/plugin install tr-unslop --marketplace mustafacannacak-ux/tr-unslop`.
- Kaynakçaya Monroe vd. (2008) ve Covington ile McFall (2010) eklendi.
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
