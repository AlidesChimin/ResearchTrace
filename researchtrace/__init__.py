"""ResearchTrace: registro local e verificável do uso de IA em pesquisa."""

__version__ = "0.4.0"

from .audit import AuditStore, sha256_file

__all__ = ["AuditStore", "sha256_file", "__version__"]
