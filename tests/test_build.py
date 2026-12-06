import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402


def test_monthly_table():
    df = build.load()
    assert len(df) == 252 and df["date"].is_monotonic_increasing
    share = df["oil_trade_usd_invoicing_pct"] + df["oil_trade_non_usd_pct"]
    assert ((share - 100).abs() < 0.05).all()


def test_dashboard_spec_is_valid_and_linked():
    spec = build.dashboard(build.load()).to_dict(validate=True)
    text = str(spec)
    assert "brush" in text and "regression" in text


def test_alt_text_mentions_all_three_charts():
    t = build.alt_text(build.load())
    assert all(k in t for k in ("Chart 1", "Chart 2", "Chart 3"))
