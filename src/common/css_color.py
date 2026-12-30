"""CSS/HTML color name/hex/RGB conversion single exit.

Backed by webcolors (BSD-3-Clause); stylesheet *parsing* stays with
``css_parse`` (tinycss2) -- this module only converts a single color
value the caller already has between its CSS4 name, hex and integer
RGB forms.  Fail-closed: anything that is not a defined CSS4 name,
a ``#rgb``/``#rrggbb`` hex value, or an in-range integer RGB triplet
returns ``None``.  The HTML5 legacy color parser is deliberately not
exposed: it invents a color from arbitrary text (``chucknorris``
parses as a red), which must never pass as a stated color.  A valid
hex/RGB value with no defined name keeps ``name=None`` instead of a
guessed nearest name.
"""

from __future__ import annotations

import webcolors


def css_color_info(value: object) -> dict | None:
    """Convert a CSS color name/hex/RGB triplet, or ``None``."""
    if isinstance(value, str):
        if not value or value.strip() != value:
            return None
        try:
            hex_value = (
                webcolors.normalize_hex(value)
                if value.startswith("#")
                else webcolors.name_to_hex(value)
            )
        except Exception:
            return None
    elif isinstance(value, (tuple, list)):
        if len(value) != 3 or any(
            isinstance(channel, bool)
            or not isinstance(channel, int)
            or not 0 <= channel <= 255
            for channel in value
        ):
            return None
        hex_value = webcolors.rgb_to_hex(tuple(value))
    else:
        return None
    rgb = webcolors.hex_to_rgb(hex_value)
    try:
        name = webcolors.hex_to_name(hex_value)
    except Exception:
        name = None
    return {
        "name": name,
        "hex": hex_value,
        "rgb": (rgb.red, rgb.green, rgb.blue),
        "rgb_percent": tuple(webcolors.hex_to_rgb_percent(hex_value)),
    }
