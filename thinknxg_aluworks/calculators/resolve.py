"""Catalogue lookups used by the calculation pipeline (framework-free: operate on lists of dicts)."""


def _pick(candidates, finish):
	"""Prefer the exact finish, then finish-agnostic records, then any. Returns (record, note)."""
	exact = [c for c in candidates if finish and c.get("colour_finish") == finish]
	if exact:
		return exact[0], ""
	agnostic = [c for c in candidates if not c.get("colour_finish")]
	if agnostic:
		return agnostic[0], ""
	if candidates:
		return candidates[0], f"Finish differs: found {candidates[0].get('colour_finish')}, wanted {finish or 'none'}"
	return None, ""


def resolve_profile(profiles, series, role=None, code=None, finish=None):
	pool = [
		p for p in profiles
		if not p.get("disabled") and p.get("product_series") == series
		and ((code and p.get("profile_code") == code) or (not code and role and p.get("profile_role") == role))
	]
	rec, note = _pick(pool, finish)
	if rec is None:
		want = f"code {code}" if code else f"role {role}"
		return None, f"No profile with {want} in series {series}"
	return rec, note


def resolve_hardware(hardware, technology, htype=None, code=None, finish=None):
	pool = [
		h for h in hardware
		if not h.get("disabled") and h.get("material_technology") in ("All", technology, None, "")
		and ((code and h.get("hardware_code") == code) or (not code and htype and h.get("hardware_type") == htype))
	]
	rec, note = _pick(pool, finish)
	if rec is None:
		want = f"code {code}" if code else f"type {htype}"
		return None, f"No hardware with {want} for {technology}"
	return rec, note
