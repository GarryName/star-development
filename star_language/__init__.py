"""STAR Language interpreter."""

__version__ = "1.0.0"

from .host import HostAPI, NativeAction

__all__ = ["HostAPI", "NativeAction", "__version__"]
