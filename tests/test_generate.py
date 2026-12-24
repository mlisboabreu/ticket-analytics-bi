from ticket_analytics.generate_data import generate


def test_same_seed_gives_same_data():
    a = generate(n_orders=200, n_tickets=300, seed=7)["tickets_raw"]
    b = generate(n_orders=200, n_tickets=300, seed=7)["tickets_raw"]
    assert a.equals(b)


def test_raw_export_contains_the_planned_dirt():
    raw = generate(n_orders=500, n_tickets=1500)["tickets_raw"]
    assert raw["ticket_id"].duplicated().any()
    assert raw["reason"].isna().any()
    assert raw["reason"].dropna().str.strip().str.lower().nunique() > 6  # many spellings
    assert raw["first_response_at"].isna().any()
