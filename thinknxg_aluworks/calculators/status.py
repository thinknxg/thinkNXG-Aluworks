"""Which configuration is current for an opening (framework-free)."""

ORDER = {"Approved": 3, "Configured": 2, "Draft": 1}


def pick_current(configs):
	"""Approved first, otherwise the highest-version live configuration; Superseded ones are ignored."""
	live = [c for c in configs if c.get("status") in ORDER]
	if not live:
		return None
	return max(live, key=lambda c: (ORDER[c["status"]] == 3, c.get("version") or 0, ORDER[c["status"]]))


def label_for(config):
	if config is None:
		return "Not configured"
	if config["status"] == "Draft" and config.get("unresolved_count"):
		return "Draft - unresolved items"
	return config["status"]
