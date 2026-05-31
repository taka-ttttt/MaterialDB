from typing import Any, TypeVar

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from materialdb.api.db.models import Material, MaterialCategory, MaterialForm, MaterialVariant

ModelT = TypeVar("ModelT", MaterialCategory, MaterialForm, Material, MaterialVariant)


def get_record(session: Session, model: type[ModelT], record_id: int) -> ModelT | None:
    return session.get(model, record_id)


def list_categories(session: Session, include_inactive: bool) -> list[MaterialCategory]:
    statement = select(MaterialCategory).order_by(
        MaterialCategory.sort_order,
        MaterialCategory.category_code,
    )
    return _active_filtered(session, statement, MaterialCategory, include_inactive)


def list_forms(session: Session, include_inactive: bool) -> list[MaterialForm]:
    statement = select(MaterialForm).order_by(MaterialForm.sort_order, MaterialForm.form_code)
    return _active_filtered(session, statement, MaterialForm, include_inactive)


def list_materials(
    session: Session,
    include_inactive: bool,
    category_id: int | None = None,
) -> list[Material]:
    statement = select(Material).order_by(Material.material_code)
    if category_id is not None:
        statement = statement.where(Material.category_id == category_id)
    return _active_filtered(session, statement, Material, include_inactive)


def list_variants(
    session: Session,
    include_inactive: bool,
    material_id: int | None = None,
) -> list[MaterialVariant]:
    statement = select(MaterialVariant).order_by(MaterialVariant.display_name)
    if material_id is not None:
        statement = statement.where(MaterialVariant.material_id == material_id)
    return _active_filtered(session, statement, MaterialVariant, include_inactive)


def create_record(session: Session, model: type[ModelT], values: dict[str, Any]) -> ModelT:
    record = model(**values)
    session.add(record)
    return record


def update_record(record: ModelT, values: dict[str, Any]) -> ModelT:
    for key, value in values.items():
        setattr(record, key, value)
    return record


def deactivate_record(record: ModelT) -> ModelT:
    record.is_active = False
    return record


def _active_filtered(
    session: Session,
    statement: Select[tuple[ModelT]],
    model: type[ModelT],
    include_inactive: bool,
) -> list[ModelT]:
    if not include_inactive:
        statement = statement.where(model.is_active.is_(True))
    return list(session.scalars(statement).all())
