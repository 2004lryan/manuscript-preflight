"""Pre-submission checks for a paper's PDF."""

from .checks import Check, Settings, run_checks
from .inspect_pdf import Report, inspect

__version__ = "0.1.1"
__all__ = ["Check", "Report", "Settings", "inspect", "run_checks", "__version__"]
