#!/usr/bin/env python3
"""Build Microsoft Office-inspired Notebookbar .ui overrides for Writer, Calc, Impress, and Draw.

Patches the system's installed LibreOffice notebookbar.ui files cleanly at build
time so widget versions and all unrelated tabs stay 100% compatible with the
installed LibreOffice release.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from i18n import load_labels
from lo_paths import find_config_dirs


def _find_ui_file(module: str, runtime: str = "auto") -> Path:
    for cfg_dir in find_config_dirs(runtime=runtime):
        candidate = cfg_dir / "soffice.cfg" / "modules" / module / "ui" / "notebookbar.ui"
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"Could not locate system notebookbar.ui for module {module!r}")


def _prop(parent: ET.Element, name: str, value: str, **attrs: str) -> ET.Element:
    el = ET.SubElement(parent, "property", {"name": name, **attrs})
    el.text = value
    return el


def make_tool_button(
    btn_id: str,
    action_name: str,
    tooltip: str | None = None,
    force_tooltip: bool = False,
) -> ET.Element:
    child = ET.Element("child")
    btn = ET.SubElement(child, "object", {"class": "GtkToolButton", "id": btn_id})
    _prop(btn, "visible", "True")
    _prop(btn, "can-focus", "False")
    _prop(btn, "action-name", action_name)
    # Omit tooltip-text by default so LibreOffice translates buttons natively into 100+ languages.
    if force_tooltip and tooltip:
        _prop(btn, "tooltip-text", tooltip)
    packing = ET.SubElement(child, "packing")
    _prop(packing, "expand", "False")
    _prop(packing, "homogeneous", "True")
    return child


def make_toolbox(
    box_id: str,
    buttons: list[ET.Element],
    toolbar_style: str = "icons",
    icon_size: str = "1",
    left: int = 0,
    top: int = 0,
    width: int = 1,
    height: int = 1,
    valign: str = "center",
    vexpand: bool = False,
) -> ET.Element:
    child = ET.Element("child")
    tb = ET.SubElement(child, "object", {"class": "sfxlo-NotebookbarToolBox", "id": box_id})
    _prop(tb, "visible", "True")
    _prop(tb, "can-focus", "True")
    _prop(tb, "valign", valign)
    if vexpand:
        _prop(tb, "vexpand", "True")
    _prop(tb, "toolbar-style", toolbar_style)
    _prop(tb, "show-arrow", "False")
    _prop(tb, "icon_size", icon_size)
    for btn in buttons:
        tb.append(btn)
    packing = ET.SubElement(child, "packing")
    _prop(packing, "left-attach", str(left))
    _prop(packing, "top-attach", str(top))
    if width > 1:
        _prop(packing, "width", str(width))
    if height > 1:
        _prop(packing, "height", str(height))
    return child


def make_separator(sep_id: str, left: int, top: int = 0, height: int = 3) -> ET.Element:
    child = ET.Element("child")
    sep = ET.SubElement(child, "object", {"class": "GtkSeparator", "id": sep_id})
    _prop(sep, "visible", "True")
    _prop(sep, "can-focus", "False")
    _prop(sep, "orientation", "vertical")
    packing = ET.SubElement(child, "packing")
    _prop(packing, "left-attach", str(left))
    _prop(packing, "top-attach", str(top))
    _prop(packing, "height", str(height))
    return child


def make_group_grid(
    grid_id: str,
    label_id: str,
    label_text: str,
    children: list[ET.Element],
    label_left: int,
    label_span: int,
    position: int,
) -> ET.Element:
    child = ET.Element("child")
    grid = ET.SubElement(child, "object", {"class": "GtkGrid", "id": grid_id})
    _prop(grid, "visible", "True")
    _prop(grid, "can-focus", "False")
    _prop(grid, "margin-start", "3")
    _prop(grid, "margin-end", "6")
    _prop(grid, "margin-top", "6")
    _prop(grid, "margin-bottom", "6")
    _prop(grid, "row-spacing", "3")
    _prop(grid, "column-spacing", "3")

    for item in children:
        grid.append(item)

    lbl_child = ET.SubElement(grid, "child")
    lbl = ET.SubElement(lbl_child, "object", {"class": "GtkLabel", "id": label_id})
    _prop(lbl, "visible", "True")
    _prop(lbl, "can-focus", "False")
    _prop(lbl, "valign", "end")
    _prop(lbl, "vexpand", "True")
    _prop(lbl, "label", label_text)
    attrs = ET.SubElement(lbl, "attributes")
    ET.SubElement(attrs, "attribute", {"name": "style", "value": "italic"})
    ET.SubElement(attrs, "attribute", {"name": "scale", "value": "0.9"})
    lbl_packing = ET.SubElement(lbl_child, "packing")
    _prop(lbl_packing, "left-attach", str(label_left))
    _prop(lbl_packing, "top-attach", "2")
    if label_span > 1:
        _prop(lbl_packing, "width", str(label_span))

    outer_packing = ET.SubElement(child, "packing")
    _prop(outer_packing, "expand", "False")
    _prop(outer_packing, "fill", "True")
    _prop(outer_packing, "position", str(position))
    return child


def _find_by_id_optional(root: ET.Element, target_id: str) -> ET.Element | None:
    for el in root.iter("object"):
        if el.attrib.get("id") == target_id:
            return el
    return None


def _find_by_id(root: ET.Element, target_id: str) -> ET.Element:
    found = _find_by_id_optional(root, target_id)
    if found is not None:
        return found
    raise KeyError(f"Expected object id={target_id!r} not found in notebookbar.ui")


def _find_toolbox_with_action(container: ET.Element, actions: set[str]) -> ET.Element | None:
    for el in container.iter("object"):
        if el.attrib.get("class") != "sfxlo-NotebookbarToolBox":
            continue
        for prop in el.iter("property"):
            if prop.attrib.get("name") == "action-name" and prop.text in actions:
                return el
    return None


def _next_position(container: ET.Element) -> int:
    return sum(1 for ch in container if ch.tag == "child")


def patch_writer(root: ET.Element, labels: dict[str, str] | None = None) -> None:
    lbl = labels if labels is not None else load_labels("en")
    pmhb_home = _find_by_id(root, "pmhbHome")

    # 1. Home -> Paragraph: surface Borders right next to Shading
    color_and_code = _find_by_id_optional(root, "bxHomeColorAndCode") or _find_toolbox_with_action(
        pmhb_home, {".uno:BackgroundColor", ".uno:ControlCodes"}
    )
    edit_bot_buttons = [
        make_tool_button("mo_btnWriterHomeComment", ".uno:InsertAnnotation", "Comment"),
    ]
    if color_and_code is not None:
        color_and_code.append(
            make_tool_button("mo_btnWriterHomeBorders", ".uno:BorderDialog", "Borders")
        )
    else:
        edit_bot_buttons.append(
            make_tool_button("mo_btnWriterHomeBorders", ".uno:BorderDialog", "Borders")
        )

    # 2. Home -> Editing group (Find, Select All, Spelling, Comment)
    editing_group = make_group_grid(
        grid_id="mo_gdWriterHomeEditing",
        label_id="mo_lbWriterHomeEditing",
        label_text=lbl["writer_editing"],
        children=[
            make_separator("mo_sepWriterHomeEditing", left=0, top=0, height=3),
            make_toolbox(
                "mo_bxWriterHomeFind",
                [make_tool_button("mo_btnWriterHomeFind", ".uno:SearchDialog", "Find and Replace")],
                toolbar_style="both",
                icon_size="3",
                left=1,
                top=0,
                height=2,
                vexpand=True,
            ),
            make_toolbox(
                "mo_bxWriterHomeEditTop",
                [
                    make_tool_button("mo_btnWriterHomeSelectAll", ".uno:SelectAll", "Select All"),
                    make_tool_button("mo_btnWriterHomeSpell", ".uno:SpellingAndGrammarDialog", "Spelling"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=2,
                top=0,
            ),
            make_toolbox(
                "mo_bxWriterHomeEditBot",
                edit_bot_buttons,
                toolbar_style="both-horiz",
                icon_size="1",
                left=2,
                top=1,
            ),
        ],
        label_left=1,
        label_span=2,
        position=_next_position(pmhb_home),
    )
    pmhb_home.append(editing_group)

    # 3. Layout -> Page Setup / Header & Footer group
    pmhb_layout = _find_by_id(root, "pmhbLayout")
    hf_group = make_group_grid(
        grid_id="mo_gdWriterLayoutHF",
        label_id="mo_lbWriterLayoutHF",
        label_text=lbl["writer_header_footer"],
        children=[
            make_separator("mo_sepWriterLayoutHF", left=0, top=0, height=3),
            make_toolbox(
                "mo_bxWriterLayoutPageSetup",
                [make_tool_button("mo_btnWriterLayoutPageSetup", ".uno:PageDialog", "Page Style")],
                toolbar_style="both",
                icon_size="3",
                left=1,
                top=0,
                height=2,
                vexpand=True,
            ),
            make_toolbox(
                "mo_bxWriterLayoutHeader",
                [make_tool_button("mo_btnWriterLayoutHeader", ".uno:InsertPageHeader", "Insert Header")],
                toolbar_style="both-horiz",
                icon_size="1",
                left=2,
                top=0,
            ),
            make_toolbox(
                "mo_bxWriterLayoutFooter",
                [make_tool_button("mo_btnWriterLayoutFooter", ".uno:InsertPageFooter", "Insert Footer")],
                toolbar_style="both-horiz",
                icon_size="1",
                left=2,
                top=1,
            ),
        ],
        label_left=1,
        label_span=2,
        position=_next_position(pmhb_layout),
    )
    pmhb_layout.append(hf_group)


def patch_calc(root: ET.Element, labels: dict[str, str] | None = None) -> None:
    lbl = labels if labels is not None else load_labels("en")
    pmhb_home = _find_by_id(root, "pmhbHome")

    # 1. Home -> Editing group (AutoSum, Sort A-Z/Z-A/Sort, Filter, Find, Clear Formatting)
    editing_group = make_group_grid(
        grid_id="mo_gdCalcHomeEditing",
        label_id="mo_lbCalcHomeEditing",
        label_text=lbl["calc_editing"],
        children=[
            make_toolbox(
                "mo_bxCalcHomeAutoSum",
                [make_tool_button("mo_btnCalcHomeAutoSum", ".uno:AutoSum", "AutoSum")],
                toolbar_style="both",
                icon_size="3",
                left=0,
                top=0,
                height=2,
                vexpand=True,
            ),
            make_toolbox(
                "mo_bxCalcHomeEditTop",
                [
                    make_tool_button("mo_btnCalcHomeSortAsc", ".uno:SortAscending", "Sort Ascending"),
                    make_tool_button("mo_btnCalcHomeSortDesc", ".uno:SortDescending", "Sort Descending"),
                    make_tool_button("mo_btnCalcHomeDataSort", ".uno:DataSort", "Sort..."),
                    make_tool_button("mo_btnCalcHomeFilter", ".uno:DataFilterAutoFilter", "AutoFilter"),
                ],
                toolbar_style="icons",
                icon_size="1",
                left=1,
                top=0,
            ),
            make_toolbox(
                "mo_bxCalcHomeEditBot",
                [
                    make_tool_button("mo_btnCalcHomeFind", ".uno:SearchDialog", "Find and Replace"),
                    make_tool_button("mo_btnCalcHomeClearFmt", ".uno:ResetAttributes", "Clear Direct Formatting"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=1,
                top=1,
            ),
            make_separator("mo_sepCalcHomeEditing", left=2, top=0, height=3),
        ],
        label_left=0,
        label_span=2,
        position=_next_position(pmhb_home),
    )
    pmhb_home.append(editing_group)

    # 2. Home -> Sheet Tools group (Freeze Panes, Pivot Table, Chart, Comment)
    sheet_tools_group = make_group_grid(
        grid_id="mo_gdCalcHomeSheetTools",
        label_id="mo_lbCalcHomeSheetTools",
        label_text=lbl["calc_sheet_tools"],
        children=[
            make_toolbox(
                "mo_bxCalcHomeFreeze",
                [make_tool_button("mo_btnCalcHomeFreeze", ".uno:FreezePanes", "Freeze Rows and Columns")],
                toolbar_style="both",
                icon_size="3",
                left=0,
                top=0,
                height=2,
                vexpand=True,
            ),
            make_toolbox(
                "mo_bxCalcHomeToolsTop",
                [
                    make_tool_button("mo_btnCalcHomePivot", ".uno:DataDataPilotRun", "Pivot Table"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=1,
                top=0,
            ),
            make_toolbox(
                "mo_bxCalcHomeToolsBot",
                [
                    make_tool_button("mo_btnCalcHomeChart", ".uno:InsertObjectChart", "Insert Chart"),
                    make_tool_button("mo_btnCalcHomeComment", ".uno:InsertAnnotation", "Insert Comment"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=1,
                top=1,
            ),
        ],
        label_left=0,
        label_span=2,
        position=_next_position(pmhb_home),
    )
    pmhb_home.append(sheet_tools_group)

    # 3. Layout -> Sheet Options group (Gridlines, Headers, Print Preview)
    pmhb_layout = _find_by_id(root, "pmhbLayout")
    sheet_opts_group = make_group_grid(
        grid_id="mo_gdCalcLayoutSheetOpts",
        label_id="mo_lbCalcLayoutSheetOpts",
        label_text=lbl["calc_sheet_options"],
        children=[
            make_separator("mo_sepCalcLayoutSheetOpts", left=0, top=0, height=3),
            make_toolbox(
                "mo_bxCalcLayoutOptsTop",
                [
                    make_tool_button("mo_btnCalcLayoutGrid", ".uno:ToggleSheetGrid", "View Grid Lines"),
                    make_tool_button("mo_btnCalcLayoutHeaders", ".uno:ViewRowColumnHeaders", "View Headers"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=1,
                top=0,
            ),
            make_toolbox(
                "mo_bxCalcLayoutOptsBot",
                [
                    make_tool_button("mo_btnCalcLayoutPreview", ".uno:PrintPreview", "Print Preview"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=1,
                top=1,
            ),
        ],
        label_left=1,
        label_span=1,
        position=_next_position(pmhb_layout),
    )
    pmhb_layout.append(sheet_opts_group)


def patch_impress(root: ET.Element, labels: dict[str, str] | None = None) -> None:
    lbl = labels if labels is not None else load_labels("en")
    pmhb_home = _find_by_id(root, "pmhbHome")

    # 1. Home -> Insert & Draw group (Text, Image, Table, Chart, Shapes, Comment, Find)
    insert_group = make_group_grid(
        grid_id="mo_gdImpressHomeInsert",
        label_id="mo_lbImpressHomeInsert",
        label_text=lbl["impress_insert_draw"],
        children=[
            make_separator("mo_sepImpressHomeInsert", left=0, top=0, height=3),
            make_toolbox(
                "mo_bxImpressHomeText",
                [make_tool_button("mo_btnImpressHomeText", ".uno:Text", "Text Box")],
                toolbar_style="both",
                icon_size="3",
                left=1,
                top=0,
                height=2,
                vexpand=True,
            ),
            make_toolbox(
                "mo_bxImpressHomeInsertTop",
                [
                    make_tool_button("mo_btnImpressHomeImage", ".uno:InsertGraphic", "Insert Image"),
                    make_tool_button("mo_btnImpressHomeTable", ".uno:InsertTable", "Insert Table"),
                    make_tool_button("mo_btnImpressHomeChart", ".uno:InsertObjectChart", "Insert Chart"),
                ],
                toolbar_style="icons",
                icon_size="1",
                left=2,
                top=0,
            ),
            make_toolbox(
                "mo_bxImpressHomeInsertBot",
                [
                    make_tool_button("mo_btnImpressHomeShapes", ".uno:BasicShapes", "Shapes"),
                    make_tool_button("mo_btnImpressHomeLine", ".uno:Line", "Line"),
                    make_tool_button("mo_btnImpressHomeComment", ".uno:InsertAnnotation", "Comment"),
                ],
                toolbar_style="icons",
                icon_size="1",
                left=2,
                top=1,
            ),
        ],
        label_left=1,
        label_span=2,
        position=_next_position(pmhb_home),
    )
    pmhb_home.append(insert_group)

    # 2. Home -> Present group (Start from First, From Current, Transitions, Animations)
    present_group = make_group_grid(
        grid_id="mo_gdImpressHomePresent",
        label_id="mo_lbImpressHomePresent",
        label_text=lbl["impress_present"],
        children=[
            make_separator("mo_sepImpressHomePresent", left=0, top=0, height=3),
            make_toolbox(
                "mo_bxImpressHomePresent",
                [make_tool_button("mo_btnImpressHomePresent", ".uno:Presentation", "Start from First Slide")],
                toolbar_style="both",
                icon_size="3",
                left=1,
                top=0,
                height=2,
                vexpand=True,
            ),
            make_toolbox(
                "mo_bxImpressHomePresentTop",
                [
                    make_tool_button("mo_btnImpressHomePresentCur", ".uno:PresentationCurrentSlide", "From Current Slide"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=2,
                top=0,
            ),
            make_toolbox(
                "mo_bxImpressHomePresentBot",
                [
                    make_tool_button("mo_btnImpressHomeTransitions", ".uno:SlideChangeWindow", "Slide Transition"),
                    make_tool_button("mo_btnImpressHomeAnimations", ".uno:CustomAnimation", "Animation"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=2,
                top=1,
            ),
        ],
        label_left=1,
        label_span=2,
        position=_next_position(pmhb_home),
    )
    pmhb_home.append(present_group)

    # 3. Layout -> Slide Design group (Slide Properties, Background, Grid)
    pmhb_layout = _find_by_id(root, "pmhbLayout")
    design_group = make_group_grid(
        grid_id="mo_gdImpressLayoutDesign",
        label_id="mo_lbImpressLayoutDesign",
        label_text=lbl["impress_slide_design"],
        children=[
            make_separator("mo_sepImpressLayoutDesign", left=0, top=0, height=3),
            make_toolbox(
                "mo_bxImpressLayoutSetup",
                [make_tool_button("mo_btnImpressLayoutSetup", ".uno:SlideSetup", "Slide Properties")],
                toolbar_style="both",
                icon_size="3",
                left=1,
                top=0,
                height=2,
                vexpand=True,
            ),
            make_toolbox(
                "mo_bxImpressLayoutDesignTop",
                [
                    make_tool_button("mo_btnImpressLayoutBg", ".uno:SelectBackground", "Set Background Image"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=2,
                top=0,
            ),
            make_toolbox(
                "mo_bxImpressLayoutDesignBot",
                [
                    make_tool_button("mo_btnImpressLayoutGrid", ".uno:GridVisible", "Display Grid"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=2,
                top=1,
            ),
        ],
        label_left=1,
        label_span=2,
        position=_next_position(pmhb_layout),
    )
    pmhb_layout.append(design_group)

    # 4. Layout -> Slide Views group (Normal, Slide Sorter, Notes, Master View)
    views_group = make_group_grid(
        grid_id="mo_gdImpressLayoutViews",
        label_id="mo_lbImpressLayoutViews",
        label_text=lbl["impress_slide_views"],
        children=[
            make_separator("mo_sepImpressLayoutViews", left=0, top=0, height=3),
            make_toolbox(
                "mo_bxImpressLayoutViewsTop",
                [
                    make_tool_button("mo_btnImpressLayoutNormal", ".uno:NormalMultiPaneGUI", "Normal View"),
                    make_tool_button("mo_btnImpressLayoutSorter", ".uno:DiaMode", "Slide Sorter"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=1,
                top=0,
            ),
            make_toolbox(
                "mo_bxImpressLayoutViewsBot",
                [
                    make_tool_button("mo_btnImpressLayoutNotes", ".uno:NotesMode", "Notes View"),
                    make_tool_button("mo_btnImpressLayoutMaster", ".uno:SlideMasterPage", "Master Slide"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=1,
                top=1,
            ),
        ],
        label_left=1,
        label_span=1,
        position=_next_position(pmhb_layout),
    )
    pmhb_layout.append(views_group)


def patch_draw(root: ET.Element, labels: dict[str, str] | None = None) -> None:
    lbl = labels if labels is not None else load_labels("en")
    pmhb_home = _find_by_id(root, "pmhbHome")

    # 1. Home -> Shapes & Insert group (Text, Shapes, Line, Connector, Image, Table, PDF)
    insert_group = make_group_grid(
        grid_id="mo_gdDrawHomeInsert",
        label_id="mo_lbDrawHomeInsert",
        label_text=lbl["draw_shapes_insert"],
        children=[
            make_separator("mo_sepDrawHomeInsert", left=0, top=0, height=3),
            make_toolbox(
                "mo_bxDrawHomeText",
                [make_tool_button("mo_btnDrawHomeText", ".uno:Text", "Text Box")],
                toolbar_style="both",
                icon_size="3",
                left=1,
                top=0,
                height=2,
                vexpand=True,
            ),
            make_toolbox(
                "mo_bxDrawHomeInsertTop",
                [
                    make_tool_button("mo_btnDrawHomeShapes", ".uno:BasicShapes", "Shapes"),
                    make_tool_button("mo_btnDrawHomeLine", ".uno:Line", "Line"),
                    make_tool_button("mo_btnDrawHomeConnector", ".uno:ConnectorToolbox", "Connectors"),
                ],
                toolbar_style="icons",
                icon_size="1",
                left=2,
                top=0,
            ),
            make_toolbox(
                "mo_bxDrawHomeInsertBot",
                [
                    make_tool_button("mo_btnDrawHomeImage", ".uno:InsertGraphic", "Insert Image"),
                    make_tool_button("mo_btnDrawHomeTable", ".uno:InsertTable", "Insert Table"),
                    make_tool_button("mo_btnDrawHomePdf", ".uno:ExportDirectToPDF", "Export as PDF"),
                ],
                toolbar_style="icons",
                icon_size="1",
                left=2,
                top=1,
            ),
        ],
        label_left=1,
        label_span=2,
        position=_next_position(pmhb_home),
    )
    pmhb_home.append(insert_group)

    # 2. Home -> Arrange group (Group, Ungroup, Bring to Front, Send to Back, Align)
    arrange_group = make_group_grid(
        grid_id="mo_gdDrawHomeArrange",
        label_id="mo_lbDrawHomeArrange",
        label_text=lbl["draw_arrange"],
        children=[
            make_separator("mo_sepDrawHomeArrange", left=0, top=0, height=3),
            make_toolbox(
                "mo_bxDrawHomeGroup",
                [make_tool_button("mo_btnDrawHomeGroup", ".uno:FormatGroup", "Group")],
                toolbar_style="both",
                icon_size="3",
                left=1,
                top=0,
                height=2,
                vexpand=True,
            ),
            make_toolbox(
                "mo_bxDrawHomeArrangeTop",
                [
                    make_tool_button("mo_btnDrawHomeUngroup", ".uno:FormatUngroup", "Ungroup"),
                    make_tool_button("mo_btnDrawHomeFront", ".uno:BringToFront", "Bring to Front"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=2,
                top=0,
            ),
            make_toolbox(
                "mo_bxDrawHomeArrangeBot",
                [
                    make_tool_button("mo_btnDrawHomeBack", ".uno:SendToBack", "Send to Back"),
                    make_tool_button("mo_btnDrawHomeAlign", ".uno:ObjectAlign", "Align"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=2,
                top=1,
            ),
        ],
        label_left=1,
        label_span=2,
        position=_next_position(pmhb_home),
    )
    pmhb_home.append(arrange_group)

    # 3. Layout -> Canvas & Zoom group (Page Properties, Grid, Guides, Fit Page, 100%)
    pmhb_layout = _find_by_id(root, "pmhbLayout")
    canvas_group = make_group_grid(
        grid_id="mo_gdDrawLayoutCanvas",
        label_id="mo_lbDrawLayoutCanvas",
        label_text=lbl["draw_canvas_zoom"],
        children=[
            make_separator("mo_sepDrawLayoutCanvas", left=0, top=0, height=3),
            make_toolbox(
                "mo_bxDrawLayoutPageSetup",
                [make_tool_button("mo_btnDrawLayoutPageSetup", ".uno:PageSetup", "Page Properties")],
                toolbar_style="both",
                icon_size="3",
                left=1,
                top=0,
                height=2,
                vexpand=True,
            ),
            make_toolbox(
                "mo_bxDrawLayoutCanvasTop",
                [
                    make_tool_button("mo_btnDrawLayoutGrid", ".uno:GridVisible", "Display Grid"),
                    make_tool_button("mo_btnDrawLayoutGuides", ".uno:HelplinesMove", "Helplines"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=2,
                top=0,
            ),
            make_toolbox(
                "mo_bxDrawLayoutCanvasBot",
                [
                    make_tool_button("mo_btnDrawLayoutZoomPage", ".uno:ZoomPage", "Entire Page"),
                    make_tool_button("mo_btnDrawLayoutZoom100", ".uno:Zoom100Percent", "Zoom 100%"),
                ],
                toolbar_style="both-horiz",
                icon_size="1",
                left=2,
                top=1,
            ),
        ],
        label_left=1,
        label_span=2,
        position=_next_position(pmhb_layout),
    )
    pmhb_layout.append(canvas_group)


def _serialize_ui(root: ET.Element) -> bytes:
    body = ET.tostring(root, encoding="unicode")
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<!-- Managed by MaterialOffice -->\n{body}\n'.encode("utf-8")


def build_notebookbars(dist_dir: Path, lang: str = "en", runtime: str = "auto") -> list[Path]:
    labels = load_labels(lang)
    out_paths: list[Path] = []
    for mod, patcher in (
        ("swriter", patch_writer),
        ("scalc", patch_calc),
        ("simpress", patch_impress),
        ("sdraw", patch_draw),
    ):
        src_path = _find_ui_file(mod, runtime=runtime)
        root = ET.parse(src_path).getroot()
        patcher(root, labels=labels)

        out_dir = dist_dir / "notebookbar" / mod
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "notebookbar.ui"
        out_path.write_bytes(_serialize_ui(root))
        out_paths.append(out_path)
    return out_paths
