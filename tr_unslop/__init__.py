"""tr-unslop: Sıfır bağımlılıklı Türkçe AI-slop tarayıcı, stilometri ve korunum paketi."""

from .cli import analiz_et, derece_hesapla
from .nli_backend import nli_korunum_dogrula
from .stylometry_scan import stilometri_tara
from .validate_preservation import korunum_dogrula

__version__ = "0.6.2"
__all__ = [
    "__version__",
    "analiz_et",
    "derece_hesapla",
    "korunum_dogrula",
    "nli_korunum_dogrula",
    "stilometri_tara",
]
