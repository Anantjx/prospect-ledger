"""Operator-owned prospect reviews and a product-scoped shortlist export."""

import csv
from contextlib import closing
from io import StringIO
from typing import Literal

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field

from app import db


router = APIRouter(prefix="/api/products/{product_id}", tags=["prospect review"])


class ReviewUpdate(BaseModel):
    status: Literal["new", "reviewing", "shortlisted", "passed"]
    notes: str = Field(max_length=4000)


@router.put("/prospects/{prospect_id}/review")
def save_review(product_id: int, prospect_id: int, review: ReviewUpdate) -> dict:
    updated_at = db.utcnow()
    with closing(db.connect()) as conn, conn:
        result = conn.execute(
            """UPDATE prospects SET review_status=?, review_notes=?, review_updated_at=?
               WHERE product_id=? AND id=?""",
            (review.status, review.notes, updated_at, product_id, prospect_id),
        )
        if result.rowcount == 0:
            raise HTTPException(404, "prospect not found for product")
    return {**review.model_dump(), "updated_at": updated_at}


def _spreadsheet_text(value: str) -> str:
    if value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(tuple("=+-@＝＋－＠")):
        return "'" + value
    return value


@router.get("/shortlist.csv", response_class=Response)
def export_shortlist(product_id: int) -> Response:
    with closing(db.connect()) as conn:
        if not db.get_product(conn, product_id):
            raise HTTPException(404, "product not found")
        rows = conn.execute(
            """SELECT p.id, p.company_name, p.company_domain, p.contact_title, p.review_notes
               FROM prospects AS p
               WHERE p.product_id=? AND p.review_status='shortlisted' AND p.do_not_contact=0
                 AND NOT EXISTS (
                     SELECT 1 FROM contact_suppressions AS s
                     WHERE s.email=lower(trim(p.contact_email))
                 )
               ORDER BY p.company_name COLLATE NOCASE, p.id""",
            (product_id,),
        ).fetchall()

    output = StringIO(newline="")
    writer = csv.writer(output, quoting=csv.QUOTE_ALL)
    writer.writerow(("prospect_id", "company", "domain", "role", "review_notes"))
    for row in rows:
        writer.writerow((row[0], *(_spreadsheet_text(value) for value in tuple(row)[1:])))
    return Response(
        "\ufeff" + output.getvalue(),
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="prospect-ledger-shortlist-{product_id}.csv"',
            "Cache-Control": "no-store",
        },
    )
