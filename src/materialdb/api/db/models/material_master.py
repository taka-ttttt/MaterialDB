from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from materialdb.api.db.base import Base, TimestampMixin

BigIntPk = BigInteger().with_variant(Integer, "sqlite")


class MaterialCategory(Base, TimestampMixin):
    __tablename__ = "material_categories"

    id: Mapped[int] = mapped_column(BigIntPk, primary_key=True, autoincrement=True)
    category_code: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    category_name: Mapped[str] = mapped_column(Text, nullable=False)
    parent_category_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("material_categories.id"),
        nullable=True,
    )
    description: Mapped[str | None] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    materials: Mapped[list["Material"]] = relationship(back_populates="category")


class MaterialForm(Base):
    __tablename__ = "material_forms"

    id: Mapped[int] = mapped_column(BigIntPk, primary_key=True, autoincrement=True)
    form_code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    form_name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    variants: Mapped[list["MaterialVariant"]] = relationship(back_populates="form")


class Material(Base, TimestampMixin):
    __tablename__ = "materials"
    __table_args__ = (UniqueConstraint("category_id", "material_code"),)

    id: Mapped[int] = mapped_column(BigIntPk, primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("material_categories.id"),
        nullable=False,
    )
    material_code: Mapped[str] = mapped_column(String(128), nullable=False)
    material_name: Mapped[str] = mapped_column(Text, nullable=False)
    jis_code: Mapped[str | None] = mapped_column(String(128))
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    category: Mapped[MaterialCategory] = relationship(back_populates="materials")
    variants: Mapped[list["MaterialVariant"]] = relationship(back_populates="material")


class MaterialVariant(Base, TimestampMixin):
    __tablename__ = "material_variants"
    __table_args__ = (
        CheckConstraint(
            "grade_status IN ('known', 'unknown', 'none', 'not_applicable')",
            name="chk_grade_status",
        ),
    )

    id: Mapped[int] = mapped_column(BigIntPk, primary_key=True, autoincrement=True)
    material_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("materials.id"), nullable=False)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    grade_name: Mapped[str | None] = mapped_column(Text)
    grade_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    temper: Mapped[str | None] = mapped_column(String(128))
    form_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("material_forms.id"))
    nominal_thickness: Mapped[Decimal | None] = mapped_column(Numeric)
    thickness_unit: Mapped[str | None] = mapped_column(String(32))
    surface_treatment: Mapped[str | None] = mapped_column(Text)
    default_card_id: Mapped[int | None] = mapped_column(BigInteger)
    note: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    material: Mapped[Material] = relationship(back_populates="variants")
    form: Mapped[MaterialForm | None] = relationship(back_populates="variants")
