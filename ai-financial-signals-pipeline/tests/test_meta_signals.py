"""Checks that the ML backtest can't see the future. Uses generated prices, no network."""

import numpy as np
import pandas as pd
import pytest

from src.backtest.simple_backtester import backtest_returns
from src.features.signals import add_macd, add_momentum, add_rsi, add_sma
from src.models.meta_signals import (
    chronological_split,
    predict_positions,
    prepare_ml_features,
    train_meta_model,
)

SIGNALS = ["rsi_14", "sma_20", "momentum_10", "macd"]


@pytest.fixture
def prices() -> pd.DataFrame:
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"close": 200 * np.exp(np.cumsum(rng.normal(0, 0.018, 250)))})
    df = add_macd(add_momentum(add_sma(add_rsi(df, 14), 20), 10))
    df["returns"] = df["close"].pct_change()
    return df


def test_labels_are_next_day_direction(prices):
    X, y = prepare_ml_features(prices, SIGNALS)
    for i in X.index:
        assert y[i] == int(prices["returns"][i + 1] > 0)


def test_last_day_is_not_labelled(prices):
    X, _ = prepare_ml_features(prices, SIGNALS)
    assert prices.index[-1] not in X.index


def test_split_is_chronological_and_labels_do_not_overlap(prices):
    X, y = prepare_ml_features(prices, SIGNALS)
    X_train, X_test, y_train, y_test = chronological_split(X, y)
    # A training label at day t uses the return on t + 1, which must precede the test period.
    assert X_train.index.max() + 1 < X_test.index.min()
    assert len(X_train) == len(y_train) and len(X_test) == len(y_test)


def test_split_rejects_too_little_data(prices):
    X, y = prepare_ml_features(prices, SIGNALS)
    with pytest.raises(ValueError):
        chronological_split(X.head(2), y.head(2))


def test_position_is_previous_days_prediction(prices):
    X, y = prepare_ml_features(prices, SIGNALS)
    model, _ = train_meta_model(X, y)
    result = backtest_returns(predict_positions(prices, model, SIGNALS))

    assert (result["position"].iloc[1:].values == result["predicted_position"].iloc[:-1].values).all()
    day = 100
    expected = result["predicted_position"][day - 1] * result["returns"][day]
    assert result["strategy_returns"][day] == pytest.approx(expected)


def test_holdout_is_most_recent_days(prices):
    X, y = prepare_ml_features(prices, SIGNALS)
    _, test_index = train_meta_model(X, y)
    assert list(test_index) == list(X.index[-len(test_index):])
