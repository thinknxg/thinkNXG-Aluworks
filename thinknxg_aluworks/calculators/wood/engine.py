"""Wood engine: rounds cut lengths up to the sawing increment `length_round_mm` (a rule constant; 0 = off)."""

import math


def post_process(components, ctx):
	for c in components:
		step = float((c.get("_constants") or {}).get("length_round_mm", 0) or 0)
		if c["component_kind"] == "Profile" and step > 0 and c.get("length_mm"):
			c["length_mm"] = float(math.ceil(c["length_mm"] / step) * step)
	return components, []
