#!/usr/bin/env python3
"""Anthropic eklenti dizinine gönderilen, kod içermeyen `claude-dizini/` klasörünü üretir.

Dizin, doğrulanmamış kuruluşlardan betik kabul etmez. Bu paket yalnızca Markdown,
JSON ve simge taşır; kural metinleri ana depodan kopyalanır, elle düzenlenmez.
`claude-dizini/skills/tr-unslop/SKILL.md` ise bu dosyadaki metinden yazılır.

Dizin, web adresi ya da kod bloğu taşıyan paketlerin güncellemelerini otomatik kabul
etmez. Bu yüzden pakette ikisi de bulunmaz; kaynaklar GitHub depo adıyla anılır.
"""

from __future__ import annotations

import json
import pathlib
import re

KOK = pathlib.Path(__file__).resolve().parent.parent
HEDEF = KOK / "claude-dizini"
BECERI = "skills/tr-unslop"

SKILL = """---
name: tr-unslop
description: Türkçe metinde yapay duran kalıpları, çeviri kokan cümleleri ve TDK yazım hatalarını bulur; istenirse metni bilgisini değiştirmeden düzeltir. Kullanıcı Türkçe bir yazıyı doğallaştırmak, düzeltmek veya denetletmek istediğinde kullan.
license: MIT
---

# tr-unslop

Türkçe bir metni, içindeki bilgiyi değiştirmeden doğal okunur hâle getirir.

## Ne istendiğini belirle

| İstek | Yapılacak |
| :--- | :--- |
| "Onar", "düzelt", "doğallaştır" | Metnin tamamını aşağıdaki adımlarla yeniden yaz. |
| "Temizle", "az dokun" | Yalnızca sorunlu cümleleri değiştir, kalanları aynen bırak. |
| "Denetle", "raporla" | Metne dokunma, bulguları listele. |
| "Yaz" | Verilen bilgilerle sıfırdan yaz, sonra 2. ve 4. adımı kendi metnine uygula. |

## Adımlar

1. **Yazı türünü seç** ve ilgili profili oku: [blog](presets/blog-deneme.md), [sosyal medya](presets/sosyal-medya.md), [teknik](presets/teknik-dokuman.md), [kurumsal](presets/kurumsal.md), [akademik](presets/akademik-resmi.md), [edebî](presets/edebi-anlati.md). Tür belli değilse metinden çıkar, karışıksa sor.
2. **Kalıpları ara.** [Sözlükteki](references/ai-turkcesi-sozlugu.md) kalıpları metinde tek tek kontrol et. `P0` her zaman düzeltilir, `P1` çoğunlukla düzeltilir, `P2` ancak birkaçı bir aradaysa sorundur, `BILGI` o yazı türünde olağandır.
3. **Cümleleri düzelt.** [Cümle yapısı ve yazım kurallarını](references/sentaks-ve-tdk.md) uygula. Bir klişeyi başka bir klişeyle değiştirme; çoğu zaman yalın fiil yeterlidir.
4. **Bilgiyi karşılaştır.** Eski ve yeni metni yan yana koyup aşağıdaki listeyi denetle. Fark varsa eski metindekine dön.
5. **Teslim et.** Düzeltilmiş metni ver, ardından önemli değişiklikleri birkaç maddede açıkla.

## Değişmemesi gerekenler

- Sayılar, yüzdeler, birimler, tarihler, ay ve gün adları
- Kişi, kurum, yer ve ürün adları
- Bağlantılar, kod ve doğrudan alıntılar
- Olumsuzluk: "artmadı" ile "arttı" karışmasın, olumsuzluk başka özneye kaymasın
- Olasılık ve ihtiyat: "artırabilir" ile "artırır" aynı şey değildir

Kaynakta olmayan sayı, örnek, neden ya da kişisel anı ekleme. Okurun arayacağı bir bilgi eksikse yerine `[SOMUT VERİ: ne gerekiyor?]` yaz ve kullanıcıya söyle.

## Rapor biçimi

Yalnızca denetim istendiğinde her bulgu için şunları ver: metindeki ifade, düzeyi (`P0`, `P1`, `P2`), neden sorunlu olduğu ve önerin. Sorun yoksa bunu açıkça söyle, bulgu uydurma.

## Sınırlar

- Bu sürümde otomatik tarayıcı ve puan yoktur. Kontrolü sen okuyarak yaparsın; kullanıcıya sayısal bir puan verme.
- Bir metni kimin ya da neyin yazdığını tahmin etme. Bulgular yalnızca üsluba ilişkindir.
"""

README = """# tr-unslop

Türkçe metinde yapay duran kalıpları, çeviri kokan cümleleri ve TDK yazım hatalarını bulan bir skill. İstenirse metni düzeltir ve sayıların, adların, olumsuzlukların değişmediğini kontrol eder.

## Kullanım

Claude'a şunlardan birini söyleyin:

- "Bu blog yazısını tr-unslop ile onar."
- "Bu e-postaya az dokunarak temizle."
- "Bu metni denetle, değiştirme."

## İçindekiler

- 42 kalıplık sözlük
- Cümle yapısı ve TDK yazım kuralları
- Altı yazı türü için ayarlar: blog, sosyal medya, teknik, kurumsal, akademik, edebî

## Sınırlar

Bu eklenti yalnızca yönergelerden oluşur, kod çalıştırmaz. Kontrolü Claude metni okuyarak yapar, bu yüzden sonuç her seferinde aynı olmayabilir. Yapay zekâ dedektörü değildir.

Aynı metne her zaman aynı puanı veren tarayıcı, GitHub'daki mustafacannacak-ux/tr-unslop deposunda bulunur.

## Lisans

MIT. Uyarlanan kuralların kaynağı `THIRD_PARTY_NOTICES.md` dosyasındadır.
"""


def paket() -> dict[str, str | bytes]:
    """Klasördeki her dosyanın yolunu ve içeriğini döndürür."""

    def oku(yol: str) -> str:
        return (KOK / yol).read_text(encoding="utf-8")

    sozluk = re.sub(r"(?m)^> .*\n", "", oku("references/ai-turkcesi-sozlugu.md")).replace("\n\n\n", "\n\n")
    eklenti = json.loads(oku(".claude-plugin/plugin.json"))
    eklenti["description"] = (
        "Türkçe metinde yapay duran kalıpları, çeviri kokan cümleleri ve TDK yazım hatalarını "
        "bulup düzelten yönergeler. Kod çalıştırmaz."
    )
    for alan in ("homepage", "repository"):
        del eklenti[alan]
    del eklenti["author"]["url"]
    dosyalar: dict[str, str | bytes] = {
        ".claude-plugin/plugin.json": json.dumps(eklenti, ensure_ascii=False, indent=2) + "\n",
        ".claude-plugin/icon.png": (KOK / ".claude-plugin/icon.png").read_bytes(),
        "README.md": README,
        "LICENSE": oku("LICENSE"),
        "THIRD_PARTY_NOTICES.md": _bildirim(oku("THIRD_PARTY_NOTICES.md")),
        f"{BECERI}/SKILL.md": SKILL,
        f"{BECERI}/references/ai-turkcesi-sozlugu.md": sozluk,
        f"{BECERI}/references/sentaks-ve-tdk.md": oku("references/sentaks-ve-tdk.md"),
    }
    for yol in sorted((KOK / "presets").glob("*.md")):
        dosyalar[f"{BECERI}/presets/{yol.name}"] = yol.read_text(encoding="utf-8").replace(
            "`tr-unslop` tarafından `BILGI` olarak işaretlenir", "`BILGI` sayılır"
        )
    return dosyalar


def _bildirim(metin: str) -> str:
    """Vikipedi ve Python dosyası atıflarını, web adreslerini ve kod çitlerini çıkarır."""
    metin = re.sub(r"<https://github\.com/([^>]+)>", r"GitHub, \1", metin)
    metin = re.sub(r"```(?:text)?\n", "", metin)
    return (
        metin.split("## Türkçe Vikipedi")[0]
        .replace(
            "`references/sentaks-ve-tdk.md`, `references/olgusal-sadakat.md`, `presets/` ve "
            "`tr_unslop/structure_scan.py` içindeki",
            "`references/sentaks-ve-tdk.md` ve `presets/` içindeki",
        )
        .rstrip()
        + "\n"
    )


def main() -> int:
    dosyalar = paket()
    for eski in sorted(HEDEF.rglob("*")) if HEDEF.exists() else []:
        if eski.is_file() and eski.relative_to(HEDEF).as_posix() not in dosyalar:
            print(f"Uyarı: pakette olmayan dosya: {eski.relative_to(KOK)}")
    for yol, icerik in dosyalar.items():
        hedef = HEDEF / yol
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_bytes(icerik if isinstance(icerik, bytes) else icerik.encode("utf-8"))
    print(f"Üretildi: {HEDEF.relative_to(KOK)} ({len(dosyalar)} dosya)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
