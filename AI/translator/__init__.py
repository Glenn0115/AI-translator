from __future__ import annotations

__all__ = ["LocalizationAgent", "LocalizationResult"]


def __getattr__(name: str):
    if name in __all__:
        from translator.agent import LocalizationAgent, LocalizationResult

        exports = {
            "LocalizationAgent": LocalizationAgent,
            "LocalizationResult": LocalizationResult,
        }
        return exports[name]
    raise AttributeError(f"module 'translator' has no attribute {name!r}")
