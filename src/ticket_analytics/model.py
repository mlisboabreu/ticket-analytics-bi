"""Small classification model: will a ticket miss its resolution SLA?

Only information known when the ticket is opened is used (no reopen count, no response time),
so the model could in principle run at creation time.
"""
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from .config import SEED

CATEGORICAL = ["priority", "reason", "channel", "product_category", "state"]
NUMERIC = ["hour", "month"]


def build_dataset(facts: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    df = facts.dropna(subset=["resolution_met"]).copy()
    df["hour"] = pd.to_datetime(df["created_at"]).dt.hour
    df["month"] = pd.to_datetime(df["created_at"]).dt.month
    y = (~df["resolution_met"].astype(bool)).astype(int)  # 1 = missed the SLA
    return df[CATEGORICAL + NUMERIC], y


def train_and_evaluate(facts: pd.DataFrame) -> dict:
    X, y = build_dataset(facts)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=SEED, stratify=y)

    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ("num", "passthrough", NUMERIC),
    ])
    model = Pipeline([("pre", pre), ("clf", LogisticRegression(max_iter=1000, class_weight="balanced"))])
    model.fit(X_tr, y_tr)
    baseline = DummyClassifier(strategy="most_frequent").fit(X_tr, y_tr)

    def metrics(m):
        pred = m.predict(X_te)
        proba = m.predict_proba(X_te)[:, 1]
        return {
            "precision": round(float(precision_score(y_te, pred, zero_division=0)), 3),
            "recall": round(float(recall_score(y_te, pred, zero_division=0)), 3),
            "f1": round(float(f1_score(y_te, pred, zero_division=0)), 3),
            "roc_auc": round(float(roc_auc_score(y_te, proba)), 3),
        }

    # Top drivers: largest positive coefficients = most associated with missing the SLA.
    names = model.named_steps["pre"].get_feature_names_out()
    coefs = pd.Series(model.named_steps["clf"].coef_[0], index=names).sort_values(ascending=False)
    return {
        "train_rows": int(len(X_tr)), "test_rows": int(len(X_te)),
        "positive_rate_test": round(float(y_te.mean()), 3),
        "model": metrics(model), "baseline_most_frequent": metrics(baseline),
        "top_drivers": [{"feature": k.replace("cat__", "").replace("num__", ""), "coef": round(float(v), 3)}
                        for k, v in coefs.head(5).items()],
    }
