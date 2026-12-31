#!/usr/bin/env python3
"""Kör derlem üzerinde gerçek Precision/Recall/F1, FPR ve log-odds aşırı sözcük kalibrasyonu.

Yöntem:
  - Kobak vd. (2025, Science Advances, arXiv:2406.07016) *excess vocabulary*
  - Monroe vd. (2008) bilgilendirici Dirichlet önseliyle düzeltilmiş log-odds z-skoru:
    `z = (log(p1/(1-p1)) - log(p2/(1-p2))) / sqrt(1/(c1+a) + 1/(c2+a))`

Amaç: 2022 öncesi gerçek Türkçe insan metinlerinde yanlış alarm (FPR) üreten
kuralları otomatik yakalamak ve model vs insan aşırı n-gram adaylarını listelemek.
"""

from __future__ import annotations

import argparse
import collections
import json
import math
import pathlib
import sys
from typing import Any

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from tr_unslop._prose import sozcukler, tr_kucuk, utf8_konsol_ayarla  # noqa: E402
from tr_unslop.cli import analiz_et  # noqa: E402

STOP_SOZCUKLER = {
    "ve", "ile", "bir", "bu", "şu", "o", "de", "da", "ise", "ama", "fakat",
    "için", "gibi", "kadar", "olan", "olarak", "daha", "çok", "en", "hem",
    "veya", "ya", "ki", "mi", "mı", "mu", "mü", "her", "bazı", "tüm",
    "olarak", "üzerine", "üzerinde", "göre", "tarafından", "ancak",
}


def log_odds_z(c_model: int, n_model: int, c_insan: int, n_insan: int, prior: float = 0.5) -> float:
    """Bilgilendirici olmayan simetrik Dirichlet önseliyle log-odds z-skoru."""
    p1 = (c_model + prior) / max(1.0, (n_model + 2.0 * prior))
    p2 = (c_insan + prior) / max(1.0, (n_insan + 2.0 * prior))
    p1 = min(max(p1, 1e-9), 1.0 - 1e-9)
    p2 = min(max(p2, 1e-9), 1.0 - 1e-9)
    delta = math.log(p1 / (1.0 - p1)) - math.log(p2 / (1.0 - p2))
    var = (1.0 / (c_model + prior)) + (1.0 / (c_insan + prior))
    return round(delta / math.sqrt(var), 3)


def _ngram_say(kayitlar: list[dict[str, Any]], n: int) -> tuple[collections.Counter[str], int]:
    sayac: collections.Counter[str] = collections.Counter()
    toplam = 0
    for k in kayitlar:
        toks = [tr_kucuk(t) for t in sozcukler(k["metin"])]
        if n == 1:
            secili = [t for t in toks if len(t) >= 3 and t not in STOP_SOZCUKLER and not t.isdigit()]
            sayac.update(secili)
            toplam += len(secili)
        else:
            for i in range(len(toks) - n + 1):
                parca = toks[i : i + n]
                if any(t.isdigit() or len(t) < 2 for t in parca):
                    continue
                if all(t in STOP_SOZCUKLER for t in parca):
                    continue
                sayac[" ".join(parca)] += 1
                toplam += 1
    return sayac, toplam


def main(argv: list[str] | None = None) -> int:
    utf8_konsol_ayarla()
    parser = argparse.ArgumentParser(description="Kör Türkçe derlem ölçümü ve log-odds kalibrasyonu.")
    parser.add_argument(
        "--derlem",
        type=str,
        default=str(KOK / "evals" / "kor_derlem.json"),
    )
    parser.add_argument("--fpr-esigi", type=float, default=0.05)
    args = parser.parse_args(argv)

    derlem: list[dict[str, Any]] = json.loads(
        pathlib.Path(args.derlem).read_text(encoding="utf-8")
    )
    insanlar = [k for k in derlem if k["etiket"] == "insan"]
    modeller = [k for k in derlem if k["etiket"] == "model"]

    tp = fp = tn = fn = 0
    kural_insan: collections.Counter[str] = collections.Counter()
    kural_model: collections.Counter[str] = collections.Counter()
    fp_vakalar: list[str] = []
    fn_vakalar: list[str] = []

    for ornek in derlem:
        sonuc = analiz_et(ornek["metin"], baglam=ornek["baglam"])
        tahmin_model = sonuc["derece"] != "GECTI"
        gercek_model = ornek["etiket"] == "model"

        if gercek_model and tahmin_model:
            tp += 1
        elif not gercek_model and tahmin_model:
            fp += 1
            fp_vakalar.append(
                f"- **FP** `{ornek['id']}` ({ornek['baglam']}, {ornek.get('kaynak', '-')}, "
                f"tarih={ornek.get('tarih', '-')}): {sonuc['ozet']} | "
                f"bulgular={[b['kural_kimligi'] for b in sonuc['bulgular'] if b['ciddiyet'] != 'BILGI']}"
            )
        elif gercek_model and not tahmin_model:
            fn += 1
            fn_vakalar.append(
                f"- **FN** `{ornek['id']}` ({ornek['baglam']}, {ornek.get('kaynak', '-')}): {sonuc['ozet']}"
            )
        else:
            tn += 1

        # Belge düzeyinde tekil kural tetiklenme sayısı
        tetiklenen = {
            str(b["kural_kimligi"]) for b in sonuc["bulgular"] if b["ciddiyet"] != "BILGI"
        }
        for kural in tetiklenen:
            if gercek_model:
                kural_model[kural] += 1
            else:
                kural_insan[kural] += 1

    kesinlik = tp / (tp + fp) if (tp + fp) else 0.0
    duyarlilik = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * kesinlik * duyarlilik / (kesinlik + duyarlilik)) if (kesinlik + duyarlilik) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0

    print(
        f"### Kör Gerçek-Dünya Ölçümü (2022 Öncesi İnsan={len(insanlar)}, "
        f"Model={len(modeller)}, Toplam={len(derlem)})\n"
    )
    print(f"- **TP:** {tp} · **FP:** {fp} · **TN:** {tn} · **FN:** {fn}")
    print(
        f"- **Kesinlik (Precision):** {kesinlik:.3f} · **Duyarlılık (Recall):** {duyarlilik:.3f} · "
        f"**F1:** {f1:.3f} · **2022 Öncesi İnsan FPR:** {fpr:.3f}\n"
    )

    tum_kurallar = sorted(set(kural_model) | set(kural_insan))
    print("| Kural Kimliği | Model Recall | İnsan FPR | Log-Odds z | Uyarı |")
    print("| :--- | :---: | :---: | :---: | :---: |")
    for k in tum_kurallar:
        cm = kural_model[k]
        ci = kural_insan[k]
        m_rec = cm / len(modeller) if modeller else 0.0
        i_fpr = ci / len(insanlar) if insanlar else 0.0
        z = log_odds_z(cm, len(modeller), ci, len(insanlar))
        uyari = "YÜKSEK FPR" if i_fpr > args.fpr_esigi else "-"
        print(f"| `{k}` | {cm}/{len(modeller)} ({m_rec:.2f}) | {ci}/{len(insanlar)} ({i_fpr:.2f}) | {z:+.2f} | {uyari} |")

    # Aşırı sözcük (excess vocabulary) adayları: 1-gram ve 2-gram
    if modeller and insanlar:
        for n in (1, 2):
            m_say, m_top = _ngram_say(modeller, n)
            i_say, i_top = _ngram_say(insanlar, n)
            adaylar: list[tuple[float, str, int, int]] = []
            for gram, cm in m_say.items():
                if cm < 2:
                    continue
                ci = i_say.get(gram, 0)
                z = log_odds_z(cm, m_top, ci, i_top)
                adaylar.append((z, gram, cm, ci))
            adaylar.sort(reverse=True)
            print(f"\n#### En Yüksek Aşırı Frekanslı (Excess) {n}-gram Adayları")
            print("| İfade | Model | İnsan (pre-2022) | Log-Odds z |")
            print("| :--- | :---: | :---: | :---: |")
            for z, gram, cm, ci in adaylar[:10]:
                print(f"| `{gram}` | {cm} | {ci} | {z:+.2f} |")

    if fp_vakalar:
        print("\n#### 2022 Öncesi İnsan Yanlış Alarmları (FP)")
        for s in fp_vakalar:
            print(s)
    if fn_vakalar:
        print("\n#### Kaçan Model Örnekleri (FN — Dürüst Rapor)")
        for s in fn_vakalar:
            print(s)

    if fpr > args.fpr_esigi:
        print(f"\nHATA: 2022 öncesi insan FPR ({fpr:.3f}) eşiği aştı (> {args.fpr_esigi:.2f}).")
        return 1
    print(f"\nKALİBRASYON KAPISI GEÇTİ (İnsan FPR={fpr:.3f} <= {args.fpr_esigi:.2f}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
