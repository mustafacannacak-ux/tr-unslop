#!/usr/bin/env python3
"""2022 öncesi gerçek Türkçe insan derlemi toplayıcı (kör değerlendirme için).

İki açık lisanslı kaynaktan yalnızca `2022-11-01` (ChatGPT öncesi) tarihli
Türkçe metinleri indirir:
  1. Türkçe Vikipedi API (`tr.wikipedia.org/w/api.php`, `rvstart=2022-10-31T23:59:59Z`)
     — lisans: CC BY-SA 4.0, her kayıt `revid`, `tarih` ve `url` taşır.
  2. OpenAlex API (`api.openalex.org`, `language:tr`, `publication_year:2015-2021`)
     — açık erişim akademik özetleri, `openalex_id`, `doi` ve `yil` taşır.

İsteğe bağlı `--model-jsonl` parametresiyle dışarıdan toplanmış çoklu-LLM
çıktıları da (`{"id": "...", "baglam": "...", "etiket": "model", "metin": "...", "kaynak": "..."}`)
derleme eklenebilir.
"""

from __future__ import annotations

import argparse
import html
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request
from typing import Any

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from tr_unslop._prose import sozcukler, utf8_konsol_ayarla  # noqa: E402

USER_AGENT = "tr-unslop-research-corpus/0.6 (+https://github.com/mustafacannacak-ux/tr-unslop)"

VIKI_KONULARI: list[tuple[str, str]] = [
    ("İstanbul", "genel"),
    ("Ankara", "genel"),
    ("İzmir", "genel"),
    ("Bursa", "genel"),
    ("Kapadokya", "genel"),
    ("Efes", "genel"),
    ("Göbeklitepe", "genel"),
    ("Türkçe", "genel"),
    ("Osmanlı İmparatorluğu", "genel"),
    ("Cumhuriyet", "genel"),
    ("Yunus Emre", "edebi"),
    ("Orhan Pamuk", "edebi"),
    ("Yaşar Kemal", "edebi"),
    ("Sabahattin Ali", "edebi"),
    ("Nazım Hikmet", "edebi"),
    ("Algoritma", "teknik"),
    ("İşletim sistemi", "teknik"),
    ("Veritabanı", "teknik"),
    ("Bilgisayar ağı", "teknik"),
    ("Kriptografi", "teknik"),
    ("Derleyici", "teknik"),
    ("Yapay sinir ağları", "teknik"),
    ("Transistör", "teknik"),
    ("Elektrik devresi", "teknik"),
    ("Termodinamik", "teknik"),
    ("Kuantum mekaniği", "teknik"),
    ("Fotosentez", "akademik"),
    ("Hücre bölünmesi", "akademik"),
    ("İklim değişikliği", "genel"),
    ("Yenilenebilir enerji", "teknik"),
    ("Ekonomi", "kurumsal"),
    ("Merkez bankası", "kurumsal"),
    ("Enflasyon", "kurumsal"),
    ("Pazarlama", "kurumsal"),
    ("Lojistik", "kurumsal"),
    ("Muhasebe", "kurumsal"),
]


def _json_get(url: str, timeout: int = 20) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _wikitext_temizle(wikitext: str) -> list[str]:
    """Viki işaretlerini temizleyip 75-240 sözcüklü düz yazı paragraflarını döndürür."""
    # Şablon, kaynak, HTML yorumu ve tablo temizliği (basit iteratif)
    t = re.sub(r"<!--.*?-->", " ", wikitext, flags=re.DOTALL)
    t = re.sub(r"<ref[^>]*>.*?</ref>", " ", t, flags=re.DOTALL | re.IGNORECASE)
    t = re.sub(r"<ref[^/>]*/>", " ", t, flags=re.IGNORECASE)
    t = re.sub(r"\{\|.*?\|\}", " ", t, flags=re.DOTALL)
    for _ in range(6):
        yeni = re.sub(r"\{\{[^{}]*\}\}", " ", t)
        if yeni == t:
            break
        t = yeni
    t = re.sub(r"\[\[(?:Dosya|File|Resim|Kategori|Category):[^\]]*\]\]", " ", t, flags=re.IGNORECASE)
    t = re.sub(r"\[\[[^|\]]*\|([^\]]+)\]\]", r"\1", t)
    t = re.sub(r"\[\[([^\]]+)\]\]", r"\1", t)
    t = re.sub(r"\[https?://\S+\s+([^\]]+)\]", r"\1", t)
    t = re.sub(r"\[https?://\S+\]", " ", t)
    t = re.sub(r"'{2,}", "", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t)

    paragraflar: list[str] = []
    for blok in re.split(r"\n\s*\n", t):
        temiz = re.sub(r"\s+", " ", blok).strip()
        if not temiz or temiz.startswith(("=", "*", "#", "|", "!", ":")):
            continue
        if "{" in temiz or "}" in temiz or "|" in temiz:
            continue
        if temiz.endswith(":"):
            continue
        sc = len(sozcukler(temiz))
        if 75 <= sc <= 240:
            paragraflar.append(temiz)
    return paragraflar


def vikipedi_topla(hedef: int = 24) -> list[dict[str, Any]]:
    """Türkçe Vikipedi'den 2022-11-01 öncesi revizyonları çeker."""
    kayitlar: list[dict[str, Any]] = []
    for idx, (baslik, baglam) in enumerate(VIKI_KONULARI):
        if len(kayitlar) >= hedef:
            break
        params = urllib.parse.urlencode(
            {
                "action": "query",
                "format": "json",
                "formatversion": "2",
                "prop": "revisions",
                "titles": baslik,
                "rvprop": "ids|timestamp|content",
                "rvslots": "main",
                "rvstart": "2022-10-31T23:59:59Z",
                "rvlimit": "1",
                "redirects": "1",
            }
        )
        url = f"https://tr.wikipedia.org/w/api.php?{params}"
        try:
            veri = _json_get(url)
            pages = veri.get("query", {}).get("pages", [])
            if not pages or pages[0].get("missing"):
                continue
            page = pages[0]
            revs = page.get("revisions", [])
            if not revs:
                continue
            rev = revs[0]
            ts = str(rev.get("timestamp", ""))
            if ts >= "2022-11-01":
                continue
            icerik = rev.get("slots", {}).get("main", {}).get("content", "")
            pars = _wikitext_temizle(icerik)
            if not pars:
                continue
            secili = pars[0]
            revid = rev["revid"]
            sayfa_url = f"https://tr.wikipedia.org/w/index.php?oldid={revid}"
            kayitlar.append(
                {
                    "id": f"viki_{len(kayitlar)+1:02d}",
                    "baglam": baglam,
                    "etiket": "insan",
                    "metin": secili,
                    "kaynak": "tr.wikipedia.org (pre-2022)",
                    "baslik": page.get("title", baslik),
                    "tarih": ts[:10],
                    "revid": revid,
                    "url": sayfa_url,
                    "lisans": "CC BY-SA 4.0",
                }
            )
        except Exception as exc:  # pragma: no cover - ağ hatalarına karşı güvenli geçiş
            print(f"[vikipedi atlandı] {baslik}: {exc}", file=sys.stderr)
            continue
    return kayitlar


def _inverted_index_coz(inv: dict[str, list[int]] | None) -> str:
    if not inv:
        return ""
    pozisyonlar: list[tuple[int, str]] = []
    for kelime, idxs in inv.items():
        for i in idxs:
            pozisyonlar.append((i, kelime))
    pozisyonlar.sort(key=lambda x: x[0])
    return re.sub(r"\s+", " ", " ".join(k for _, k in pozisyonlar)).strip()


def _turkce_ozet_mi(metin: str) -> bool:
    """Kısa Türkçe karakter ve işlev sözcüğü kontrolü."""
    kucuk = metin.lower()
    tr_harf_say = sum(1 for c in kucuk if c in "çğıöşü")
    islev_var = sum(
        1 for w in ("ve", "ile", "bir", "olarak", "bu", "için", "olan")
        if re.search(rf"\b{w}\b", kucuk)
    )
    return tr_harf_say >= 6 and islev_var >= 3


def openalex_topla(hedef: int = 12) -> list[dict[str, Any]]:
    """OpenAlex'ten 2015-2021 arası Türkçe akademik özetler çeker."""
    kayitlar: list[dict[str, Any]] = []
    params = urllib.parse.urlencode(
        {
            "filter": "language:tr,publication_year:2015-2021,has_abstract:true",
            "per-page": "50",
            "select": "id,doi,title,publication_year,abstract_inverted_index,primary_location",
            "sort": "cited_by_count:desc",
        }
    )
    url = f"https://api.openalex.org/works?{params}"
    try:
        veri = _json_get(url)
    except Exception as exc:  # pragma: no cover
        print(f"[openalex atlandı]: {exc}", file=sys.stderr)
        return kayitlar

    for eser in veri.get("results", []):
        if len(kayitlar) >= hedef:
            break
        ozet = _inverted_index_coz(eser.get("abstract_inverted_index"))
        if not ozet or not _turkce_ozet_mi(ozet):
            continue
        sc = len(sozcukler(ozet))
        if not (65 <= sc <= 260):
            continue
        yil = eser.get("publication_year")
        if not isinstance(yil, int) or yil >= 2022:
            continue
        doi = eser.get("doi")
        oa_id = eser.get("id", "")
        lisans = None
        if isinstance(eser.get("primary_location"), dict):
            lisans = eser["primary_location"].get("license")
        kayitlar.append(
            {
                "id": f"oa_{len(kayitlar)+1:02d}",
                "baglam": "akademik",
                "etiket": "insan",
                "metin": ozet,
                "kaynak": "openalex.org (2015-2021)",
                "baslik": (eser.get("title") or "").strip()[:140],
                "tarih": str(yil),
                "openalex_id": oa_id,
                "doi": doi,
                "url": doi or oa_id,
                "lisans": lisans or "open-metadata",
            }
        )
    return kayitlar


def main(argv: list[str] | None = None) -> int:
    utf8_konsol_ayarla()
    parser = argparse.ArgumentParser(description="2022 öncesi Türkçe kör derlem oluşturucu.")
    parser.add_argument("--viki-hedef", type=int, default=22)
    parser.add_argument("--oa-hedef", type=int, default=12)
    parser.add_argument("--model-jsonl", type=str, default=None, help="Harici model çıktıları JSONL.")
    parser.add_argument(
        "--cikti",
        type=str,
        default=str(KOK / "evals" / "kor_derlem.json"),
    )
    args = parser.parse_args(argv)

    viki = vikipedi_topla(hedef=args.viki_hedef)
    oa = openalex_topla(hedef=args.oa_hedef)
    kayitlar = viki + oa

    if args.model_jsonl:
        with open(args.model_jsonl, encoding="utf-8") as fh:
            for satir in fh:
                s = satir.strip()
                if s:
                    kayitlar.append(json.loads(s))

    hedef_yol = pathlib.Path(args.cikti)
    hedef_yol.write_text(json.dumps(kayitlar, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Yazıldı: {hedef_yol} (viki={len(viki)}, openalex={len(oa)}, toplam={len(kayitlar)})")
    return 0 if len(viki) + len(oa) >= 20 else 1


if __name__ == "__main__":
    raise SystemExit(main())
