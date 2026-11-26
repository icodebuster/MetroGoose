from fastapi.testclient import TestClient

from app.main import app


def cats(client):
    return {c["name"]: c["id"] for c in client.get("/api/meta").json()["categories"]}


def find(client, text):
    return client.get("/api/transactions", params={"q": text}).json()["data"][0]


def test_everything_needs_a_login(loaded):
    anon = TestClient(app)
    assert anon.get("/api/health").status_code == 200
    for path in ("/api/overview", "/api/transactions", "/api/spending/dataset", "/api/settings/household", "/api/imports"):
        assert anon.get(path).status_code == 401, path
    assert anon.post("/api/auth/login", json={"email": "tester@example.com", "password": "wrong"}).status_code == 401


def test_overview(client):
    o = client.get("/api/overview").json()
    assert o["totals"]["income"] == 3000.0
    assert {a["member"]: a["balance"] for a in o["accounts"]} == {"Alex": 5023.94, "Sam": 948.6}
    assert o["alerts"]["needs_review"] == 1
    nov = client.get("/api/overview", params={"from": "2026-11-01", "to": "2026-11-30"}).json()
    assert nov["totals"]["expenses"] == 0


def test_item_breakdown_moves_money_between_categories_only(client):
    c = cats(client)
    amazon = find(client, "amazon")
    before = client.get("/api/expenses").json()
    total = lambda d, name: next((x["total"] for x in d["categories"] if x["category"] == name), 0)  # noqa: E731
    r = client.put(f"/api/transactions/{amazon['id']}/items", json=[
        {"description": "Office chair", "amount": "300.00", "category_id": c["Moving in"], "subcategory": "Furniture"},
        {"description": "Dinner plates", "amount": "81.86", "category_id": c["Groceries"]},
    ])
    assert r.status_code == 200 and r.json()["unassigned"] == 100.0
    after = client.get("/api/expenses").json()
    assert after["total"] == before["total"]                                 # the payment itself did not change
    assert total(after, "Shopping") == 100.0                                 # the unassigned rest stays put
    assert total(after, "Moving in") == total(before, "Moving in") + 300.0
    assert round(total(after, "Groceries") - total(before, "Groceries"), 2) == 81.86
    merchants = {m["merchant"]: m for m in client.get("/api/merchants").json()["merchants"]}
    assert merchants["Amazon"]["total"] == 481.86 and merchants["Amazon"]["visits"] == 1
    # more than was paid is refused; an empty list clears the breakdown
    too_much = client.put(f"/api/transactions/{amazon['id']}/items", json=[{"description": "x", "amount": "500", "category_id": c["Shopping"]}])
    assert too_much.status_code == 400
    assert client.put(f"/api/transactions/{amazon['id']}/items", json=[]).json()["items_count"] == 0
    assert client.get("/api/expenses").json()["categories"] == before["categories"]


def test_receipt_linked_payment_cannot_be_broken_down(client):
    coles = find(client, "COLES 1234")
    assert coles["invoice_id"]
    r = client.put(f"/api/transactions/{coles['id']}/items", json=[{"description": "x", "amount": "1", "category_id": cats(client)["Groceries"]}])
    assert r.status_code == 400
    detail = client.get(f"/api/transactions/{coles['id']}").json()
    assert len(detail["invoice"]["items"]) == 4


def test_recategorise_and_remember_as_a_rule(client):
    c = cats(client)
    mystery = find(client, "ZZTOP")
    assert client.patch(f"/api/transactions/{mystery['id']}", json={"category_id": c["Salary"]}).status_code == 400  # money out cannot be income
    r = client.patch(f"/api/transactions/{mystery['id']}", json={
        "category_id": c["Dining & takeaway"], "merchant_name": "ZZ Top Diner", "subcategory": "ZZ Top Diner", "save_rule": True, "rule_keyword": "zztop mystery"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["category"] == "Dining & takeaway" and body["review_status"] == "ok" and body["categorised_by"] == "user"
    rules = client.get("/api/settings/rules").json()
    assert rules[0]["keyword"] == "ZZTOP MYSTERY" and rules[0]["source"] == "user"   # tried before the seeded rules
    assert client.get("/api/review/count").json()["transactions"] == 0
    bad = client.patch(f"/api/transactions/{mystery['id']}", json={"save_rule": True, "rule_keyword": "not in description"})
    assert bad.status_code == 400


def test_review_lists_the_new_product_and_confirm_clears_it(client):
    review = client.get("/api/review").json()
    assert [p["receipt_name"] for p in review["products"]] == ["DRAGONFRUIT GELATO"]
    pid = review["products"][0]["product_id"]
    ds = client.get("/api/spending/dataset").json()
    icecream = next(x["category_id"] for x in ds["categories"] if x["key"] == "icecream")
    assert client.patch(f"/api/spending/products/{pid}", json={"standard_name": "Gelato", "category_id": icecream}).status_code == 200
    assert client.get("/api/review").json()["products"] == []


def test_planning_endpoints(client):
    rr = client.get("/api/planning/run-rate").json()
    assert next(f for f in rr["fixed"] if f["item"] == "Rent")["weekly"] == 450.0
    bills = client.get("/api/planning/bills").json()
    assert len(bills["projections"]) == 3 and bills["upcoming"]
    s = client.get("/api/planning/savings").json()
    assert s["savings"]["net"] == 4500.0


def test_custom_category_lifecycle(client):
    r = client.post("/api/settings/categories", json={"name": "Pets", "kind": "expense", "tone": "orange"})
    assert r.status_code == 201
    cid = r.json()["id"]
    assert client.post("/api/settings/categories", json={"name": "pets"}).status_code == 400      # no duplicates
    assert client.delete(f"/api/settings/categories/{cid}").status_code == 204
    groceries = cats(client)["Groceries"]
    assert client.delete(f"/api/settings/categories/{groceries}").status_code == 400             # built-in


def test_a_built_in_category_can_be_renamed_and_the_figures_still_find_it(client):
    before = client.get("/api/planning/run-rate").json()["totals"]
    shopping = next(c for c in client.get("/api/meta").json()["categories"] if c["key"] == "shopping")
    body = {"name": "Odds and ends", "kind": "expense", "default_nature": "variable", "tone": shopping["tone"], "description": shopping["description"]}
    assert client.put(f"/api/settings/categories/{shopping['id']}", json=body).status_code == 200
    after = client.get("/api/planning/run-rate").json()
    assert any(v["item"] == "Odds and ends" for v in after["variable"])
    assert after["totals"] == before and after["totals"]["living_no_shopping"] < after["totals"]["living"]   # still known as shopping
    assert client.put(f"/api/settings/categories/{shopping['id']}", json={**body, "name": "Shopping"}).status_code == 200


def test_setup_status(client):
    s = client.get("/api/settings/setup").json()
    assert s["members"] == 2 and s["accounts"] == 2 and s["bills"] == 2 and s["income_sources"] == 1 and s["averages_set"] is True
    assert s["receipts"] == 1 and s["ai"] is False


def test_upload_rejects_non_pdf(client):
    r = client.post("/api/imports", files=[("files", ("notes.txt", b"hello", "text/plain"))])
    assert r.json()["results"][0]["status"] == "rejected"
