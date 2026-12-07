"""SVG elevation drawing from the layout geometry (framework-free, no external libraries)."""

from html import escape

FRAME_FILL, FRAME_STROKE, GLASS_FILL, SYMBOL = "#d8d2d2", "#2A0C0F", "#e8f1f8", "#7a0a0a"


def _n(v):
	return f"{v:.2f}".rstrip("0").rstrip(".")


def _symbol(p):
	x, y, w, h, t = p["x"], p["y"], p["w"], p["h"], p["type"]
	cx, cy = x + w / 2, y + h / 2
	s = f'stroke="{SYMBOL}" stroke-width="{_n(max(min(w, h) / 120, 2))}" fill="none"'
	d = f'stroke-dasharray="{_n(max(min(w, h) / 40, 6))}"'
	hinge_left = t.endswith("Left") and not t.startswith("Sliding")
	if t.startswith("Casement") or t.startswith("Door Leaf") or t.startswith("Tilt and Turn"):
		ax = x if hinge_left else x + w
		bx = x + w if hinge_left else x
		out = f'<polyline points="{_n(bx)},{_n(y)} {_n(ax)},{_n(cy)} {_n(bx)},{_n(y + h)}" {s} {d}/>'
		if t.startswith("Tilt and Turn"):
			out += f'<polyline points="{_n(x)},{_n(y + h)} {_n(cx)},{_n(y)} {_n(x + w)},{_n(y + h)}" {s} {d}/>'
		if t.startswith("Door Leaf"):
			hx = x + w * 0.9 if hinge_left else x + w * 0.1
			out += f'<circle cx="{_n(hx)}" cy="{_n(cy)}" r="{_n(max(min(w, h) / 40, 8))}" {s}/>'
		return out
	if t == "Top Hung":
		return f'<polyline points="{_n(x)},{_n(y + h)} {_n(cx)},{_n(y)} {_n(x + w)},{_n(y + h)}" {s} {d}/>'
	if t.startswith("Sliding"):
		a = min(w, h) / 6
		dx = -1 if t.endswith("Left") else 1
		x1, x2 = cx - dx * w / 4, cx + dx * w / 4
		return (
			f'<line x1="{_n(x1)}" y1="{_n(cy)}" x2="{_n(x2)}" y2="{_n(cy)}" {s}/>'
			f'<polyline points="{_n(x2 - dx * a)},{_n(cy - a / 2)} {_n(x2)},{_n(cy)} {_n(x2 - dx * a)},{_n(cy + a / 2)}" {s}/>'
		)
	if t == "Louver":
		n = max(int(h // 60), 3)
		return "".join(f'<line x1="{_n(x)}" y1="{_n(y + h * i / n)}" x2="{_n(x + w)}" y2="{_n(y + h * i / n)}" {s}/>' for i in range(1, n))
	return ""


def elevation_svg(geo, title="", max_px=420):
	"""Return an SVG string. Dimensions are in mm; the drawing is scaled by the viewBox."""
	W, H = geo["width"], geo["height"]
	pad = max(W, H) * 0.09
	vb = f"{_n(-pad)} {_n(-pad)} {_n(W + 2 * pad)} {_n(H + 2 * pad)}"
	scale = max_px / max(W, H)
	wpx, hpx = (W + 2 * pad) * scale, (H + 2 * pad) * scale
	fs = max(max(W, H) / 40, 12)
	parts = [
		f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{_n(wpx)}" height="{_n(hpx)}" role="img" '
		f'aria-label="{escape(title or "Elevation")}">',
		f'<rect x="0" y="0" width="{_n(W)}" height="{_n(H)}" fill="{FRAME_FILL}" stroke="{FRAME_STROKE}" stroke-width="{_n(fs / 6)}"/>',
	]
	for p in geo["panels"]:
		parts.append(
			f'<rect x="{_n(p["x"])}" y="{_n(p["y"])}" width="{_n(p["w"])}" height="{_n(p["h"])}" fill="{GLASS_FILL}" '
			f'stroke="{FRAME_STROKE}" stroke-width="{_n(fs / 10)}"/>'
		)
		parts.append(_symbol(p))
		parts.append(
			f'<text x="{_n(p["x"] + p["w"] / 2)}" y="{_n(p["y"] + fs * 1.4)}" font-size="{_n(fs)}" text-anchor="middle" '
			f'fill="{FRAME_STROKE}" font-family="sans-serif">P{p["index"]}</text>'
		)
	for m in list(geo["mullions"]) + list(geo["transoms"]):
		if m["w"] > 0 and m["h"] > 0:
			parts.append(f'<rect x="{_n(m["x"])}" y="{_n(m["y"])}" width="{_n(m["w"])}" height="{_n(m["h"])}" fill="{FRAME_FILL}" stroke="{FRAME_STROKE}" stroke-width="{_n(fs / 10)}"/>')
	parts.append(
		f'<text x="{_n(W / 2)}" y="{_n(H + pad * 0.7)}" font-size="{_n(fs * 1.2)}" text-anchor="middle" fill="{FRAME_STROKE}" font-family="sans-serif">{_n(W)} mm</text>'
	)
	parts.append(
		f'<text transform="translate({_n(-pad * 0.35)} {_n(H / 2)}) rotate(-90)" font-size="{_n(fs * 1.2)}" text-anchor="middle" fill="{FRAME_STROKE}" font-family="sans-serif">{_n(H)} mm</text>'
	)
	parts.append("</svg>")
	return "".join(parts)
