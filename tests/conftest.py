"""Shared pytest configuration."""

import os

# Run Qt without a display. Must be set before the QApplication is created.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
