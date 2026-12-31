#!/usr/bin/env python3
"""tr-unslop anayasal değerlendirme (eval) koşucusu.

Tüm pozitif (yakalanması gereken AI-slop), negatif (temiz insan Türkçesi),
korunum kontrolü ve SKILL.md sözleşme kapılarını çalıştırır.
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from tr_unslop.cli import analiz_et  # noqa: E402
from tr_unslop.phrase_scan import kaliplari_yukle  # noqa: E402
from tr_unslop.validate_preservation import korunum_dogrula  # noqa: E402


def eval_pozitif() -> list[str]:
    hatalar: list[str] = []
    veriler = json.loads((KOK / "evals" / "pozitif_ornekler.json").read_text(encoding="utf-8"))
    for v in veriler:
        sonuc = analiz_et(v["metin"], baglam=v["baglam"])
        kimlikler = {b["kural_kimligi"] for b in sonuc["bulgular"]}
        if sonuc["slop_puani"] < v["min_puan"]:
            hatalar.append(
                f"[POZITIF:{v['ad']}] Beklenen min puan {v['min_puan']}, alınan {sonuc['slop_puani']}"
            )
        for kural in v["zorunlu_kurallar"]:
            if kural not in kimlikler:
                hatalar.append(
                    f"[POZITIF:{v['ad']}] Beklenen kural tetiklenmedi: {kural} (bulunanlar: {sorted(kimlikler)})"
                )
    print(f"Pozitif örnekler: {len(veriler)} kontrol edildi.")
    return hatalar


def eval_negatif() -> list[str]:
    hatalar: list[str] = []
    veriler = json.loads((KOK / "evals" / "negatif_ornekler.json").read_text(encoding="utf-8"))
    for v in veriler:
        sonuc = analiz_et(v["metin"], baglam=v["baglam"])
        if sonuc["derece"] != "GECTI" or sonuc["sayilar"]["P0"] > 0:
            hatalar.append(
                f"[NEGATIF:{v['ad']}] Yanlış pozitif! {sonuc['ozet']} | bulgular={sonuc['bulgular']}"
            )
    print(f"Negatif örnekler (yanlış pozitif koruması): {len(veriler)} kontrol edildi.")
    return hatalar


def eval_korunum() -> list[str]:
    hatalar: list[str] = []
    veriler = json.loads((KOK / "evals" / "korunum_ornekleri.json").read_text(encoding="utf-8"))
    for v in veriler:
        sonuc = korunum_dogrula(v["orijinal"], v["duzenlenmis"])
        if sonuc["durum"] != v["beklenen_durum"]:
            hatalar.append(
                f"[KORUNUM:{v['ad']}] Beklenen {v['beklenen_durum']}, alınan {sonuc['durum']} | {sonuc}"
            )
    print(f"Korunum örnekleri: {len(veriler)} kontrol edildi.")
    return hatalar


def eval_skill_sozlesmesi() -> list[str]:
    hatalar: list[str] = []
    skill_md = (KOK / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", skill_md, flags=re.DOTALL)
    if not m:
        return ["[SKILL] YAML frontmatter bulunamadı."]
    fm = m.group(1)
    if not re.search(r"(?m)^name:\s*tr-unslop\s*$", fm):
        hatalar.append("[SKILL] frontmatter 'name: tr-unslop' eksik.")
    if not re.search(r"(?m)^description:\s+.{25,}", fm):
        hatalar.append("[SKILL] frontmatter 'description' yetersiz.")

    for baglanti in re.findall(r"\]\(((?:references|presets|docs|ornekler|tr_unslop)/[^)#]+)\)", skill_md):
        if not (KOK / baglanti).exists():
            hatalar.append(f"[SKILL] Kırık yerel bağlantı: {baglanti}")
    if "scripts/" in skill_md:
        hatalar.append("[SKILL] Eski 'scripts/' yolu kalmış.")
    print("SKILL.md sözleşmesi ve bağlantılar kontrol edildi.")
    return hatalar


def eval_sozluk_senkronu() -> list[str]:
    hatalar: list[str] = []
    kaliplar = kaliplari_yukle()
    sozluk_md = (KOK / "references" / "ai-turkcesi-sozlugu.md").read_text(encoding="utf-8")
    for k in kaliplar:
        kid = k["kural_kimligi"]
        if f"`{kid}`" not in sozluk_md:
            hatalar.append(f"[SOZLUK] '{kid}' references/ai-turkcesi-sozlugu.md içinde eksik.")
    print(f"Tek-kaynak sözlük senkronu: {len(kaliplar)} kural kontrol edildi.")
    return hatalar


def main() -> int:
    tum_hatalar: list[str] = []
    tum_hatalar.extend(eval_pozitif())
    tum_hatalar.extend(eval_negatif())
    tum_hatalar.extend(eval_korunum())
    tum_hatalar.extend(eval_skill_sozlesmesi())
    tum_hatalar.extend(eval_sozluk_senkronu())

    if tum_hatalar:
        print("\nEVAL BAŞARISIZ:")
        for h in tum_hatalar:
            print(" -", h)
        return 1

    print("\nTÜM EVAL KAPILARI BAŞARIYLA GEÇTİ.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
