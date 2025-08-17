"""
Copyright (C) 2022 Colton Baldridge
Copyright (C) 2023 Tim Goll, Jonas Wenner

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""


import uuid
import math


class P2D:
	"""
	Simple 2d point class
	"""

	def __init__(self, x: float, y: float):
		self.x = x
		self.y = y

	def __repr__(self):
		return f"{self.x:.3f} {self.y:.3f}"


def via(loc: P2D, diameter: float, drill: float, padnum: int = 0) -> str:
	"""
	Generates a via to be placed in the footprint file
	Args:
		loc: location of via (mm)
		diameter: diameter of the copper of the via (mm)
		drill: size of the hole drilled through the via (mm)
		padnum: The pad number for the through hole, 0 by default

	Returns:
		str: the via, formatted for use in the footprint file
	"""

	return f"""	(pad "{padnum}" thru_hole circle
		(at {loc})
		(size {diameter} {diameter})
		(drill {drill})
		(layers *.Cu)
		(remove_unused_layers yes)
		(keep_end_layers yes)
		({get_uuid()})
	)
"""


def line(start: P2D, stop: P2D, width: float, layer: str) -> str:
	"""
	Generates a line to be placed in the footprint file
	Args:
		start: start 2d point (mm)
		stop: stop 2d point (mm)
		width: width of line (mm)
		layer: line layer, one of "F.Cu" or "B.Cu"

	Returns:
		str: the line, formatted for use in the footprint file
	"""
	
	return f"""	(fp_line
		(start {start})
		(end {stop})
		(stroke
			(width {width:.3f})
			(type default)
		)
		(layer "{layer}")
		({get_uuid()})
	)
"""


def arc(start: P2D, mid:P2D, stop: P2D, width: float, layer: str, swap_start_stop: bool) -> str:
	"""
	Generates an arc to be placed in the footprint file
	Args:
		start: start 2d point (mm)
		mid: midpoint 2d point (mm)
		stop: stop 2d point (mm)
		width: width of arc (mm)
		layer: line layer, one of "F.Cu" or "B.Cu"
		swap_start_stop: swaps start and swap point, needed because KiCAD ignores the midpoint in determining arc side,
			and always wraps clockwise from start to stop

	Returns:
		str: the arc, formatted for use in the footprint file
	"""

	if not swap_start_stop:
		return f"""	(fp_arc
		(start {start})
		(mid {mid})
		(end {stop})
		(stroke
			(width {width:.3f})
			(type default)
		)
		(layer "{layer}")
		({get_uuid()})
	)
"""

	else:
		return f"""	(fp_arc
		(start {stop})
		(mid {mid})
		(end {start})
		(stroke
			(width {width:.3f})
			(type default)
		)
		(layer "{layer}")
		({get_uuid()})
	)
"""


def pad(pid: int, loc: P2D, width: float, height: float, layer: str) -> str:
	"""
	Generates a pad to be placed in the footprint file, note: no soldermask layer is added here like you might expect in
	a typical SMD pad (you could call this func with a different layer if you wanted to though)
	Args:
		pid: pad/pin number in KiCAD
		loc: location of the center of the pad
		width: width of the pad
		height: height of the pad
		layer: pad layer, one of "F.Cu" or "B.Cu"

	Returns:
		str: the arc, formatted for use in the footprint file
	"""

	return f"""	(pad "{pid}" smd roundrect
		(at {loc})
		(size {width} {height})
		(layers "{layer}")
		(roundrect_rratio 0.25)
		({get_uuid()})
	)
"""


def get_uuid() -> str:
	"""
	Timestamps in KiCAD are really just UUIDs that pcbnew can link back to later (I think?).
	Source: https://docs.kicad.org/6.0/en/eeschema/eeschema.html#custom-netlist-and-bom-formats

	Returns:
		str: timestamp string
	"""
	return f"uuid {uuid.uuid4()}"


def loop(radius: float, increment: float, width: float, layer: str, wrap_multiplier: int) -> list[str]:
	"""
	Creates to arcs (in a loop), starting at radius, and finishing at radius + increment. Also adds increment to radius
	at the end

	Args:
		radius: starting radius (mm)
		increment: how far the arc should exceed the original radius after 1 loop (mm)
		width: trace width (mm)
		layer: "F.Cu" or "B.Cu"
		wrap_multiplier: 1 for CW, -1 for CCW


	Returns:
		list containing 2 arcs in string form (will need to be put in .kicad_mod file)
	"""
	arcs = [
		arc(
			P2D(radius, 0),
			P2D(0, -wrap_multiplier * radius),
			P2D(-radius, 0),
			width,
			layer,
			bool(wrap_multiplier + 1)
		),
		arc(
			P2D(-radius, 0),
			P2D(increment / 2, wrap_multiplier * (radius + increment / 2)),
			P2D(radius + increment, 0),
			width,
			layer,
			bool(wrap_multiplier + 1)
		)
	]

	return arcs

def diamond_loop(radius: float, increment: float, width: float, layer: str, wrap_multiplier: int) -> list[str]:
	"""
	Creates four lines (in a diamond shape), starting at radius, and finishing at radius + increment. Also adds increment to radius
	at the end

	Args:
		radius: starting radius (distance from center to vertex) (mm)
		increment: how far the vertex should exceed the original radius after 1 loop (mm)
		width: trace width (mm)
		layer: "F.Cu" or "B.Cu"
		wrap_multiplier: 1 for CW, -1 for CCW


	Returns:
		list containing 4 lines in string form (will need to be put in .kicad_mod file)
	"""
	p1 = P2D(radius, 0)
	p2 = P2D(0, -wrap_multiplier * radius)
	p3 = P2D(-radius, 0)
	p4 = P2D(0, wrap_multiplier * radius)
	p5 = P2D(radius + increment, 0)

	lines = [
		line(p1, p2, width, layer),
		line(p2, p3, width, layer),
		line(p3, p4, width, layer),
		line(p4, p5, width, layer)
	]

	return lines

import math

def rounded_square_loop(radius: float, increment: float, width: float, layer: str, wrap_multiplier: int, corner_radius: float) -> (list[str], list[str]):
    s = radius
    s_next = s + increment
    cr = corner_radius
    m = wrap_multiplier
    
    lines = []
    arcs = []
    
    swap = bool(m + 1)

    # Midpoint calculations
    sqrt2 = math.sqrt(2)
    mid1 = P2D(s - cr + cr/sqrt2, m * (-s + cr - cr/sqrt2))
    mid2 = P2D(-s + cr - cr/sqrt2, m * (-s + cr - cr/sqrt2))
    mid3 = P2D(-s + cr - cr/sqrt2, m * (s - cr + cr/sqrt2))
    mid4 = P2D(s_next - cr + cr/sqrt2, m * (s - cr + cr/sqrt2))

    # Path for CW (m=1) from (s,0) to (s_next,0)
    # 1. From (s,0) to bottom-right corner
    p_start = P2D(s, 0)
    p1_a = P2D(s, m * (-s + cr))
    lines.append(line(p_start, p1_a, width, layer))

    # 2. Bottom-right corner arc
    p1_b = P2D(s - cr, m * (-s))
    arcs.append(arc(p1_a, mid1, p1_b, width, layer, swap))

    # 3. Bottom line
    p2_a = P2D(-s + cr, m * (-s))
    lines.append(line(p1_b, p2_a, width, layer))

    # 4. Bottom-left corner arc
    p2_b = P2D(-s, m * (-s + cr))
    arcs.append(arc(p2_a, mid2, p2_b, width, layer, swap))

    # 5. Left line
    p3_a = P2D(-s, m * (s - cr))
    lines.append(line(p2_b, p3_a, width, layer))

    # 6. Top-left corner arc
    p3_b = P2D(-s + cr, m * s)
    arcs.append(arc(p3_a, mid3, p3_b, width, layer, swap))

    # 7. Top line
    p4_a = P2D(s_next - cr, m * s)
    lines.append(line(p3_b, p4_a, width, layer))

    # 8. Top-right corner arc
    p4_b = P2D(s_next, m * (s - cr))
    arcs.append(arc(p4_a, mid4, p4_b, width, layer, swap))

    # 9. Line to end
    p_end = P2D(s_next, 0)
    lines.append(line(p4_b, p_end, width, layer))

    return lines, arcs
