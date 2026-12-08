"""Application settings singleton."""

from storyfetch.shared.config.loader import load_settings

settings = load_settings()
