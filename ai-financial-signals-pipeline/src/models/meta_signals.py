"""
Meta-signals model layer for AI-enhanced financial strategy.

Includes:
- prepare_ml_features: Builds features and next-day up/down labels.
- chronological_split: Holds out the most recent rows for testing.
- train_meta_model: Trains XGBoost classifier on the earlier rows, reports on the holdout.
- predict_positions: Uses trained model to set the position held the following day.
"""

import pandas as pd
import numpy as np
from xgboost import XGBClassifier
from sklearn.metrics import classification_report


def prepare_ml_features(df: pd.DataFrame, signal_cols: list, return_col: str = 'returns', threshold: float = 0.0):
    """
    Prepares X (features) and y (labels) for ML model.
    Label = 1 if next-day return > threshold, else 0.
    The last row is dropped because its next-day return isn't known yet.
    """
    next_return = df[return_col].shift(-1)
    valid = df[signal_cols].notna().all(axis=1) & next_return.notna()

    X = df.loc[valid, signal_cols]
    y = (next_return[valid] > threshold).astype(int)
    return X, y


def chronological_split(X, y, test_size: float = 0.2):
    """
    Splits time-ordered rows so every test row is later than every training row.

    The row just before the test period is dropped: its label is the return earned on the
    first test day, so training on it would leak test information.
    """
    split = len(X) - int(round(len(X) * test_size))
    if split < 2 or split >= len(X):
        raise ValueError(f"Not enough rows ({len(X)}) for test_size={test_size}")
    return X.iloc[:split - 1], X.iloc[split:], y.iloc[:split - 1], y.iloc[split:]


def train_meta_model(X, y, test_size=0.2, random_state=42):
    """
    Trains XGBoost classifier on the earlier rows and reports on the later holdout.

    Returns:
        (model, test_index): the fitted model and the index of the holdout rows, so the
        backtest can be limited to data the model never saw.
    """
    X_train, X_test, y_train, y_test = chronological_split(X, y, test_size)

    model = XGBClassifier(n_estimators=100, max_depth=3, learning_rate=0.1,
                          eval_metric='logloss', random_state=random_state)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    print(classification_report(y_test, y_pred, zero_division=0))

    return model, X_test.index


def predict_positions(df: pd.DataFrame, model, signal_cols: list):
    """
    Adds the model's next-day call (predicted_position, +1/-1) and the position to hold.

    Signals use the day's close, so a prediction can only be traded the next day:
    `position` is the previous row's prediction. Rows without full signals get no position.
    """
    df = df.copy()
    valid = df[signal_cols].notna().all(axis=1)
    df['predicted_prob'] = np.nan
    df.loc[valid, 'predicted_prob'] = model.predict_proba(df.loc[valid, signal_cols])[:, 1]
    df['predicted_position'] = np.where(df['predicted_prob'] > 0.5, 1, -1)
    df.loc[~valid, 'predicted_position'] = 0
    df['position'] = df['predicted_position'].shift(1)
    return df
