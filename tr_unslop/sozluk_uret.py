#!/usr/bin/env python3
"""`tr_unslop/veri/kaliplar.json` dosyasından `references/ai-turkcesi-sozlugu.md` üretir."""

from __future__ import annotations

import json
import pathlib

KOK = pathlib.Path(__file__).resolve().parent.parent
JSON_YOLU = pathlib.Path(__file__).resolve().parent / "veri" / "kaliplar.json"
MD_YOLU = KOK / "references" / "ai-turkcesi-sozlugu.md"

KATMAN_BASLIKLARI = {
    1: "## Katman 1 — Yüksek Güvenilirlikli AI İfşaları (`P0`)",
    2: "## Katman 2 — Bürokratik ve Çeviri Bağlaçları (Akademikte `BILGI`)",
    3: "## Katman 3 — Yumuşak / Kümeleme Duyarlı Kalıplar ve Plaza İfadeleri",
}


def markdown_uret() -> str:
    kaliplar = json.loads(JSON_YOLU.read_text(encoding="utf-8"))
    satirlar = [
        "# Yapay Zekâ Türkçesi (AI-Slop) Sözlüğü",
        "",
        "> Bu dosya **`tr_unslop/veri/kaliplar.json`** tek kaynağından otomatik üretilmiştir.",
        "> Değişiklik için JSON dosyasını güncelleyip `python -m tr_unslop.sozluk_uret` çalıştırın.",
        "",
    ]
    for katman in (1, 2, 3):
        satirlar.append(KATMAN_BASLIKLARI[katman])
        satirlar.append("")
        satirlar.append("| Kural Kimliği | Varsayılan | Akademik | Örnek Kalıp | Öneri |")
        satirlar.append("| :--- | :---: | :---: | :--- | :--- |")
        for k in kaliplar:
            if k["katman"] != katman:
                continue
            akad = k["akademik_ciddiyet"] or k["ciddiyet"]
            satirlar.append(
                f"| `{k['kural_kimligi']}` | `{k['ciddiyet']}` | `{akad}` | "
                f"`{k['ornek_kalip']}` | {k['oneri']} |"
            )
        satirlar.append("")
    return "\n".join(satirlar)


def main() -> int:
    MD_YOLU.write_text(markdown_uret(), encoding="utf-8")
    print(f"Güncellendi: {MD_YOLU}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
