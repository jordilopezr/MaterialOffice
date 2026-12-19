#!/usr/bin/env python3
"""Material Design 3 Rounded SVG icon catalog for MaterialOffice.

Every icon is designed on a 24x24 optical grid with consistent rounded strokes
(1.85px, round caps/joins) and subtle MD3 two-tone tonal fills. Icons are
automatically scaled to 16x16 (sc_), 24x24 (lc_), and 32x32 (32/) to match
LibreOffice's Colibre SVG convention.
"""

from __future__ import annotations

STROKE = "1.85"


def wrap_svg(body: str, size: int) -> str:
    """Wrap a 24x24 inner SVG markup into a valid SVG of the target size."""
    if size == 24:
        inner = body
    elif size == 16:
        inner = f'<g transform="scale(0.666667)">{body}</g>'
    elif size == 32:
        inner = f'<g transform="scale(1.333333)">{body}</g>'
    else:
        scale = size / 24.0
        inner = f'<g transform="scale({scale:.6f})">{body}</g>'
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
        f'width="{size}" height="{size}">{inner}</svg>'
    )


def render_catalog(palette: dict[str, str]) -> dict[str, str]:
    """Return mapping of lowercase UNO command name -> 24x24 inner SVG markup."""
    fg = palette["fg"]
    mu = palette["fg_muted"]
    ac = palette["accent"]
    asoft = palette["accent_soft"]
    gn = palette["green"]
    rd = palette["red"]
    am = palette["amber"]
    sw = STROKE

    def s(color: str = fg, width: str = sw) -> str:
        return f'fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"'

    # Reusable base shapes
    doc_new = (
        f'<path d="M6 3h8l4 4v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z" fill="{asoft}" stroke="{fg}" stroke-width="{sw}" stroke-linejoin="round"/>'
        f'<path d="M14 3v4h4" {s(fg)}/>'
    )
    folder_open = (
        f'<path d="M3 7a2 2 0 0 1 2-2h4.2l2 2H19a2 2 0 0 1 2 2v1H5.5L3 18z" fill="{asoft}" stroke="{fg}" stroke-width="{sw}" stroke-linejoin="round"/>'
        f'<path d="M3 18l2.2-7.2A1.5 1.5 0 0 1 6.6 9.8H21l-1.9 7.8A2 2 0 0 1 17.2 19H4.6A1.6 1.6 0 0 1 3 18z" fill="{asoft}" stroke="{fg}" stroke-width="{sw}" stroke-linejoin="round"/>'
    )
    floppy = (
        f'<rect x="4" y="4" width="16" height="16" rx="2.5" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
        f'<path d="M8 4v5h7V4" {s(fg)}/>'
        f'<rect x="7.5" y="13" width="9" height="7" rx="1.2" fill="none" stroke="{ac}" stroke-width="{sw}"/>'
    )
    printer = (
        f'<path d="M7 8V4.5A1.5 1.5 0 0 1 8.5 3h7A1.5 1.5 0 0 1 17 4.5V8" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
        f'<rect x="3.5" y="8" width="17" height="8" rx="2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
        f'<rect x="7" y="13.5" width="10" height="7" rx="1.2" fill="none" stroke="{fg}" stroke-width="{sw}"/>'
        f'<circle cx="17" cy="11" r="1" fill="{ac}"/>'
    )
    magnifier = (
        f'<circle cx="10.8" cy="10.8" r="6" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
        f'<path d="M15.4 15.4L20 20" {s(ac, "2.2")}/>'
    )
    sheet_base = (
        f'<rect x="3.5" y="4" width="17" height="16" rx="2.2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
        f'<path d="M3.5 9.3h17M3.5 14.6h17M9.2 4v16M14.8 4v16" {s(mu, "1.3")}/>'
    )
    slide_base = (
        f'<rect x="3" y="4.5" width="18" height="13" rx="2.2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
        f'<path d="M12 17.5v3M8.5 20.5h7" {s(fg)}/>'
    )

    icons: dict[str, str] = {
        # --- Quick Access & File ---
        "newdoc": doc_new + f'<path d="M12 11.5v6M9 14.5h6" {s(ac, "2.0")}/>',
        "adddirect": doc_new + f'<path d="M12 11.5v6M9 14.5h6" {s(ac, "2.0")}/>',
        "open": folder_open,
        "save": floppy,
        "saveas": (
            f'<rect x="3.5" y="4" width="14" height="14" rx="2.2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M7 4v4.5h6V4" {s(fg)}/>'
            f'<path d="M13 19.5l5.5-5.5 2 2-5.5 5.5H13z" fill="{asoft}" stroke="{ac}" stroke-width="1.6" stroke-linejoin="round"/>'
        ),
        "exportdirecttopdf": (
            f'<path d="M6 3h8l4 4v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z" fill="{asoft}" stroke="{fg}" stroke-width="{sw}" stroke-linejoin="round"/>'
            f'<path d="M14 3v4h4" {s(fg)}/>'
            f'<rect x="5.5" y="12.5" width="13" height="6" rx="1.5" fill="{rd}"/>'
            f'<path d="M8 14.2v2.6M8 14.2h1.2a.8.8 0 0 1 0 1.6H8M11.6 14.2v2.6m0-2.6h1a1.3 1.3 0 0 1 0 2.6h-1M15.4 14.2v2.6m0-2.6h1.3m-1.3 1.3h1" stroke="#FFFFFF" stroke-width="1.15" stroke-linecap="round" fill="none"/>'
        ),
        "print": printer,
        "printdefault": printer,
        "printpreview": (
            f'<path d="M5 3.5h7l4 4v4" fill="{asoft}" stroke="{fg}" stroke-width="{sw}" stroke-linejoin="round"/>'
            f'<path d="M12 3.5v4h4M5 3.5V19a1.5 1.5 0 0 0 1.5 1.5h4.5" {s(fg)}/>'
            f'<circle cx="15.5" cy="15.5" r="3.5" fill="{asoft}" stroke="{ac}" stroke-width="{sw}"/>'
            f'<path d="M18.2 18.2L20.5 20.5" {s(ac, "2.0")}/>'
        ),
        "undo": (
            f'<path d="M8.5 7.5L4.5 11.5l4 4" {s(ac, "2.0")}/>'
            f'<path d="M5 11.5h8.5a5 5 0 0 1 0 10H12" {s(fg, "1.95")}/>'
        ),
        "redo": (
            f'<path d="M15.5 7.5l4 4-4 4" {s(ac, "2.0")}/>'
            f'<path d="M19 11.5h-8.5a5 5 0 0 0 0 10H12" {s(fg, "1.95")}/>'
        ),
        "searchdialog": magnifier,
        "recsearch": magnifier,

        # --- Clipboard ---
        "paste": (
            f'<rect x="5" y="5" width="14" height="16" rx="2.4" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<rect x="9" y="3" width="6" height="3.8" rx="1.2" fill="{ac}" stroke="{fg}" stroke-width="1.3"/>'
            f'<path d="M8.5 11.5h7M8.5 15h5" {s(fg, "1.7")}/>'
        ),
        "cut": (
            f'<circle cx="6.5" cy="17.5" r="2.8" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<circle cx="17.5" cy="17.5" r="2.8" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M8.5 15.2L17.5 4.5M15.5 15.2L6.5 4.5" {s(fg, "1.9")}/>'
        ),
        "copy": (
            f'<rect x="8.5" y="7.5" width="11" height="13" rx="2.2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M15.5 7.5V5.8A2.2 2.2 0 0 0 13.3 3.6H6.7A2.2 2.2 0 0 0 4.5 5.8v9.4a2.2 2.2 0 0 0 2.2 2.2h1.8" {s(mu)}/>'
        ),
        "formatpaintbrush": (
            f'<rect x="5" y="4" width="14" height="5.5" rx="1.6" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M19 6.8h1.5v5h-8.5v2.7" {s(fg)}/>'
            f'<rect x="10.2" y="14.5" width="3.6" height="6" rx="1.2" fill="{am}" stroke="{fg}" stroke-width="1.4"/>'
        ),
        "resetattributes": (
            f'<path d="M6.5 5h12M12.5 5l-3.2 12" {s(fg, "2.0")}/>'
            f'<path d="M15 14l4.5 4.5M19.5 14L15 18.5" {s(rd, "2.0")}/>'
        ),

        # --- Font & Text Formatting ---
        "bold": (
            f'<path d="M7.5 4.5h5.8a3.6 3.6 0 0 1 0 7.2H7.5zM7.5 11.7h6.6a3.9 3.9 0 0 1 0 7.8H7.5z" fill="none" stroke="{fg}" stroke-width="2.7" stroke-linejoin="round" stroke-linecap="round"/>'
        ),
        "italic": (
            f'<path d="M10.5 4.5h7M6.5 19.5h7M14.2 4.5l-4.4 15" {s(fg, "2.1")}/>'
        ),
        "underline": (
            f'<path d="M7 4.5v7.5a5 5 0 0 0 10 0V4.5" {s(fg, "2.0")}/>'
            f'<path d="M5.5 20h13" {s(ac, "2.2")}/>'
        ),
        "strikeout": (
            f'<path d="M16.5 6.8c-.7-1.4-2.3-2.3-4.5-2.3-2.5 0-4.2 1.2-4.2 3 0 1.4.8 2.2 2.2 2.8M7.5 17.2c.8 1.5 2.4 2.4 4.7 2.4 2.6 0 4.5-1.3 4.5-3.2 0-1.1-.5-1.9-1.4-2.5" {s(fg, "1.95")}/>'
            f'<path d="M4 12.2h16" {s(ac, "2.0")}/>'
        ),
        "subscript": (
            f'<path d="M5 6.5l8 10M13 6.5l-8 10" {s(fg, "2.0")}/>'
            f'<path d="M16.2 14.5c.3-1 1.1-1.5 2.2-1.5 1.2 0 2.1.7 2.1 1.8 0 1.2-1 2-2.6 3.1l-1.9 1.6h4.6" {s(ac, "1.8")}/>'
        ),
        "superscript": (
            f'<path d="M5 9.5l8 10M13 9.5l-8 10" {s(fg, "2.0")}/>'
            f'<path d="M16.2 6c.3-1 1.1-1.5 2.2-1.5 1.2 0 2.1.7 2.1 1.8 0 1.2-1 2-2.6 3.1L16 11h4.6" {s(ac, "1.8")}/>'
        ),
        "grow": (
            f'<path d="M4.5 18.5L9.5 6l5 12.5M6.3 14.5h6.4" {s(fg, "2.0")}/>'
            f'<path d="M16 9l2.5-3L21 9M18.5 6.2v5.5" {s(ac, "1.9")}/>'
        ),
        "shrink": (
            f'<path d="M4.5 18.5L9.5 7l5 11.5M6.3 14.8h6.4" {s(fg, "2.0")}/>'
            f'<path d="M16 11l2.5 3 2.5-3M18.5 13.8V8.2" {s(ac, "1.9")}/>'
        ),
        "color": (
            f'<path d="M6.5 16.5L12 4.5l5.5 12M8.4 12.8h7.2" {s(fg, "2.0")}/>'
            f'<rect x="4" y="18.5" width="16" height="3" rx="1.5" fill="{rd}"/>'
        ),
        "backcolor": (
            f'<path d="M14.5 4.5l5 5-8.5 8.5H6v-5z" fill="{asoft}" stroke="{fg}" stroke-width="{sw}" stroke-linejoin="round"/>'
            f'<rect x="4" y="19" width="16" height="2.8" rx="1.4" fill="{am}"/>'
        ),
        "backgroundcolor": (
            f'<path d="M11.5 4l6.5 6.5-6.2 6.2a2 2 0 0 1-2.8 0L4.3 12a2 2 0 0 1 0-2.8L9.5 4" fill="{asoft}" stroke="{fg}" stroke-width="{sw}" stroke-linejoin="round"/>'
            f'<path d="M19 14c1.4 1.6 2 2.6 2 3.5a2 2 0 0 1-4 0c0-.9.6-1.9 2-3.5z" fill="{ac}"/>'
            f'<rect x="4" y="19.5" width="16" height="2.5" rx="1.25" fill="{ac}"/>'
        ),
        "shadowed": (
            f'<path d="M8.5 18L13.5 6.5 18.5 18M10.2 14.5h6.6" {s(asoft, "2.4")}/>'
            f'<path d="M6 16.5L11 5l5 11.5M7.7 13h6.6" {s(fg, "2.0")}/>'
        ),
        "spacing": (
            f'<path d="M6 11.5L9.5 4l3.5 7.5M7.2 9.2h4.6M14.5 4h3a2 2 0 0 1 0 4h-3m0 0h3.3a2 2 0 0 1 0 4h-3.3V4" {s(fg, "1.6")}/>'
            f'<path d="M4.5 18h15M7 15.5L4.5 18 7 20.5M17 15.5L19.5 18 17 20.5" {s(ac, "1.8")}/>'
        ),

        # --- Paragraph & Alignment ---
        "leftpara": f'<path d="M4 6h16M4 10h10M4 14h16M4 18h11" {s(fg, "2.0")}/>',
        "centerpara": f'<path d="M4 6h16M7 10h10M4 14h16M7.5 18h9" {s(fg, "2.0")}/>',
        "rightpara": f'<path d="M4 6h16M10 10h10M4 14h16M9 18h11" {s(fg, "2.0")}/>',
        "justifypara": f'<path d="M4 6h16M4 10h16M4 14h16M4 18h16" {s(fg, "2.0")}/>',
        "alignleft": f'<path d="M4 6h16M4 10h10M4 14h16M4 18h11" {s(fg, "2.0")}/>',
        "alignhorizontalcenter": f'<path d="M4 6h16M7 10h10M4 14h16M7.5 18h9" {s(fg, "2.0")}/>',
        "alignright": f'<path d="M4 6h16M10 10h10M4 14h16M9 18h11" {s(fg, "2.0")}/>',
        "alignblock": f'<path d="M4 6h16M4 10h16M4 14h16M4 18h16" {s(fg, "2.0")}/>',
        "aligntop": (
            f'<path d="M4 5h16" {s(ac, "2.1")}/>'
            f'<path d="M6 9h12M6 13h8" {s(fg, "2.0")}/>'
        ),
        "alignvcenter": (
            f'<path d="M4 12h16" {s(ac, "2.0")}/>'
            f'<path d="M6.5 7.5h11M6.5 16.5h11" {s(fg, "2.0")}/>'
        ),
        "alignbottom": (
            f'<path d="M4 19h16" {s(ac, "2.1")}/>'
            f'<path d="M6 11h8M6 15h12" {s(fg, "2.0")}/>'
        ),
        "defaultbullet": (
            f'<circle cx="5.2" cy="6.5" r="1.4" fill="{ac}"/>'
            f'<circle cx="5.2" cy="12" r="1.4" fill="{ac}"/>'
            f'<circle cx="5.2" cy="17.5" r="1.4" fill="{ac}"/>'
            f'<path d="M9.5 6.5h10.5M9.5 12h10.5M9.5 17.5h10.5" {s(fg, "2.0")}/>'
        ),
        "defaultnumbering": (
            f'<path d="M4.2 5.2h1.2v3.3M4.2 8.5h2.4M4 12.2c.2-.6.7-.9 1.3-.9.7 0 1.2.4 1.2 1 0 .7-.7 1.1-2.3 2.1h2.4M4 17.2h2.2l-1 1.2c.7 0 1.2.4 1.2 1s-.5 1-1.3 1c-.6 0-1-.2-1.2-.6" {s(ac, "1.35")}/>'
            f'<path d="M9.5 6.5h10.5M9.5 12h10.5M9.5 17.5h10.5" {s(fg, "2.0")}/>'
        ),
        "incrementindent": (
            f'<path d="M4 5.5h16M11 10h9M11 14h9M4 18.5h16" {s(fg, "1.9")}/>'
            f'<path d="M4 9.5l3.5 2.5L4 14.5z" fill="{ac}"/>'
        ),
        "decrementindent": (
            f'<path d="M4 5.5h16M11 10h9M11 14h9M4 18.5h16" {s(fg, "1.9")}/>'
            f'<path d="M7.5 9.5L4 12l3.5 2.5z" fill="{ac}"/>'
        ),
        "linespacing": (
            f'<path d="M6.5 5v14M4 7.5L6.5 5 9 7.5M4 16.5L6.5 19 9 16.5" {s(ac, "1.8")}/>'
            f'<path d="M12 6.5h8M12 12h8M12 17.5h8" {s(fg, "2.0")}/>'
        ),
        "paraspaceincrease": (
            f'<path d="M6.5 4.5v6M4.3 6.7l2.2-2.2 2.2 2.2M6.5 19.5v-6M4.3 17.3l2.2 2.2 2.2-2.2" {s(gn, "1.75")}/>'
            f'<path d="M12 7h8M12 17h8" {s(fg, "2.1")}/>'
        ),
        "paraspacedecrease": (
            f'<path d="M6.5 4v5.5M4.3 7.3l2.2 2.2 2.2-2.2M6.5 20v-5.5M4.3 16.7l2.2-2.2 2.2 2.2" {s(rd, "1.75")}/>'
            f'<path d="M12 9.5h8M12 14.5h8" {s(fg, "2.1")}/>'
        ),
        "controlcodes": (
            f'<path d="M11 12.5H9.2a3.8 3.8 0 0 1 0-7.6H17M11.5 5v14.5M15.5 5v14.5" {s(fg, "1.95")}/>'
        ),
        "wraptext": (
            f'<path d="M4 6h16" {s(fg, "2.0")}/>'
            f'<path d="M4 11.5h13a3 3 0 0 1 0 6h-4.5" {s(ac, "2.0")}/>'
            f'<path d="M14.5 15l-2.5 2.5 2.5 2.5" {s(ac, "1.9")}/>'
            f'<path d="M4 17.5h5" {s(fg, "2.0")}/>'
        ),

        # --- Calc Number, Borders & Cells ---
        "numberformatcurrency": (
            f'<circle cx="12" cy="12" r="8.5" fill="{asoft}" stroke="{gn}" stroke-width="{sw}"/>'
            f'<path d="M12 6.5v11M14.8 9.2c-.3-1-1.3-1.7-2.8-1.7-1.6 0-2.7.8-2.7 2 0 1.4 1 1.9 2.8 2.4 1.8.4 2.9 1 2.9 2.4 0 1.4-1.2 2.2-3 2.2-1.6 0-2.7-.7-3-1.8" {s(gn, "1.75")}/>'
        ),
        "numberformatpercent": (
            f'<path d="M6.5 17.5l11-11" {s(ac, "2.1")}/>'
            f'<circle cx="7.5" cy="7.5" r="2.6" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<circle cx="16.5" cy="16.5" r="2.6" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
        ),
        "numberformatdecimal": (
            f'<circle cx="6.2" cy="17.5" r="1.4" fill="{ac}"/>'
            f'<ellipse cx="11.5" cy="12" rx="2.7" ry="4.8" {s(fg, "1.9")}/>'
            f'<ellipse cx="18.2" cy="12" rx="2.7" ry="4.8" {s(fg, "1.9")}/>'
        ),
        "numberformatincdecimals": (
            f'<circle cx="4.8" cy="15.2" r="1.2" fill="{fg}"/>'
            f'<ellipse cx="9.2" cy="10.8" rx="2.2" ry="4" {s(fg, "1.75")}/>'
            f'<ellipse cx="15.4" cy="10.8" rx="2.2" ry="4" {s(fg, "1.75")}/>'
            f'<path d="M18.5 18.5h3.2M20.1 16.9v3.2" {s(gn, "1.9")}/>'
            f'<path d="M12.5 19.2h3.5" {s(gn, "1.6")}/>'
        ),
        "numberformatdecdecimals": (
            f'<circle cx="4.8" cy="15.2" r="1.2" fill="{fg}"/>'
            f'<ellipse cx="9.2" cy="10.8" rx="2.2" ry="4" {s(fg, "1.75")}/>'
            f'<ellipse cx="15.4" cy="10.8" rx="2.2" ry="4" {s(fg, "1.75")}/>'
            f'<path d="M16.5 18.5h4.5" {s(rd, "2.0")}/>'
        ),
        "numberformatdate": (
            f'<rect x="3.5" y="5" width="17" height="15.5" rx="2.2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M3.5 9.8h17M8 3.2v3.6M16 3.2v3.6" {s(fg)}/>'
            f'<rect x="7.5" y="13" width="3" height="3" rx="0.6" fill="{ac}"/>'
            f'<rect x="13" y="13" width="3" height="3" rx="0.6" fill="{mu}"/>'
        ),
        "conditionalformatmenu": (
            f'<rect x="3.5" y="4" width="17" height="16" rx="2.2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<rect x="6.5" y="7" width="11" height="2.6" rx="1" fill="{gn}"/>'
            f'<rect x="6.5" y="11" width="7.5" height="2.6" rx="1" fill="{am}"/>'
            f'<rect x="6.5" y="15" width="4.8" height="2.6" rx="1" fill="{rd}"/>'
        ),
        "togglemergecells": (
            f'<rect x="3.5" y="4.5" width="17" height="15" rx="2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M3.5 9.5h17M3.5 14.5h17M9.2 4.5v5M14.8 4.5v5M9.2 14.5v5M14.8 14.5v5" {s(mu, "1.3")}/>'
            f'<path d="M6.5 12h11M8.5 10.2L6.5 12l2 1.8M15.5 10.2l2 1.8-2 1.8" {s(ac, "1.65")}/>'
        ),
        "setborderstyle": (
            f'<rect x="4" y="4" width="16" height="16" rx="2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M4 12h16M12 4v16" {s(ac, "1.6")}/>'
        ),
        "borderdialog": (
            f'<rect x="4" y="4" width="16" height="16" rx="2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M4 12h16M12 4v16" {s(ac, "1.6")}/>'
        ),
        "insertrowsbefore": (
            f'<rect x="3.5" y="4" width="17" height="5" rx="1.2" fill="{gn}" stroke="{fg}" stroke-width="1.4"/>'
            f'<rect x="3.5" y="11" width="17" height="9" rx="1.6" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M9.5 11v9M14.5 11v9M3.5 15.5h17" {s(mu, "1.2")}/>'
        ),
        "deleterows": (
            f'<rect x="3.5" y="4" width="17" height="16" rx="2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<rect x="3.5" y="9.5" width="17" height="5" fill="{rd}" opacity="0.35"/>'
            f'<path d="M9.5 4v16M14.5 4v16M3.5 9.5h17M3.5 14.5h17" {s(mu, "1.2")}/>'
            f'<path d="M8 12h8" {s(rd, "2.1")}/>'
        ),
        "insertcolumnsbefore": (
            f'<rect x="4" y="3.5" width="5" height="17" rx="1.2" fill="{gn}" stroke="{fg}" stroke-width="1.4"/>'
            f'<rect x="11" y="3.5" width="9" height="17" rx="1.6" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M11 9.5h9M11 14.5h9M15.5 3.5v17" {s(mu, "1.2")}/>'
        ),
        "deletecolumns": (
            f'<rect x="4" y="3.5" width="16" height="17" rx="2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<rect x="9.5" y="3.5" width="5" height="17" fill="{rd}" opacity="0.35"/>'
            f'<path d="M4 9.5h16M4 14.5h16M9.5 3.5v17M14.5 3.5v17" {s(mu, "1.2")}/>'
            f'<path d="M12 8v8" {s(rd, "2.1")}/>'
        ),
        "entirerow": (
            f'<rect x="3.5" y="4" width="17" height="16" rx="2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<rect x="3.5" y="9.5" width="17" height="5" fill="{ac}" opacity="0.5"/>'
            f'<path d="M3.5 9.5h17M3.5 14.5h17M9.5 4v16M14.5 4v16" {s(mu, "1.2")}/>'
        ),
        "entirecolumn": (
            f'<rect x="4" y="3.5" width="16" height="17" rx="2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<rect x="9.5" y="3.5" width="5" height="17" fill="{ac}" opacity="0.5"/>'
            f'<path d="M4 9.5h16M4 14.5h16M9.5 3.5v17M14.5 3.5v17" {s(mu, "1.2")}/>'
        ),
        "sortascending": (
            f'<path d="M6.5 18.5v-13M4 8l2.5-2.5L9 8" {s(ac, "2.0")}/>'
            f'<path d="M13 6.5h4.5M13 12h6M13 17.5h7.5" {s(fg, "2.0")}/>'
        ),
        "sortdescending": (
            f'<path d="M6.5 5.5v13M4 16l2.5 2.5L9 16" {s(ac, "2.0")}/>'
            f'<path d="M13 6.5h7.5M13 12h6M13 17.5h4.5" {s(fg, "2.0")}/>'
        ),
        "datafilterautofilter": (
            f'<path d="M4 5.5h16l-6.2 7.2v6.1l-3.6-1.8v-4.3z" fill="{asoft}" stroke="{fg}" stroke-width="{sw}" stroke-linejoin="round"/>'
        ),
        "autosum": (
            f'<path d="M17.5 5.5H6.5l6.5 6.5-6.5 6.5h11" {s(fg, "2.1")}/>'
        ),

        # --- Insert, Layout, Review, Slides & Drawing ---
        "inserttable": sheet_base,
        "insertgraphic": (
            f'<rect x="3.5" y="4.5" width="17" height="15" rx="2.4" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<circle cx="9" cy="9.5" r="1.8" fill="{am}"/>'
            f'<path d="M4.2 17.5l4.8-5 3.5 3.5 3.2-3.4 4.1 4.9" fill="none" stroke="{gn}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'
        ),
        "insertobjectchart": (
            f'<path d="M4 19.5h16" {s(fg, "1.9")}/>'
            f'<rect x="5.5" y="12.5" width="3.5" height="7" rx="1" fill="{asoft}" stroke="{fg}" stroke-width="1.5"/>'
            f'<rect x="10.3" y="6" width="3.5" height="13.5" rx="1" fill="{ac}"/>'
            f'<rect x="15" y="9.5" width="3.5" height="10" rx="1" fill="{gn}"/>'
        ),
        "hyperlinkdialog": (
            f'<path d="M10 13.5a4 4 0 0 0 5.6.3l2.4-2.4a4 4 0 0 0-5.6-5.6L11 7.2" {s(ac, "2.0")}/>'
            f'<path d="M14 10.5a4 4 0 0 0-5.6-.3L6 12.6a4 4 0 0 0 5.6 5.6l1.4-1.4" {s(fg, "2.0")}/>'
        ),
        "insertannotation": (
            f'<path d="M4 6a2.5 2.5 0 0 1 2.5-2.5h11A2.5 2.5 0 0 1 20 6v8.5a2.5 2.5 0 0 1-2.5 2.5H10l-4.5 3.5V17A2.5 2.5 0 0 1 4 14.5z" fill="{asoft}" stroke="{fg}" stroke-width="{sw}" stroke-linejoin="round"/>'
            f'<path d="M8 9h8M8 12.5h5" {s(ac, "1.75")}/>'
        ),
        "charmapcontrol": (
            f'<path d="M4 18.5h5.2a6.5 6.5 0 1 1 5.6 0H20" {s(fg, "2.0")}/>'
        ),
        "insertsymbol": (
            f'<path d="M4 18.5h5.2a6.5 6.5 0 1 1 5.6 0H20" {s(fg, "2.0")}/>'
        ),
        "drawtext": (
            f'<rect x="3.5" y="4.5" width="17" height="15" rx="2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M8 9h8M12 9v7" {s(ac, "2.0")}/>'
        ),
        "text": (
            f'<rect x="3.5" y="4.5" width="17" height="15" rx="2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M8 9h8M12 9v7" {s(ac, "2.0")}/>'
        ),
        "insertpagebreak": (
            f'<path d="M5 4h14v5H5zM5 15h14v5H5z" fill="{asoft}" stroke="{fg}" stroke-width="{sw}" stroke-linejoin="round"/>'
            f'<path d="M3 12h18" stroke="{ac}" stroke-width="1.9" stroke-dasharray="2.5 2.5" stroke-linecap="round"/>'
        ),
        "pagedialog": doc_new + f'<path d="M8 12.5h8M8 16h5" {s(mu, "1.6")}/>',
        "spellingandgrammardialog": (
            f'<path d="M5 13.5l3.5-8 3.5 8M6.2 11h4.6" {s(fg, "1.8")}/>'
            f'<path d="M13 16l2.8 2.8 4.8-5.6" {s(gn, "2.1")}/>'
        ),
        "spelldialog": (
            f'<path d="M5 13.5l3.5-8 3.5 8M6.2 11h4.6" {s(fg, "1.8")}/>'
            f'<path d="M13 16l2.8 2.8 4.8-5.6" {s(gn, "2.1")}/>'
        ),
        "spellonline": (
            f'<path d="M5 12.5l3.5-8 3.5 8M6.2 10h4.6M14 5.5h3.5a2 2 0 0 1 0 4H14m0 0h3.8a2 2 0 0 1 0 4H14v-8" {s(fg, "1.55")}/>'
            f'<path d="M4.5 17.5q2-2 4 0t4 0 4 0 3 0" {s(rd, "1.8")}/>'
        ),
        "insertslide": slide_base + f'<path d="M12 8v6M9 11h6" {s(gn, "2.0")}/>',
        "duplicateslide": (
            f'<rect x="7" y="7" width="13.5" height="10.5" rx="2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M16.5 7V5.8A2 2 0 0 0 14.5 3.8H5.5a2 2 0 0 0-2 2v7.4a2 2 0 0 0 2 2H7" {s(mu)}/>'
        ),
        "deleteslide": slide_base + f'<path d="M9.5 8.5l5 5M14.5 8.5l-5 5" {s(rd, "2.0")}/>',
        "slidemasterpage": (
            f'<rect x="3" y="4.5" width="18" height="13" rx="2.2" fill="{asoft}" stroke="{ac}" stroke-width="{sw}"/>'
            f'<path d="M7 9.5h10M7 13h6" {s(fg, "1.7")}/>'
            f'<path d="M12 17.5v3M8.5 20.5h7" {s(ac)}/>'
        ),
        "presentationlayout": (
            f'<rect x="3" y="4.5" width="18" height="13" rx="2.2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M3 9h18M9.5 9v8.5" {s(ac, "1.6")}/>'
        ),
        "presentation": (
            f'<rect x="3" y="4.5" width="18" height="13" rx="2.2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M10.2 8.5l5 2.5-5 2.5z" fill="{ac}"/>'
            f'<path d="M12 17.5v3M8.5 20.5h7" {s(fg)}/>'
        ),
        "presentationcurrentslide": (
            f'<rect x="3" y="4.5" width="18" height="13" rx="2.2" fill="{asoft}" stroke="{ac}" stroke-width="{sw}"/>'
            f'<path d="M10.2 8.5l5 2.5-5 2.5z" fill="{gn}"/>'
            f'<path d="M12 17.5v3M8.5 20.5h7" {s(fg)}/>'
        ),
        "basicshapes": (
            f'<circle cx="9" cy="14.5" r="5" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<rect x="11" y="4.5" width="9" height="9" rx="1.6" fill="{asoft}" stroke="{ac}" stroke-width="{sw}"/>'
        ),
        "line": (
            f'<path d="M5 19L19 5" {s(fg, "2.0")}/>'
            f'<circle cx="5" cy="19" r="1.8" fill="{ac}"/>'
            f'<circle cx="19" cy="5" r="1.8" fill="{ac}"/>'
        ),
        "selectobject": (
            f'<path d="M6.5 3.5l12 9.5-5.8.8 2.8 5.8-2.4 1.2-2.8-5.8-3.8 3.6z" fill="{asoft}" stroke="{fg}" stroke-width="1.75" stroke-linejoin="round"/>'
        ),
        "zoom": (
            f'<circle cx="10.8" cy="10.8" r="6" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M15.4 15.4L20 20" {s(fg, "2.1")}/>'
            f'<path d="M10.8 8.3v5M8.3 10.8h5" {s(ac, "1.8")}/>'
        ),
        "sidebar": (
            f'<rect x="3.5" y="4.5" width="17" height="15" rx="2.2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M14.5 4.5v15" {s(ac, "1.9")}/>'
        ),
        "menubar": (
            f'<rect x="3.5" y="4.5" width="17" height="15" rx="2.2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M3.5 9.5h17" {s(ac, "1.9")}/>'
        ),
        "optionstreedialog": (
            f'<circle cx="12" cy="12" r="3.2" fill="{asoft}" stroke="{ac}" stroke-width="{sw}"/>'
            f'<path d="M12 3.5v2.2M12 18.3v2.2M3.5 12h2.2M18.3 12h2.2M6 6l1.6 1.6M16.4 16.4L18 18M6 18l1.6-1.6M16.4 7.6L18 6" {s(fg, "2.0")}/>'
            f'<circle cx="12" cy="12" r="6.2" fill="none" stroke="{fg}" stroke-width="{sw}"/>'
        ),

        # --- Fase 3: MS Office ergonomics commands ---
        "selectall": (
            f'<rect x="4" y="4" width="16" height="16" rx="2.2" fill="{asoft}" stroke="{ac}" stroke-width="{sw}" stroke-dasharray="3 2.2"/>'
            f'<path d="M8 9h8M8 12h8M8 15h5" {s(fg, "1.8")}/>'
        ),
        "freezepanes": (
            f'<rect x="3.5" y="4" width="17" height="16" rx="2.2" fill="none" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M3.5 6.2A2.2 2.2 0 0 1 5.7 4h12.6a2.2 2.2 0 0 1 2.2 2.2V9.5H3.5z" fill="{asoft}"/>'
            f'<path d="M3.5 9.5H9.5V20H5.7A2.2 2.2 0 0 1 3.5 17.8z" fill="{asoft}"/>'
            f'<path d="M3.5 9.5h17M9.5 4v16" {s(ac, "2.0")}/>'
            f'<path d="M14.5 14.5h3M16 13v3" {s(ac, "1.7")}/>'
        ),
        "datadatapilotrun": (
            f'<rect x="3.5" y="4" width="17" height="16" rx="2.2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M3.5 9.5h17M9.5 4v16" {s(mu, "1.5")}/>'
            f'<path d="M13 17h3.5a2 2 0 0 0 2-2v-2.2" {s(ac, "1.9")}/>'
            f'<path d="M14.4 15.4L12.6 17l1.8 1.6M16.9 14.1L18.5 12.3l1.6 1.8" {s(ac, "1.6")}/>'
        ),
        "togglesheetgrid": (
            f'<rect x="3.5" y="4" width="17" height="16" rx="2.2" fill="none" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M3.5 9.3h17M3.5 14.6h17M9.2 4v16M14.8 4v16" {s(ac, "1.5")}/>'
        ),
        "viewrowcolumnheaders": (
            f'<rect x="3.5" y="4" width="17" height="16" rx="2.2" fill="none" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M3.5 6.2A2.2 2.2 0 0 1 5.7 4h12.6a2.2 2.2 0 0 1 2.2 2.2V9H3.5z" fill="{asoft}"/>'
            f'<path d="M3.5 9H8.8V20H5.7A2.2 2.2 0 0 1 3.5 17.8z" fill="{asoft}"/>'
            f'<path d="M3.5 9h17M8.8 4v16" {s(ac, "1.8")}/>'
            f'<path d="M13.5 6.5h2M5.5 13h1.5M5.5 16.5h1.5" {s(fg, "1.4")}/>'
        ),
        "datasort": (
            f'<path d="M7.5 18.5v-13M5 8l2.5-2.5L10 8" {s(ac, "2.0")}/>'
            f'<path d="M16.5 5.5v13M14 16l2.5 2.5L19 16" {s(fg, "2.0")}/>'
        ),
        "insertpageheader": (
            f'<rect x="4.5" y="3.5" width="15" height="17" rx="2" fill="none" stroke="{fg}" stroke-width="{sw}"/>'
            f'<rect x="6.8" y="6" width="10.4" height="3.2" rx="1" fill="{ac}"/>'
            f'<path d="M7.5 13h9M7.5 16.5h6.5" {s(mu, "1.5")}/>'
        ),
        "insertpagefooter": (
            f'<rect x="4.5" y="3.5" width="15" height="17" rx="2" fill="none" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M7.5 7.5h9M7.5 11h6.5" {s(mu, "1.5")}/>'
            f'<rect x="6.8" y="14.8" width="10.4" height="3.2" rx="1" fill="{ac}"/>'
        ),

        # --- Fase 3 (Impress): PowerPoint ergonomics commands ---
        "slidechangewindow": (
            f'<rect x="3" y="5" width="18" height="14" rx="2.4" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M9.5 12h6M13 9l3 3-3 3" {s(ac, "2.0")}/>'
            f'<path d="M6.5 9.5v5" {s(mu, "1.6")}/>'
        ),
        "customanimation": (
            f'<path d="M13.5 4l1.7 4.2L19.5 9.5l-3.6 2.8 1.1 4.4-3.5-2.4-3.5 2.4 1.1-4.4L7.5 9.5l4.3-1.3z" fill="{asoft}" stroke="{am}" stroke-width="1.7" stroke-linejoin="round"/>'
            f'<path d="M4 16.5l3-3M4.5 20l4.5-4.5" {s(ac, "1.7")}/>'
        ),
        "slidesetup": (
            f'<rect x="2.8" y="5.5" width="18.4" height="13" rx="2.2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M6.5 9.5L4.8 12l1.7 2.5M17.5 9.5l1.7 2.5-1.7 2.5M8.5 12h7" {s(ac, "1.7")}/>'
        ),
        "selectbackground": (
            f'<rect x="3" y="4.5" width="18" height="15" rx="2.2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<circle cx="8.5" cy="9.2" r="1.7" fill="{am}"/>'
            f'<path d="M4 17l5-5 3.2 3.2L15.5 12 20 17" fill="none" stroke="{gn}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'
        ),
        "gridvisible": (
            f'<rect x="3.5" y="3.5" width="17" height="17" rx="2.2" fill="none" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M3.5 9.2h17M3.5 14.8h17M9.2 3.5v17M14.8 3.5v17" stroke="{ac}" stroke-width="1.4" stroke-dasharray="2.2 1.8"/>'
        ),
        "normalmultipanegui": (
            f'<rect x="3" y="4.5" width="18" height="15" rx="2.2" fill="none" stroke="{fg}" stroke-width="{sw}"/>'
            f'<rect x="4.6" y="6.2" width="3.8" height="11.6" rx="0.9" fill="{asoft}" stroke="{ac}" stroke-width="1.2"/>'
            f'<rect x="10.2" y="7" width="8.8" height="10" rx="1.2" fill="{asoft}" stroke="{fg}" stroke-width="1.3"/>'
        ),
        "diamode": (
            f'<rect x="3.5" y="4.5" width="7.2" height="6.2" rx="1.4" fill="{asoft}" stroke="{fg}" stroke-width="1.6"/>'
            f'<rect x="13.3" y="4.5" width="7.2" height="6.2" rx="1.4" fill="{asoft}" stroke="{ac}" stroke-width="1.6"/>'
            f'<rect x="3.5" y="13.3" width="7.2" height="6.2" rx="1.4" fill="{asoft}" stroke="{ac}" stroke-width="1.6"/>'
            f'<rect x="13.3" y="13.3" width="7.2" height="6.2" rx="1.4" fill="{asoft}" stroke="{fg}" stroke-width="1.6"/>'
        ),
        "notesmode": (
            f'<rect x="4" y="3.5" width="16" height="9.2" rx="1.8" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M5.5 16h13M5.5 19.5h9" {s(ac, "1.9")}/>'
        ),

        # --- Fase 3 (Draw): Visio/Office ergonomics commands ---
        "connectortoolbox": (
            f'<circle cx="5.5" cy="6.5" r="2.2" fill="{asoft}" stroke="{ac}" stroke-width="{sw}"/>'
            f'<circle cx="18.5" cy="17.5" r="2.2" fill="{asoft}" stroke="{ac}" stroke-width="{sw}"/>'
            f'<path d="M7.7 6.5h2.5a1.8 1.8 0 0 1 1.8 1.8v7.4a1.8 1.8 0 0 0 1.8 1.8h2.5" {s(fg, "1.9")}/>'
        ),
        "formatgroup": (
            f'<rect x="3.5" y="3.5" width="17" height="17" rx="2" fill="none" stroke="{ac}" stroke-width="1.5" stroke-dasharray="2.5 2"/>'
            f'<rect x="6.8" y="6.8" width="6.6" height="6.6" rx="1.2" fill="{asoft}" stroke="{fg}" stroke-width="1.6"/>'
            f'<circle cx="14.5" cy="14.5" r="3.4" fill="{asoft}" stroke="{fg}" stroke-width="1.6"/>'
        ),
        "formatungroup": (
            f'<rect x="4" y="4" width="6.8" height="6.8" rx="1.2" fill="{asoft}" stroke="{fg}" stroke-width="1.6"/>'
            f'<circle cx="16.2" cy="16.2" r="3.5" fill="{asoft}" stroke="{fg}" stroke-width="1.6"/>'
            f'<path d="M13 5h5M18 5v5M5 14v5M5 19h5" {s(rd, "1.6")}/>'
        ),
        "bringtofront": (
            f'<rect x="10.5" y="10.5" width="9.5" height="9.5" rx="1.8" fill="{asoft}" stroke="{mu}" stroke-width="1.6"/>'
            f'<rect x="4" y="4" width="10.5" height="10.5" rx="2" fill="{asoft}" stroke="{ac}" stroke-width="2.0"/>'
        ),
        "sendtoback": (
            f'<rect x="4" y="4" width="9.5" height="9.5" rx="1.8" fill="{asoft}" stroke="{ac}" stroke-width="1.9"/>'
            f'<rect x="9.5" y="9.5" width="10.5" height="10.5" rx="2" fill="{fg}" opacity="0.22" stroke="{fg}" stroke-width="1.9"/>'
        ),
        "objectalign": (
            f'<path d="M4.5 4v16" {s(ac, "2.1")}/>'
            f'<rect x="8" y="6.5" width="11.5" height="4" rx="1.2" fill="{asoft}" stroke="{fg}" stroke-width="1.6"/>'
            f'<rect x="8" y="13.5" width="7.5" height="4" rx="1.2" fill="{asoft}" stroke="{fg}" stroke-width="1.6"/>'
        ),
        "pagesetup": (
            f'<rect x="4.5" y="4.5" width="15" height="15" rx="2.2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M8 9.5L6.2 12 8 14.5M16 9.5l1.8 2.5L16 14.5M7 12h10" {s(ac, "1.5")}/>'
        ),
        "helplinesmove": (
            f'<path d="M3.5 12h17M12 3.5v17" stroke="{ac}" stroke-width="1.6" stroke-dasharray="2.5 2"/>'
            f'<rect x="8.5" y="8.5" width="7" height="7" rx="1.4" fill="{asoft}" stroke="{fg}" stroke-width="1.7"/>'
        ),
        "zoompage": (
            f'<rect x="4" y="4" width="16" height="16" rx="2.4" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M8 10V8h2M14 8h2v2M16 14v2h-2M10 16H8v-2" {s(ac, "1.9")}/>'
        ),
        "zoom100percent": (
            f'<rect x="3.5" y="5" width="17" height="14" rx="2.4" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M7.8 9.5L9.2 8.5v7M14.8 9.5l1.4-1v7" {s(fg, "1.8")}/>'
            f'<circle cx="12" cy="10.2" r="0.9" fill="{ac}"/>'
            f'<circle cx="12" cy="14" r="0.9" fill="{ac}"/>'
        ),
        "insertpage": doc_new + f'<path d="M12 11.5v6M9 14.5h6" {s(gn, "2.0")}/>',
        "duplicatepage": (
            f'<rect x="8.5" y="6.5" width="11" height="14" rx="2" fill="{asoft}" stroke="{fg}" stroke-width="{sw}"/>'
            f'<path d="M15.5 6.5V5.2a2 2 0 0 0-2-2H6.5a2 2 0 0 0-2 2v11.3a2 2 0 0 0 2 2h2" {s(mu)}/>'
        ),
    }

    return icons
