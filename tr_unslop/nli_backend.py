#!/usr/bin/env python3
"""İsteğe bağlı çok dilli NLI tabanlı anlamsal korunum katmanı (`tr_unslop.nli_backend`).

SummaC-ZS (Laban vd., TACL 2022, arXiv:2111.09525) yaklaşımından uyarlanmıştır:
düzenlenmiş metindeki her cümle, kaynak metindeki tüm cümlelere karşı
doğal dil çıkarımı (NLI) ile puanlanır:
  - `maks_celiski >= celiski_esigi` ve `maks_celiski > maks_destek`: çelişki uyarısı
    (başka bir kaynak cümle iddiayı daha güçlü destekliyorsa çelişki sayılmaz)
  - `maks_destek < destek_esigi`: kaynakta desteği bulunmayan ekleme uyarısı

Çekirdek paket sıfır bağımlılıklıdır. Gerçek model çalıştırmak için:
    pip install "tr-unslop[nli]"

Testlerde ve çevrimdışı ortamlarda `skorlayici` parametresine
`(oncul: str, hipotez: str) -> dict[str, float]` imzalı özel bir fonksiyon
verilebilir.
"""

from __future__ import annotations

import re
from typing import Any, Callable

if __package__:
    from ._prose import MADDE_IMI_DESENI, _bloktan_cumleler, cumleler, duz_yazi_gorunumu
else:
    from _prose import MADDE_IMI_DESENI, _bloktan_cumleler, cumleler, duz_yazi_gorunumu

VARSAYILAN_NLI_MODELI = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"

NLISkorlayici = Callable[[str, str], dict[str, float]]


def _hf_skorlayici_olustur(model_adi: str) -> NLISkorlayici:
    """`transformers` + `torch` üzerinden lazy-load NLI skorlayıcı üretir."""
    try:
        import torch  # type: ignore[import-not-found]
        from transformers import (  # type: ignore[import-not-found]
            AutoModelForSequenceClassification,
            AutoTokenizer,
        )
    except ImportError as exc:
        raise ImportError(
            "NLI korunum doğrulaması için opsiyonel 'transformers' ve 'torch' paketleri gerekli. "
            'Kurulum: pip install "tr-unslop[nli]"'
        ) from exc

    tokenizer = AutoTokenizer.from_pretrained(model_adi)
    model = AutoModelForSequenceClassification.from_pretrained(model_adi)
    model.eval()
    id2label = {int(k): str(v).lower() for k, v in model.config.id2label.items()}

    def _skorla(oncul: str, hipotez: str) -> dict[str, float]:
        girdi = tokenizer(
            oncul,
            hipotez,
            return_tensors="pt",
            truncation=True,
            max_length=512,
        )
        with torch.no_grad():
            cikti = model(**girdi)
            olasiliklar = torch.softmax(cikti.logits[0], dim=-1).tolist()

        sonuc = {"entailment": 0.0, "contradiction": 0.0, "neutral": 0.0}
        for idx, val in enumerate(olasiliklar):
            etiket = id2label.get(idx, "")
            if "entail" in etiket:
                sonuc["entailment"] = float(val)
            elif "contradict" in etiket:
                sonuc["contradiction"] = float(val)
            elif "neutral" in etiket:
                sonuc["neutral"] = float(val)
        return sonuc

    return _skorla


def _iddia_cumleleri(metin: str) -> list[str]:
    """Düz yazı cümleleri + `cumleler`in ritim için atladığı liste maddeleri."""
    duz = duz_yazi_gorunumu(metin).duz_yazi
    sonuc = cumleler(duz)
    for m in re.finditer(rf"(?m)^[ \t]*{MADDE_IMI_DESENI}[ \t]+(\S.*)$", duz):
        sonuc.extend(_bloktan_cumleler(m.group(1).replace("**", "").strip()))
    return sonuc


def nli_korunum_dogrula(
    orijinal: str,
    duzenlenmis: str,
    *,
    model_adi: str = VARSAYILAN_NLI_MODELI,
    celiski_esigi: float = 0.70,
    destek_esigi: float = 0.35,
    skorlayici: NLISkorlayici | None = None,
) -> dict[str, Any]:
    """SummaC-ZS tarzı cümle çifti NLI matrisi ile anlam korunumunu denetler."""
    ori_cumleler = _iddia_cumleleri(orijinal)
    duz_cumleler = _iddia_cumleleri(duzenlenmis)

    if not duz_cumleler or not ori_cumleler:
        return {
            "durum": "GECTI",
            "model": model_adi if skorlayici is None else "ozel-skorlayici",
            "celiskiler": [],
            "desteksizler": [],
            "cumle_skorlari": [],
        }

    aktif_skorlayici = skorlayici if skorlayici is not None else _hf_skorlayici_olustur(model_adi)

    celiskiler: list[dict[str, Any]] = []
    desteksizler: list[dict[str, Any]] = []
    cumle_skorlari: list[dict[str, Any]] = []

    for hipotez in duz_cumleler:
        en_yuksek_destek = -1.0
        en_iyi_destek_kaynak = ""
        en_yuksek_celiski = -1.0
        en_iyi_celiski_kaynak = ""

        for oncul in ori_cumleler:
            skor = aktif_skorlayici(oncul, hipotez)
            ent = float(skor.get("entailment", 0.0))
            con = float(skor.get("contradiction", 0.0))
            if ent > en_yuksek_destek:
                en_yuksek_destek = ent
                en_iyi_destek_kaynak = oncul
            if con > en_yuksek_celiski:
                en_yuksek_celiski = con
                en_iyi_celiski_kaynak = oncul

        en_yuksek_destek = round(max(0.0, en_yuksek_destek), 4)
        en_yuksek_celiski = round(max(0.0, en_yuksek_celiski), 4)

        kayit = {
            "hipotez": hipotez,
            "maks_destek": en_yuksek_destek,
            "destek_kaynagi": en_iyi_destek_kaynak,
            "maks_celiski": en_yuksek_celiski,
            "celiski_kaynagi": en_iyi_celiski_kaynak,
        }
        cumle_skorlari.append(kayit)

        if en_yuksek_celiski >= celiski_esigi and en_yuksek_celiski > en_yuksek_destek:
            celiskiler.append(kayit)
        elif en_yuksek_destek < destek_esigi:
            desteksizler.append(kayit)

    durum = "UYARI" if (celiskiler or desteksizler) else "GECTI"
    return {
        "durum": durum,
        "model": model_adi if skorlayici is None else "ozel-skorlayici",
        "celiskiler": celiskiler,
        "desteksizler": desteksizler,
        "cumle_skorlari": cumle_skorlari,
    }
