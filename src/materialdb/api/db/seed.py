from sqlalchemy.orm import Session

from materialdb.api.db.models import MaterialCategory, MaterialForm

INITIAL_CATEGORIES = [
    (10, "純銅・高導電銅系", 10),
    (11, "りん青銅系", 20),
    (12, "コルソン合金系", 30),
    (13, "チタン銅系", 40),
    (14, "洋白系", 50),
    (15, "その他銅合金系", 60),
    (19, "銅系・詳細不明", 70),
    (20, "SUS系", 80),
    (21, "鉄鋼系", 90),
    (30, "プラスチック・樹脂系", 100),
    (40, "その他非鉄金属系", 110),
    (90, "仮登録・分類保留", 120),
]

INITIAL_FORMS = [
    ("foil", "箔", 10),
    ("strip", "条", 20),
    ("sheet", "板", 30),
    ("wire", "線", 40),
    ("film", "フィルム", 50),
    ("bulk", "バルク", 60),
    ("unknown", "不明", 999),
]


def seed_material_master(session: Session) -> None:
    """Insert initial material categories and forms when missing."""
    for category_code, category_name, sort_order in INITIAL_CATEGORIES:
        exists = (
            session.query(MaterialCategory)
            .filter(MaterialCategory.category_code == category_code)
            .one_or_none()
        )
        if exists is None:
            session.add(
                MaterialCategory(
                    category_code=category_code,
                    category_name=category_name,
                    sort_order=sort_order,
                )
            )

    for form_code, form_name, sort_order in INITIAL_FORMS:
        exists = (
            session.query(MaterialForm)
            .filter(MaterialForm.form_code == form_code)
            .one_or_none()
        )
        if exists is None:
            session.add(
                MaterialForm(
                    form_code=form_code,
                    form_name=form_name,
                    sort_order=sort_order,
                )
            )

    session.commit()
