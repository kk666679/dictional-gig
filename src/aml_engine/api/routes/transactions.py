from fastapi import APIRouter, Depends
from sqlalchemy import select

from aml_engine.database.connection import session_scope
from aml_engine.database.models import TransactionModel
from aml_engine.security.auth import require_user

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("")
def list_transactions(user: dict = Depends(require_user)):
    with session_scope() as s:
        rows = s.scalars(select(TransactionModel).order_by(TransactionModel.transaction_time.desc())).all()
        return [
            {
                "transaction_id": t.transaction_id,
                "source_account": t.source_account,
                "destination_account": t.destination_account,
                "amount": float(t.amount),
                "currency": t.currency,
                "transaction_time": t.transaction_time.isoformat(),
                "payment_channel": t.payment_channel,
                "transaction_reference": t.transaction_reference,
                "merchant_id": t.merchant_id,
                "transaction_purpose": t.transaction_purpose,
                "mcc": getattr(t, "mcc", None),
                "time_bucket": t.transaction_time.strftime("%H:00"),
                "night_indicator": t.transaction_time.hour >= 22 or t.transaction_time.hour < 6,
                "location": getattr(t, "location", None),
                "location_country": getattr(t, "location_country", None),
                "category_median_ticket": float(t.category_median_ticket) if getattr(t, "category_median_ticket", None) is not None else None,
                "related_party": bool(getattr(t, "related_party", False)),
                "arm_length": bool(getattr(t, "arm_length", True)),
            }
            for t in rows
        ]
