from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class ReceiptOut(BaseModel):
    id: int
    receipt_number: str
    rental_request_id: int
    property_id: int
    property_title: str
    owner_id: int
    owner_name: str
    payer_id: int
    payer_name: str
    amount: Decimal
    service_fee: Decimal
    currency: str
    stripe_payment_intent_id: str | None
    paid_at: datetime
    created_at: datetime | None
