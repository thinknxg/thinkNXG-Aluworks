"""Technology -> calculation engine key. Aluminium, uPVC and Wood have separate engines (Phase 3-4)
that share one estimation / BOQ / costing framework."""

ENGINE_KEYS = {"Aluminium": "aluminium", "uPVC": "upvc", "Wood": "wood"}
TECHNOLOGIES = tuple(ENGINE_KEYS)


def engine_key_for(technology):
	try:
		return ENGINE_KEYS[technology]
	except KeyError:
		raise ValueError(f"Unknown material technology: {technology!r}") from None
