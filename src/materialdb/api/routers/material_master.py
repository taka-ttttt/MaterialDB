from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from materialdb.api.core.auth import require_admin, require_viewer
from materialdb.api.db.session import get_session
from materialdb.api.schemas.material_master import (
    MaterialCategoryCreate,
    MaterialCategoryRead,
    MaterialCategoryUpdate,
    MaterialCreate,
    MaterialFormCreate,
    MaterialFormRead,
    MaterialFormUpdate,
    MaterialRead,
    MaterialUpdate,
    MaterialVariantCreate,
    MaterialVariantRead,
    MaterialVariantUpdate,
)
from materialdb.api.services.material_master import MaterialMasterService

router = APIRouter(tags=["material-master"])

SessionDep = Annotated[Session, Depends(get_session)]
ViewerDep = Annotated[object, Depends(require_viewer)]
AdminDep = Annotated[object, Depends(require_admin)]


def _service(session: Session) -> MaterialMasterService:
    return MaterialMasterService(session)


@router.get("/material-categories", response_model=list[MaterialCategoryRead])
def list_categories(
    session: SessionDep,
    _user: ViewerDep,
    include_inactive: bool = Query(default=False),
) -> list[MaterialCategoryRead]:
    return _service(session).list_categories(include_inactive)


@router.get("/material-categories/{category_id}", response_model=MaterialCategoryRead)
def get_category(
    category_id: int,
    session: SessionDep,
    _user: ViewerDep,
) -> MaterialCategoryRead:
    return _service(session).get_category(category_id)


@router.post(
    "/material-categories",
    response_model=MaterialCategoryRead,
    status_code=status.HTTP_201_CREATED,
)
def create_category(
    payload: MaterialCategoryCreate,
    session: SessionDep,
    _user: AdminDep,
) -> MaterialCategoryRead:
    return _service(session).create_category(payload.model_dump())


@router.put("/material-categories/{category_id}", response_model=MaterialCategoryRead)
def update_category(
    category_id: int,
    payload: MaterialCategoryUpdate,
    session: SessionDep,
    _user: AdminDep,
) -> MaterialCategoryRead:
    values = payload.model_dump(exclude_unset=True)
    return _service(session).update_category(category_id, values)


@router.delete("/material-categories/{category_id}", response_model=MaterialCategoryRead)
def deactivate_category(
    category_id: int,
    session: SessionDep,
    _user: AdminDep,
) -> MaterialCategoryRead:
    return _service(session).deactivate_category(category_id)


@router.get("/material-forms", response_model=list[MaterialFormRead])
def list_forms(
    session: SessionDep,
    _user: ViewerDep,
    include_inactive: bool = Query(default=False),
) -> list[MaterialFormRead]:
    return _service(session).list_forms(include_inactive)


@router.get("/material-forms/{form_id}", response_model=MaterialFormRead)
def get_form(form_id: int, session: SessionDep, _user: ViewerDep) -> MaterialFormRead:
    return _service(session).get_form(form_id)


@router.post(
    "/material-forms",
    response_model=MaterialFormRead,
    status_code=status.HTTP_201_CREATED,
)
def create_form(
    payload: MaterialFormCreate,
    session: SessionDep,
    _user: AdminDep,
) -> MaterialFormRead:
    return _service(session).create_form(payload.model_dump())


@router.put("/material-forms/{form_id}", response_model=MaterialFormRead)
def update_form(
    form_id: int,
    payload: MaterialFormUpdate,
    session: SessionDep,
    _user: AdminDep,
) -> MaterialFormRead:
    values = payload.model_dump(exclude_unset=True)
    return _service(session).update_form(form_id, values)


@router.delete("/material-forms/{form_id}", response_model=MaterialFormRead)
def deactivate_form(form_id: int, session: SessionDep, _user: AdminDep) -> MaterialFormRead:
    return _service(session).deactivate_form(form_id)


@router.get("/materials", response_model=list[MaterialRead])
def list_materials(
    session: SessionDep,
    _user: ViewerDep,
    include_inactive: bool = Query(default=False),
    category_id: int | None = Query(default=None),
) -> list[MaterialRead]:
    return _service(session).list_materials(include_inactive, category_id)


@router.get("/materials/{material_id}", response_model=MaterialRead)
def get_material(
    material_id: int,
    session: SessionDep,
    _user: ViewerDep,
) -> MaterialRead:
    return _service(session).get_material(material_id)


@router.post("/materials", response_model=MaterialRead, status_code=status.HTTP_201_CREATED)
def create_material(
    payload: MaterialCreate,
    session: SessionDep,
    _user: AdminDep,
) -> MaterialRead:
    return _service(session).create_material(payload.model_dump())


@router.put("/materials/{material_id}", response_model=MaterialRead)
def update_material(
    material_id: int,
    payload: MaterialUpdate,
    session: SessionDep,
    _user: AdminDep,
) -> MaterialRead:
    values = payload.model_dump(exclude_unset=True)
    return _service(session).update_material(material_id, values)


@router.delete("/materials/{material_id}", response_model=MaterialRead)
def deactivate_material(
    material_id: int,
    session: SessionDep,
    _user: AdminDep,
) -> MaterialRead:
    return _service(session).deactivate_material(material_id)


@router.get("/materials/{material_id}/variants", response_model=list[MaterialVariantRead])
def list_material_variants(
    material_id: int,
    session: SessionDep,
    _user: ViewerDep,
    include_inactive: bool = Query(default=False),
) -> list[MaterialVariantRead]:
    return _service(session).list_variants(include_inactive, material_id)


@router.get("/material-variants", response_model=list[MaterialVariantRead])
def list_variants(
    session: SessionDep,
    _user: ViewerDep,
    include_inactive: bool = Query(default=False),
    material_id: int | None = Query(default=None),
) -> list[MaterialVariantRead]:
    return _service(session).list_variants(include_inactive, material_id)


@router.get("/material-variants/{variant_id}", response_model=MaterialVariantRead)
def get_variant(
    variant_id: int,
    session: SessionDep,
    _user: ViewerDep,
) -> MaterialVariantRead:
    return _service(session).get_variant(variant_id)


@router.post(
    "/material-variants",
    response_model=MaterialVariantRead,
    status_code=status.HTTP_201_CREATED,
)
def create_variant(
    payload: MaterialVariantCreate,
    session: SessionDep,
    _user: AdminDep,
) -> MaterialVariantRead:
    return _service(session).create_variant(payload.model_dump())


@router.put("/material-variants/{variant_id}", response_model=MaterialVariantRead)
def update_variant(
    variant_id: int,
    payload: MaterialVariantUpdate,
    session: SessionDep,
    _user: AdminDep,
) -> MaterialVariantRead:
    values = payload.model_dump(exclude_unset=True)
    return _service(session).update_variant(variant_id, values)


@router.delete("/material-variants/{variant_id}", response_model=MaterialVariantRead)
def deactivate_variant(
    variant_id: int,
    session: SessionDep,
    _user: AdminDep,
) -> MaterialVariantRead:
    return _service(session).deactivate_variant(variant_id)
