import csv
from contextlib import closing
from io import StringIO

from fastapi.testclient import TestClient

from app import db
from app.main import app


def test_review_persists_and_shortlist_is_product_scoped(db_path):
    with closing(db.connect()) as conn, conn:
        first = db.create_product(conn, name="First product")
        second = db.create_product(conn, name="Second product")
        lead = db.create_prospect(conn, product_id=first, company_name="Northstar, Ltd.")
        opted_out = db.create_prospect(conn, product_id=first, company_name="Do not include", do_not_contact=True)
        suppressed = db.create_prospect(conn, product_id=first, company_name="Suppressed", contact_email="Test@example.org")
        other = db.create_prospect(conn, product_id=second, company_name="Other product")
        conn.execute("INSERT INTO contact_suppressions VALUES (?, ?, ?)", ("test@example.org", db.utcnow(), "opt-out"))

    client = TestClient(app)
    first_prospects = f"/api/products/{first}/prospects"
    review = {"status": "shortlisted", "notes": '=Follow up, after review\nConfirm "fit"'}
    assert client.get(first_prospects).json()[0]["review_status"] == "new"
    assert client.put(f"/api/products/{second}/prospects/{lead}/review", json=review).status_code == 404
    assert client.put(f"{first_prospects}/{lead}/review", json={**review, "status": "invalid"}).status_code == 422
    for product, prospect in ((first, lead), (first, opted_out), (first, suppressed), (second, other)):
        response = client.put(f"/api/products/{product}/prospects/{prospect}/review", json=review)
        assert response.status_code == 200

    saved = client.get(first_prospects).json()[0]
    assert saved["review_status"] == "shortlisted"
    assert saved["review_notes"] == review["notes"]
    assert saved["review_updated_at"]

    response = client.get(f"/api/products/{first}/shortlist.csv")
    assert response.status_code == 200
    assert response.headers["content-disposition"] == f'attachment; filename="prospect-ledger-shortlist-{first}.csv"'
    export = list(csv.DictReader(StringIO(response.content.decode("utf-8-sig"))))
    assert export == [{"prospect_id": str(lead), "company": "Northstar, Ltd.", "domain": "", "role": "", "review_notes": "'" + review["notes"]}]
