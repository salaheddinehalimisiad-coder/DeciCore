"""Export PDF du rapport : le HTML du cœur est mis en page par Qt (arabe et RTL gérés)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QByteArray, QMarginsF, QRectF, QSizeF, Qt
from PySide6.QtGui import (
    QAbstractTextDocumentLayout,
    QColor,
    QFont,
    QImage,
    QPageLayout,
    QPageSize,
    QPainter,
    QPdfWriter,
    QTextDocument,
)
from PySide6.QtSvg import QSvgRenderer

RESOURCES = Path(__file__).parent / "resources"
EMP_LOGO = RESOURCES / "emp_logo.png"


BLEED = 4
FOOTER_HEIGHT = 28  # px à 96 ppp réservés en bas de page pour la mention finale


def export_pdf(
    html: str, path: str | Path, title: str = "Rapport DeciCore", footer: str = ""
) -> Path:
    """Imprime le HTML en A4. Si ``footer`` est donné, il est centré tout en bas de la
    dernière page (une bande est réservée en bas de chaque page pour qu'il ne chevauche rien)."""
    target = Path(path)
    writer = QPdfWriter(str(target))
    writer.setTitle(title)
    writer.setCreator("DeciCore")
    writer.setResolution(96)  # même échelle que le moteur de texte ; le texte reste vectoriel
    writer.setPageLayout(
        QPageLayout(
            QPageSize(QPageSize.PageSizeId.A4),
            QPageLayout.Orientation.Portrait,
            QMarginsF(16, 14, 16, 10),
            QPageLayout.Unit.Millimeter,
        )
    )
    paint = writer.pageLayout().paintRectPixels(writer.resolution())
    body_height = paint.height() - FOOTER_HEIGHT
    document = QTextDocument()
    document.setDocumentMargin(0)
    document.setHtml(html)
    document.setPageSize(QSizeF(paint.width(), body_height))
    pages = document.pageCount()
    painter = QPainter(writer)
    font = QFont("Segoe UI", 8)
    for page in range(pages):
        if page:
            writer.newPage()
        painter.save()
        painter.translate(0, -page * body_height)
        context = QAbstractTextDocumentLayout.PaintContext()
        # les accents d'une ligne en haut de page dépassent un peu au-dessus de sa boîte :
        # la découpe est décalée de BLEED px pour qu'ils restent sur leur propre page
        top = page * body_height - (BLEED if page else 0)
        context.clip = QRectF(0, top, paint.width(), (page + 1) * body_height - BLEED - top)
        painter.setClipRect(context.clip)
        document.documentLayout().draw(painter, context)
        painter.restore()
        if footer and page == pages - 1:
            painter.setFont(font)
            painter.setPen(QColor("#5d6270"))
            box = QRectF(0, paint.height() - FOOTER_HEIGHT + 8, paint.width(), FOOTER_HEIGHT - 8)
            painter.drawText(
                box, int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom), footer
            )
    painter.end()
    return target


def svg_to_png(svg: str, path: str | Path, scale: float = 2.0) -> Path:
    """Rasterise un SVG (diagramme d'arbre) pour l'insérer dans le PDF."""
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    size = renderer.defaultSize()
    image = QImage(
        int(size.width() * scale), int(size.height() * scale), QImage.Format.Format_ARGB32
    )
    image.fill(Qt.GlobalColor.white)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter)
    painter.end()
    target = Path(path)
    image.save(str(target))
    return target
