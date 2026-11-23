"""Graphiques dessinés avec Qt (aucune dépendance web) : radar et carte de chaleur des rangs.

Les barres des scores et les courbes de sensibilité sont dans les écrans qui les utilisent ;
l'arbre de décision est rendu en SVG par ``mcda_core.risk.diagram``.
"""

from mcda_app.charts.heatmap import RankHeatmap, rank_color
from mcda_app.charts.radar import RadarChart

__all__ = ["RadarChart", "RankHeatmap", "rank_color"]
