#!/usr/bin/env python3
"""36 paragraflık Türkçe ölçüm derlemi üzerinde isabet / yanlış alarm ölçümü.

Her bağlamdan (blog, sosyal-medya, teknik, kurumsal, akademik, edebi) 3 insan
ve 3 model yazımı olmak üzere toplam 36 paragraf değerlendirilir.

Pozitif tahmin kuralı: `derece != "GECTI"` (DUZELTME_ONERILIR veya YUKSEK_SLOP).
"""

from __future__ import annotations

import collections
import json
import pathlib
import sys

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from tr_unslop._prose import utf8_konsol_ayarla  # noqa: E402
from tr_unslop.cli import analiz_et  # noqa: E402


def main() -> int:
    utf8_konsol_ayarla()
    derlem = json.loads((KOK / "evals" / "derlem.json").read_text(encoding="utf-8"))

    tp = fp = tn = fn = 0
    baglam_stats: dict[str, dict[str, int]] = collections.defaultdict(
        lambda: {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
    )
    kural_model: collections.Counter[str] = collections.Counter()
    kural_insan: collections.Counter[str] = collections.Counter()
    hatali_vakalar: list[str] = []

    for ornek in derlem:
        sonuc = analiz_et(ornek["metin"], baglam=ornek["baglam"])
        tahmin_model = sonuc["derece"] != "GECTI"
        gercek_model = ornek["etiket"] == "model"
        bg = ornek["baglam"]

        if gercek_model and tahmin_model:
            tp += 1
            baglam_stats[bg]["tp"] += 1
        elif not gercek_model and tahmin_model:
            fp += 1
            baglam_stats[bg]["fp"] += 1
            hatali_vakalar.append(f"FP {ornek['id']} ({bg}): {sonuc['ozet']}")
        elif gercek_model and not tahmin_model:
            fn += 1
            baglam_stats[bg]["fn"] += 1
            hatali_vakalar.append(f"FN {ornek['id']} ({bg}): {sonuc['ozet']}")
        else:
            tn += 1
            baglam_stats[bg]["tn"] += 1

        for b in sonuc["bulgular"]:
            if b["ciddiyet"] == "BILGI":
                continue
            kural = str(b["kural_kimligi"])
            if gercek_model:
                kural_model[kural] += 1
            else:
                kural_insan[kural] += 1

    kesinlik = tp / (tp + fp) if (tp + fp) else 0.0
    duyarlilik = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * kesinlik * duyarlilik / (kesinlik + duyarlilik)) if (kesinlik + duyarlilik) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0

    print(
        f"### Sentetik Regresyon Derlemi Ölçümü ({len(derlem)} Paragraf — "
        "Kör Gerçek-Dünya Testi Değildir)\n"
    )
    print(f"- **TP:** {tp} · **FP:** {fp} · **TN:** {tn} · **FN:** {fn}")
    print(
        f"- **Kesinlik (Precision):** {kesinlik:.3f} · **Duyarlılık (Recall):** {duyarlilik:.3f} · "
        f"**F1:** {f1:.3f} · **Yanlış Alarm Oranı (FPR):** {fpr:.3f}\n"
    )

    print("| Bağlam | TP | FP | TN | FN |")
    print("| :--- | :---: | :---: | :---: | :---: |")
    for bg in ("blog", "sosyal-medya", "teknik", "kurumsal", "akademik", "edebi"):
        s = baglam_stats[bg]
        print(f"| `{bg}` | {s['tp']} | {s['fp']} | {s['tn']} | {s['fn']} |")

    tum_kurallar = sorted(set(kural_model) | set(kural_insan))
    print("\n| Kural Kimliği | Model İsabet | İnsan Yanlış Alarm |")
    print("| :--- | :---: | :---: |")
    for k in tum_kurallar:
        print(f"| `{k}` | {kural_model[k]} | {kural_insan[k]} |")

    if hatali_vakalar:
        print("\n**Hatalı Sınıflandırmalar:**")
        for h in hatali_vakalar:
            print(f"- {h}")

    # Kalite kapısı: yanlış alarm oranı <= %5, duyarlılık >= %90
    if fpr > 0.05 or duyarlilik < 0.90:
        print("\nDERLEM EŞİĞİ GEÇİLEMEDİ.")
        return 1
    print("\nDERLEM ÖLÇÜMÜ BAŞARILI.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
