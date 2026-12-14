from __future__ import annotations
from fastmcp import FastMCP
from ...settings import settings

ml_mcp = FastMCP("Machine Learning")
_model = None
_explainer = None


def _load():
    global _model, _explainer
    if _model is not None:
        return
    import joblib
    _model = joblib.load(settings.ML_MODEL_PATH)
    try:
        import shap
        _explainer = shap.TreeExplainer(_model)
    except Exception:
        _explainer = None


@ml_mcp.tool
async def predict_fraud(features: dict) -> dict:
    """Predict fraud/AML risk from a feature dictionary."""
    _load()
    import numpy as np
    keys = sorted(features.keys())
    X = np.array([[float(features[k]) for k in keys]])
    proba = float(_model.predict_proba(X)[0, 1])
    return {
        "risk_score": proba,
        "is_high_risk": proba > settings.RISK_THRESHOLD,
        "model_version": settings.ML_MODEL_VERSION,
    }


@ml_mcp.tool
async def explain_prediction(features: dict, top_k: int = 5) -> list[dict]:
    """Top SHAP contributions for a prediction."""
    _load()
    if _explainer is None:
        return [{"error": "Explainability unavailable for this model"}]
    import numpy as np
    keys = sorted(features.keys())
    X = np.array([[float(features[k]) for k in keys]])
    sv = _explainer.shap_values(X)
    if isinstance(sv, list):
        sv = sv[0]
    sv = sv[0]
    order = np.argsort(np.abs(sv))[::-1][: max(1, int(top_k))]
    return [{"feature": keys[i], "shap_value": float(sv[i])} for i in order]