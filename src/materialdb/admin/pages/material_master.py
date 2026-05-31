from collections.abc import Callable
from decimal import Decimal, InvalidOperation
from typing import Any

from nicegui import ui

from materialdb.admin.api_client import ApiClientError, MaterialDbClient


def register_material_master_pages(client: MaterialDbClient) -> None:
    @ui.page("/")
    def index() -> None:
        ui.page_title("MaterialDB Admin")
        with ui.header().classes("items-center justify-between"):
            ui.label("MaterialDB Admin").classes("text-lg font-semibold")
            ui.link("OpenAPI", "/docs")

        with ui.tabs().classes("w-full") as tabs:
            categories_tab = ui.tab("材料カテゴリ")
            forms_tab = ui.tab("形状")
            materials_tab = ui.tab("材料")
            variants_tab = ui.tab("材料バリアント")

        with ui.tab_panels(tabs, value=categories_tab).classes("w-full"):
            with ui.tab_panel(categories_tab):
                _category_panel(client)
            with ui.tab_panel(forms_tab):
                _form_panel(client)
            with ui.tab_panel(materials_tab):
                _material_panel(client)
            with ui.tab_panel(variants_tab):
                _variant_panel(client)


def _category_panel(client: MaterialDbClient) -> None:
    code = ui.number("category_code", min=1, step=1)
    name = ui.input("category_name")
    description = ui.input("description")
    table = _table(
        ["id", "category_code", "category_name", "description", "sort_order", "is_active"]
    )

    def refresh() -> None:
        _load_table(table, client.list_categories)

    def submit() -> None:
        payload = {
            "category_code": int(code.value),
            "category_name": name.value,
            "description": description.value or None,
        }
        _submit(client.create_category, payload, refresh)

    with ui.row():
        ui.button("登録", on_click=submit)
        ui.button("再読込", on_click=refresh)
    refresh()


def _form_panel(client: MaterialDbClient) -> None:
    code = ui.input("form_code")
    name = ui.input("form_name")
    description = ui.input("description")
    table = _table(["id", "form_code", "form_name", "description", "sort_order", "is_active"])

    def refresh() -> None:
        _load_table(table, client.list_forms)

    def submit() -> None:
        payload = {
            "form_code": code.value,
            "form_name": name.value,
            "description": description.value or None,
        }
        _submit(client.create_form, payload, refresh)

    with ui.row():
        ui.button("登録", on_click=submit)
        ui.button("再読込", on_click=refresh)
    refresh()


def _material_panel(client: MaterialDbClient) -> None:
    category_id = ui.number("category_id", min=1, step=1)
    material_code = ui.input("material_code")
    material_name = ui.input("material_name")
    jis_code = ui.input("jis_code")
    table = _table(["id", "category_id", "material_code", "material_name", "jis_code", "is_active"])

    def refresh() -> None:
        _load_table(table, client.list_materials)

    def submit() -> None:
        payload = {
            "category_id": int(category_id.value),
            "material_code": material_code.value,
            "material_name": material_name.value,
            "jis_code": jis_code.value or None,
        }
        _submit(client.create_material, payload, refresh)

    with ui.row():
        ui.button("登録", on_click=submit)
        ui.button("再読込", on_click=refresh)
    refresh()


def _variant_panel(client: MaterialDbClient) -> None:
    material_id = ui.number("material_id", min=1, step=1)
    display_name = ui.input("display_name")
    grade_name = ui.input("grade_name")
    grade_status = ui.select(
        ["known", "unknown", "none", "not_applicable"],
        value="unknown",
        label="grade_status",
    )
    form_id = ui.number("form_id", min=1, step=1)
    nominal_thickness = ui.input("nominal_thickness")
    thickness_unit = ui.input("thickness_unit")
    table = _table(
        [
            "id",
            "material_id",
            "display_name",
            "grade_name",
            "grade_status",
            "form_id",
            "nominal_thickness",
            "thickness_unit",
            "is_active",
        ]
    )

    def refresh() -> None:
        _load_table(table, client.list_variants)

    def submit() -> None:
        payload = {
            "material_id": int(material_id.value),
            "display_name": display_name.value,
            "grade_name": grade_name.value or None,
            "grade_status": grade_status.value,
            "form_id": int(form_id.value) if form_id.value is not None else None,
            "nominal_thickness": _decimal_text(nominal_thickness.value),
            "thickness_unit": thickness_unit.value or None,
        }
        _submit(client.create_variant, payload, refresh)

    with ui.row():
        ui.button("登録", on_click=submit)
        ui.button("再読込", on_click=refresh)
    refresh()


def _table(columns: list[str]) -> ui.table:
    return ui.table(
        columns=[{"name": column, "label": column, "field": column} for column in columns],
        rows=[],
        row_key="id",
    ).classes("w-full")


def _load_table(table: ui.table, loader: Callable[[], list[dict[str, Any]]]) -> None:
    try:
        table.rows = loader()
        table.update()
    except ApiClientError as exc:
        ui.notify(exc.detail, type="negative")


def _submit(
    action: Callable[[dict[str, Any]], dict[str, Any]],
    payload: dict[str, Any],
    refresh: Callable[[], None],
) -> None:
    try:
        action(payload)
        ui.notify("保存しました", type="positive")
        refresh()
    except (ApiClientError, TypeError, ValueError) as exc:
        ui.notify(str(exc), type="negative")


def _decimal_text(value: Any) -> str | None:
    if value in (None, ""):
        return None
    try:
        return str(Decimal(str(value)))
    except InvalidOperation as exc:
        raise ValueError("nominal_thickness must be numeric") from exc
