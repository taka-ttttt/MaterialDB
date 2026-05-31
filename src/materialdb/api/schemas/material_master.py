from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class MaterialCategoryBase(BaseModel):
    category_code: int
    category_name: str
    parent_category_id: int | None = None
    description: str | None = None
    sort_order: int = 0
    is_active: bool = True


class MaterialCategoryCreate(MaterialCategoryBase):
    pass


class MaterialCategoryUpdate(BaseModel):
    category_code: int | None = None
    category_name: str | None = None
    parent_category_id: int | None = None
    description: str | None = None
    sort_order: int | None = None
    is_active: bool | None = None


class MaterialCategoryRead(MaterialCategoryBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MaterialFormBase(BaseModel):
    form_code: str
    form_name: str
    description: str | None = None
    sort_order: int = 0
    is_active: bool = True


class MaterialFormCreate(MaterialFormBase):
    pass


class MaterialFormUpdate(BaseModel):
    form_code: str | None = None
    form_name: str | None = None
    description: str | None = None
    sort_order: int | None = None
    is_active: bool | None = None


class MaterialFormRead(MaterialFormBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class MaterialBase(BaseModel):
    category_id: int
    material_code: str
    material_name: str
    jis_code: str | None = None
    description: str | None = None
    is_active: bool = True


class MaterialCreate(MaterialBase):
    pass


class MaterialUpdate(BaseModel):
    category_id: int | None = None
    material_code: str | None = None
    material_name: str | None = None
    jis_code: str | None = None
    description: str | None = None
    is_active: bool | None = None


class MaterialRead(MaterialBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MaterialVariantBase(BaseModel):
    material_id: int
    display_name: str
    grade_name: str | None = None
    grade_status: str = Field(default="unknown", pattern="^(known|unknown|none|not_applicable)$")
    temper: str | None = None
    form_id: int | None = None
    nominal_thickness: Decimal | None = None
    thickness_unit: str | None = None
    surface_treatment: str | None = None
    default_card_id: int | None = None
    note: str | None = None
    is_active: bool = True


class MaterialVariantCreate(MaterialVariantBase):
    pass


class MaterialVariantUpdate(BaseModel):
    material_id: int | None = None
    display_name: str | None = None
    grade_name: str | None = None
    grade_status: str | None = Field(default=None, pattern="^(known|unknown|none|not_applicable)$")
    temper: str | None = None
    form_id: int | None = None
    nominal_thickness: Decimal | None = None
    thickness_unit: str | None = None
    surface_treatment: str | None = None
    default_card_id: int | None = None
    note: str | None = None
    is_active: bool | None = None


class MaterialVariantRead(MaterialVariantBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
