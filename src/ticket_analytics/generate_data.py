"""Synthetic agribusiness customer-service data (NOT real data), with deliberate dirt.

The dirt is what the cleaning step must handle: duplicate rows, missing reasons,
spelling variants, impossible timestamps, unknown free-text reasons.
"""
import numpy as np
import pandas as pd

from .config import SEED
from .reasons import CANONICAL_REASONS, VARIANTS

BRANCHES = [
    (1, "Filial Ribeirão Preto", "SP"), (2, "Filial Rondonópolis", "MT"),
    (3, "Filial Londrina", "PR"), (4, "Filial Goiânia", "GO"),
    (5, "Filial Uberaba", "MG"), (6, "Filial Passo Fundo", "RS"),
    (7, "Filial Sorriso", "MT"), (8, "Filial Luís Eduardo Magalhães", "BA"),
]
PRODUCTS = [
    (1, "Semente de soja", "Sementes"), (2, "Semente de milho", "Sementes"), (3, "Semente de feijão", "Sementes"),
    (4, "Herbicida", "Defensivos"), (5, "Fungicida", "Defensivos"), (6, "Inseticida", "Defensivos"),
    (7, "Adubo NPK", "Fertilizantes"), (8, "Ureia", "Fertilizantes"), (9, "Calcário", "Fertilizantes"),
    (10, "Pulverizador", "Máquinas"), (11, "Plantadeira", "Máquinas"), (12, "Sensor de solo", "Máquinas"),
]
PRIORITIES = ["high", "medium", "low"]
CHANNELS = ["phone", "email", "whatsapp", "chat"]
YEAR = 2025

# Probability of each reason per product category (rows follow CANONICAL_REASONS order).
REASON_WEIGHTS = {
    "Sementes":      [0.25, 0.10, 0.40, 0.10, 0.10, 0.05],
    "Defensivos":    [0.25, 0.20, 0.30, 0.10, 0.10, 0.05],
    "Fertilizantes": [0.40, 0.20, 0.10, 0.15, 0.10, 0.05],
    "Máquinas":      [0.15, 0.10, 0.15, 0.10, 0.10, 0.40],
}
# Planting season (Sep-Nov) pushes volume up.
MONTH_WEIGHTS = np.array([1, 1, 1, 1, 1, 1, 1, 1.2, 2.2, 2.6, 2.0, 1.0])


def generate(n_orders: int = 3000, n_tickets: int = 4500, seed: int = SEED) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)

    branches = pd.DataFrame(BRANCHES, columns=["branch_id", "name", "state"])
    products = pd.DataFrame(PRODUCTS, columns=["product_id", "name", "category"])

    # Orders: seasonal order dates.
    months = rng.choice(12, size=n_orders, p=MONTH_WEIGHTS / MONTH_WEIGHTS.sum()) + 1
    days = rng.integers(1, 28, size=n_orders)
    orders = pd.DataFrame({
        "order_id": np.arange(1, n_orders + 1),
        "branch_id": rng.choice(branches["branch_id"], size=n_orders),
        "product_id": rng.choice(products["product_id"], size=n_orders),
        "order_date": pd.to_datetime({"year": YEAR, "month": months, "day": days}),
        "amount": np.round(rng.lognormal(8, 0.8, size=n_orders), 2),
    })

    # Tickets: attached to random orders, created 0-20 days after the order.
    t_orders = orders.sample(n=n_tickets, replace=True, random_state=seed).reset_index(drop=True)
    cat = t_orders["product_id"].map(products.set_index("product_id")["category"])
    reasons = np.array([
        rng.choice(CANONICAL_REASONS, p=REASON_WEIGHTS[c]) for c in cat
    ])
    hours = rng.choice(24, size=n_tickets, p=_hour_weights())
    created = (t_orders["order_date"] + pd.to_timedelta(rng.integers(0, 21, n_tickets), unit="D")
               + pd.to_timedelta(hours, unit="h") + pd.to_timedelta(rng.integers(0, 60, n_tickets), unit="m"))

    priority = rng.choice(PRIORITIES, size=n_tickets, p=[0.2, 0.5, 0.3])
    channel = rng.choice(CHANNELS, size=n_tickets, p=[0.2, 0.3, 0.35, 0.15])

    # First response (minutes): faster on whatsapp/chat, slower off-hours.
    ch_factor = pd.Series(channel).map({"phone": 0.8, "email": 2.0, "whatsapp": 0.6, "chat": 0.5}).to_numpy()
    pr_factor = pd.Series(priority).map({"high": 0.5, "medium": 1.0, "low": 1.6}).to_numpy()
    off_hours = ((hours < 8) | (hours >= 18)).astype(float) * 2.0 + 1.0
    first_min = rng.lognormal(np.log(60), 0.8, n_tickets) * ch_factor * pr_factor * off_hours

    # Resolution (hours): depends on reason, priority and planting season.
    reason_factor = pd.Series(reasons).map({
        "Atraso na entrega": 1.0, "Produto danificado": 1.2, "Dúvida técnica": 0.4,
        "Cobrança indevida": 0.8, "Troca ou devolução": 1.5, "Falha no equipamento": 2.5,
    }).to_numpy()
    res_pr = pd.Series(priority).map({"high": 0.5, "medium": 1.0, "low": 1.4}).to_numpy()
    season = np.where(created.dt.month.isin([9, 10, 11]), 1.3, 1.0)
    res_h = rng.lognormal(np.log(30), 0.7, n_tickets) * reason_factor * res_pr * season

    reopened = rng.poisson(np.where(reasons == "Falha no equipamento", 0.35, 0.08))
    is_open = rng.random(n_tickets) < 0.04

    tickets = pd.DataFrame({
        "ticket_id": np.arange(1, n_tickets + 1),
        "order_id": t_orders["order_id"].to_numpy(),
        "reason": reasons,
        "priority": priority,
        "channel": channel,
        "created_at": created,
        "first_response_at": created + pd.to_timedelta(first_min, unit="m"),
        "resolved_at": created + pd.to_timedelta(res_h, unit="h"),
        "reopened_count": reopened,
        "status": np.where(is_open, "open", "resolved"),
    })
    tickets.loc[is_open, "resolved_at"] = pd.NaT

    return {"branches": branches, "products": products, "orders": orders,
            "tickets_raw": _make_dirty(tickets, rng)}


def _hour_weights() -> np.ndarray:
    w = np.array([1] * 6 + [3, 6, 10, 10, 9, 8, 7, 9, 10, 9, 8, 6, 4, 3, 2, 2, 1, 1], dtype=float)
    return w / w.sum()


def _make_dirty(tickets: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Return the tickets as an 'export': all text, with realistic mess."""
    df = tickets.copy()
    n = len(df)

    # Spelling variants for ~60% of rows, plus a few unmappable free-text reasons.
    reason = df["reason"].astype(object)
    for i in np.where(rng.random(n) < 0.60)[0]:
        reason.iat[i] = str(rng.choice(VARIANTS[reason.iat[i]]))
    for i in np.where(rng.random(n) < 0.02)[0]:
        reason.iat[i] = str(rng.choice(["outro motivo", "ver observacao", "xyz??"]))
    # Shouting and stray spaces.
    for i in np.where(rng.random(n) < 0.05)[0]:
        reason.iat[i] = "  " + str(reason.iat[i]).upper() + " "
    # Missing reasons.
    reason[rng.random(n) < 0.04] = None
    df["reason"] = reason

    # Missing first response (not recorded) on ~3% of rows.
    df.loc[rng.random(n) < 0.03, "first_response_at"] = pd.NaT
    # Impossible timestamps: resolved before created on ~1.5% of resolved rows.
    bad = (rng.random(n) < 0.015) & df["resolved_at"].notna()
    df["resolved_at"] = df["resolved_at"].mask(bad, df["created_at"] - pd.Timedelta(hours=3))

    for col in ["created_at", "first_response_at", "resolved_at"]:
        df[col] = df[col].dt.strftime("%Y-%m-%d %H:%M:%S")
    df = df.astype(object).where(df.notna(), None)
    df["ticket_id"] = df["ticket_id"].astype(str)
    df["order_id"] = df["order_id"].astype(str)
    df["reopened_count"] = df["reopened_count"].astype(str)

    # Exported twice by mistake: ~3% duplicate rows.
    dups = df.sample(frac=0.03, random_state=int(rng.integers(0, 1_000_000)))
    return pd.concat([df, dups], ignore_index=True).sample(frac=1, random_state=1).reset_index(drop=True)
