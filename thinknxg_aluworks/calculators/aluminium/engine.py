"""Aluminium engine.

Aluminium joinery is cut and assembled from the formulas on the rules, so the shared pipeline does all the
work. This hook exists so aluminium-specific checks (thermal-break pairing, cleat quantities) can be added
without touching the pipeline.
"""


def post_process(components, ctx):
	return components, []
