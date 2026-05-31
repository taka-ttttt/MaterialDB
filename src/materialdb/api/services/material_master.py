from typing import Any, TypeVar

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from materialdb.api.db.models import Material, MaterialCategory, MaterialForm, MaterialVariant
from materialdb.api.repositories import material_master as repository

ModelT = TypeVar("ModelT", MaterialCategory, MaterialForm, Material, MaterialVariant)


class MaterialMasterService:
    """Business logic for material master CRUD."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def list_categories(self, include_inactive: bool = False) -> list[MaterialCategory]:
        return repository.list_categories(self.session, include_inactive)

    def list_forms(self, include_inactive: bool = False) -> list[MaterialForm]:
        return repository.list_forms(self.session, include_inactive)

    def list_materials(
        self,
        include_inactive: bool = False,
        category_id: int | None = None,
    ) -> list[Material]:
        return repository.list_materials(self.session, include_inactive, category_id)

    def list_variants(
        self,
        include_inactive: bool = False,
        material_id: int | None = None,
    ) -> list[MaterialVariant]:
        return repository.list_variants(self.session, include_inactive, material_id)

    def get_category(self, record_id: int) -> MaterialCategory:
        return self._get_or_404(MaterialCategory, record_id)

    def get_form(self, record_id: int) -> MaterialForm:
        return self._get_or_404(MaterialForm, record_id)

    def get_material(self, record_id: int) -> Material:
        return self._get_or_404(Material, record_id)

    def get_variant(self, record_id: int) -> MaterialVariant:
        return self._get_or_404(MaterialVariant, record_id)

    def create_category(self, values: dict[str, Any]) -> MaterialCategory:
        return self._create(MaterialCategory, values)

    def create_form(self, values: dict[str, Any]) -> MaterialForm:
        return self._create(MaterialForm, values)

    def create_material(self, values: dict[str, Any]) -> Material:
        return self._create(Material, values)

    def create_variant(self, values: dict[str, Any]) -> MaterialVariant:
        return self._create(MaterialVariant, values)

    def update_category(self, record_id: int, values: dict[str, Any]) -> MaterialCategory:
        return self._update(MaterialCategory, record_id, values)

    def update_form(self, record_id: int, values: dict[str, Any]) -> MaterialForm:
        return self._update(MaterialForm, record_id, values)

    def update_material(self, record_id: int, values: dict[str, Any]) -> Material:
        return self._update(Material, record_id, values)

    def update_variant(self, record_id: int, values: dict[str, Any]) -> MaterialVariant:
        return self._update(MaterialVariant, record_id, values)

    def deactivate_category(self, record_id: int) -> MaterialCategory:
        return self._deactivate(MaterialCategory, record_id)

    def deactivate_form(self, record_id: int) -> MaterialForm:
        return self._deactivate(MaterialForm, record_id)

    def deactivate_material(self, record_id: int) -> Material:
        return self._deactivate(Material, record_id)

    def deactivate_variant(self, record_id: int) -> MaterialVariant:
        return self._deactivate(MaterialVariant, record_id)

    def _get_or_404(self, model: type[ModelT], record_id: int) -> ModelT:
        record = repository.get_record(self.session, model, record_id)
        if record is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
        return record

    def _create(self, model: type[ModelT], values: dict[str, Any]) -> ModelT:
        record = repository.create_record(self.session, model, values)
        return self._commit(record)

    def _update(self, model: type[ModelT], record_id: int, values: dict[str, Any]) -> ModelT:
        record = self._get_or_404(model, record_id)
        repository.update_record(record, values)
        return self._commit(record)

    def _deactivate(self, model: type[ModelT], record_id: int) -> ModelT:
        record = self._get_or_404(model, record_id)
        repository.deactivate_record(record)
        return self._commit(record)

    def _commit(self, record: ModelT) -> ModelT:
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Record violates a unique or foreign key constraint",
            ) from exc
        self.session.refresh(record)
        return record
