from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models as m
from ..errors import NotFound


def get_company(db: Session, company_id: int) -> m.Company:
    c = db.get(m.Company, company_id)
    if not c:
        raise NotFound(f"Company {company_id} not found")
    return c


def get_or_404(db: Session, model, id_: int, label: str | None = None):
    obj = db.get(model, id_)
    if not obj:
        raise NotFound(f"{label or model.__name__} {id_} not found")
    return obj


def paginate(db: Session, stmt, page: int, size: int) -> dict:
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    items = db.scalars(stmt.limit(size).offset((page - 1) * size)).all()
    return {"items": items, "total": total, "page": page, "page_size": size}
