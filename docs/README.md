# tr-unslop Dokümantasyon Merkezi

`tr-unslop` (`v0.6.2`) için mimari açıklamalar, Python/CLI API referansı, akademik kaynakça ve yazdırılabilir PDF teknik rapor bu dizinde toplanır.

## Hızlı Erişim

| Belge | İçerik |
| :--- | :--- |
| **[tr-unslop-teknik-rapor.pdf](tr-unslop-teknik-rapor.pdf)** | 4 sayfalık monokrom A4 teknik not (LaTeX/booktabs düzeni, ince çizgili SVG diyagramı, denklemler, kör ölçüm ve kaynakça) |
| **[NASIL-CALISIR.md](NASIL-CALISIR.md)** | İki katmanlı hibrit mimari, ortak metin görünümü, 4 tarayıcı motoru, puanlama matematiği ve katmanlı korunum |
| **[API-REFERANSI.md](API-REFERANSI.md)** | Üst/alt düzey Python API imzaları, dönüş şemaları, CLI bayrakları, çıkış kodları ve özel eklenti protokolleri |
| **[GELISTIRME.md](GELISTIRME.md)** | Klasör yapısı, testler, ölçüm setleri, PyPI yayını ve Google ADK kullanımı |
| **[REFERANSLAR.md](REFERANSLAR.md)** | Akademik makaleler, Türkçe NLP kaynakları, açık derlemler ve `tr-unslop` modül eşleşmeleri |
| **[referanslar.bib](referanslar.bib)** | BibTeX biçiminde doğrulanmış kaynakça kayıtları (`../CITATION.cff` ile birlikte) |
| **[URUN-ILKELERI.md](URUN-ILKELERI.md)** | Yanlış pozitif adaleti, bağlam duyarlılığı ve sıfır bağımlılık ilkeleri |
| **[../ornekler/once-sonra-ornekler.md](../ornekler/once-sonra-ornekler.md)** | 6 bağlam için kaynak bilgisine sadık öncesi/sonrası örnek çiftleri |
| **[../SKILL.md](../SKILL.md)** | Agent Skill (`agentskills.io`) giriş noktası ve FActScore atomik iddia protokolü |

## PDF Teknik Raporu Yeniden Üretmek

```bash
python docs/teknik_rapor_uret.py
```

Betik sıfır harici Python bağımlılığıyla çalışır; temiz A4 HTML+CSS ve vektörel SVG diyagramını yerel Edge veya Chrome headless üzerinden `docs/tr-unslop-teknik-rapor.pdf` olarak derler.
