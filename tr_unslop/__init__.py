"""tr-unslop: Sıfır bağımlılıklı Türkçe AI-slop tarayıcı ve olgusal korunum paketi."""

from .cli import analiz_et, derece_hesapla
from .validate_preservation import korunum_dogrula

__version__ = "0.2.0"
__all__ = ["__version__", "analiz_et", "derece_hesapla", "korunum_dogrula"]
