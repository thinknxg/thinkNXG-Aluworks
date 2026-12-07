"""Glass composition parsing.

Convention (documented on the Composition field):  6T+12A+6T
  number  = thickness in mm
  suffix  = "" annealed | T toughened | L laminated | H heat-strengthened  (a glass pane)
			A air gap | AR argon gap									   (a spacer cavity)
A laminated unit is written as ONE pane, e.g. 6.38L or 10.76L (interlayer included in the figure).
"""

import re
from dataclasses import dataclass

# Soda-lime float glass: ~2.5 kg per m2 per mm of thickness.
GLASS_KG_PER_SQM_PER_MM = 2.5

IGU_TYPES = ("Double Glazing (IGU)", "Triple Glazing (IGU)")

_TOKEN = re.compile(r"^(\d+(?:\.\d+)?)\s*([A-Za-z]{0,2})$")
_PANE_SUFFIXES = {"", "T", "L", "H"}
_GAP_SUFFIXES = {"A", "AR"}


class GlassCompositionError(ValueError):
	pass


@dataclass(frozen=True)
class GlassComposition:
	total_thickness_mm: float
	pane_thickness_mm: float
	pane_count: int
	gap_count: int
	has_toughened: bool
	has_laminated: bool


def parse_composition(text):
	if not text or not str(text).strip():
		raise GlassCompositionError("Composition is empty")
	panes, gaps, kinds = [], [], []
	toughened = laminated = False
	for raw in str(text).split("+"):
		token = raw.strip().upper()
		m = _TOKEN.match(token)
		if not m:
			raise GlassCompositionError(f"Cannot read composition part {raw.strip()!r} (expected e.g. 6T, 12A, 6.38L)")
		thickness, suffix = float(m.group(1)), m.group(2)
		if thickness <= 0:
			raise GlassCompositionError(f"Thickness must be greater than zero in {raw.strip()!r}")
		if suffix in _GAP_SUFFIXES:
			gaps.append(thickness)
			kinds.append("gap")
		elif suffix in _PANE_SUFFIXES:
			panes.append(thickness)
			kinds.append("pane")
			toughened = toughened or suffix == "T"
			laminated = laminated or suffix == "L"
		else:
			raise GlassCompositionError(f"Unknown suffix {suffix!r} in {raw.strip()!r}; use T, L, H, A or AR")
	if not panes:
		raise GlassCompositionError("Composition has no glass pane")
	if kinds[0] == "gap" or kinds[-1] == "gap":
		raise GlassCompositionError("A composition cannot start or end with an air/argon gap")
	if any(a == b == "gap" for a, b in zip(kinds, kinds[1:])):
		raise GlassCompositionError("Two gaps cannot be adjacent")
	return GlassComposition(
		total_thickness_mm=round(sum(panes) + sum(gaps), 3),
		pane_thickness_mm=round(sum(panes), 3),
		pane_count=len(panes),
		gap_count=len(gaps),
		has_toughened=toughened,
		has_laminated=laminated,
	)


def glass_weight_kg_per_sqm(pane_thickness_mm):
	return round(float(pane_thickness_mm) * GLASS_KG_PER_SQM_PER_MM, 2)
