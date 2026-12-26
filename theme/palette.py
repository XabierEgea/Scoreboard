from PySide6.QtGui import QColor, QPalette


def create_palette(colors: type) -> QPalette:
    """Return the Qt palette for the colors of a mode."""
    p = QPalette()

    p.setColor(QPalette.Window, QColor(colors.BACKGROUND))
    p.setColor(QPalette.WindowText, QColor(colors.TEXT_PRIMARY))
    p.setColor(QPalette.Base, QColor(colors.SURFACE))
    p.setColor(QPalette.Text, QColor(colors.TEXT_PRIMARY))
    p.setColor(QPalette.Button, QColor(colors.SURFACE))
    p.setColor(QPalette.ButtonText, QColor(colors.TEXT_PRIMARY))
    p.setColor(QPalette.Highlight, QColor(colors.PRIMARY))
    p.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
    p.setColor(QPalette.PlaceholderText, QColor(colors.TEXT_SECONDARY))
    p.setColor(QPalette.ToolTipBase, QColor(colors.SURFACE))
    p.setColor(QPalette.ToolTipText, QColor(colors.TEXT_PRIMARY))

    return p
