"""initial material master

Revision ID: 0001_initial_material_master
Revises:
Create Date: 2026-05-31
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_initial_material_master"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "material_categories",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("category_code", sa.Integer(), nullable=False),
        sa.Column("category_name", sa.Text(), nullable=False),
        sa.Column("parent_category_id", sa.BigInteger(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["parent_category_id"], ["material_categories.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("category_code"),
    )
    op.create_table(
        "material_forms",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("form_code", sa.String(length=64), nullable=False),
        sa.Column("form_name", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("form_code"),
    )
    op.create_table(
        "materials",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("category_id", sa.BigInteger(), nullable=False),
        sa.Column("material_code", sa.String(length=128), nullable=False),
        sa.Column("material_name", sa.Text(), nullable=False),
        sa.Column("jis_code", sa.String(length=128), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["category_id"], ["material_categories.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("category_id", "material_code"),
    )
    op.create_table(
        "material_variants",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("material_id", sa.BigInteger(), nullable=False),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("grade_name", sa.Text(), nullable=True),
        sa.Column("grade_status", sa.String(length=32), nullable=False),
        sa.Column("temper", sa.String(length=128), nullable=True),
        sa.Column("form_id", sa.BigInteger(), nullable=True),
        sa.Column("nominal_thickness", sa.Numeric(), nullable=True),
        sa.Column("thickness_unit", sa.String(length=32), nullable=True),
        sa.Column("surface_treatment", sa.Text(), nullable=True),
        sa.Column("default_card_id", sa.BigInteger(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "grade_status IN ('known', 'unknown', 'none', 'not_applicable')",
            name="chk_grade_status",
        ),
        sa.ForeignKeyConstraint(["form_id"], ["material_forms.id"]),
        sa.ForeignKeyConstraint(["material_id"], ["materials.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_materials_category_id", "materials", ["category_id"])
    op.create_index("idx_material_variants_material_id", "material_variants", ["material_id"])

    categories = sa.table(
        "material_categories",
        sa.column("category_code", sa.Integer),
        sa.column("category_name", sa.Text),
        sa.column("sort_order", sa.Integer),
        sa.column("is_active", sa.Boolean),
    )
    op.bulk_insert(
        categories,
        [
            {
                "category_code": 10,
                "category_name": "純銅・高導電銅系",
                "sort_order": 10,
                "is_active": True,
            },
            {
                "category_code": 11,
                "category_name": "りん青銅系",
                "sort_order": 20,
                "is_active": True,
            },
            {
                "category_code": 12,
                "category_name": "コルソン合金系",
                "sort_order": 30,
                "is_active": True,
            },
            {
                "category_code": 13,
                "category_name": "チタン銅系",
                "sort_order": 40,
                "is_active": True,
            },
            {
                "category_code": 14,
                "category_name": "洋白系",
                "sort_order": 50,
                "is_active": True,
            },
            {
                "category_code": 15,
                "category_name": "その他銅合金系",
                "sort_order": 60,
                "is_active": True,
            },
            {
                "category_code": 19,
                "category_name": "銅系・詳細不明",
                "sort_order": 70,
                "is_active": True,
            },
            {
                "category_code": 20,
                "category_name": "SUS系",
                "sort_order": 80,
                "is_active": True,
            },
            {
                "category_code": 21,
                "category_name": "鉄鋼系",
                "sort_order": 90,
                "is_active": True,
            },
            {
                "category_code": 30,
                "category_name": "プラスチック・樹脂系",
                "sort_order": 100,
                "is_active": True,
            },
            {
                "category_code": 40,
                "category_name": "その他非鉄金属系",
                "sort_order": 110,
                "is_active": True,
            },
            {
                "category_code": 90,
                "category_name": "仮登録・分類保留",
                "sort_order": 120,
                "is_active": True,
            },
        ],
    )

    forms = sa.table(
        "material_forms",
        sa.column("form_code", sa.String),
        sa.column("form_name", sa.Text),
        sa.column("sort_order", sa.Integer),
        sa.column("is_active", sa.Boolean),
    )
    op.bulk_insert(
        forms,
        [
            {"form_code": "foil", "form_name": "箔", "sort_order": 10, "is_active": True},
            {"form_code": "strip", "form_name": "条", "sort_order": 20, "is_active": True},
            {"form_code": "sheet", "form_name": "板", "sort_order": 30, "is_active": True},
            {"form_code": "wire", "form_name": "線", "sort_order": 40, "is_active": True},
            {"form_code": "film", "form_name": "フィルム", "sort_order": 50, "is_active": True},
            {"form_code": "bulk", "form_name": "バルク", "sort_order": 60, "is_active": True},
            {"form_code": "unknown", "form_name": "不明", "sort_order": 999, "is_active": True},
        ],
    )


def downgrade() -> None:
    op.drop_index("idx_material_variants_material_id", table_name="material_variants")
    op.drop_index("idx_materials_category_id", table_name="materials")
    op.drop_table("material_variants")
    op.drop_table("materials")
    op.drop_table("material_forms")
    op.drop_table("material_categories")
