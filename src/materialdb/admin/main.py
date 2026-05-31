from nicegui import ui

from materialdb.admin.api_client import MaterialDbClient
from materialdb.admin.pages.material_master import register_material_master_pages


def create_admin_app() -> None:
    register_material_master_pages(MaterialDbClient())


def run() -> None:
    create_admin_app()
    ui.run(host="0.0.0.0", port=8080, reload=False)
