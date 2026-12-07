from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import PK, Base, created, pk


class PaymentReceiptModel(Base):
    """Reçu de paiement : trace immuable (jamais modifiée ni supprimée par l'application)."""
    __tablename__ = "payment_receipt"
    __table_args__ = (CheckConstraint("amount > 0", name="ck_receipt_amount_positive"),)
    id: Mapped[int] = pk()
    receipt_number: Mapped[str] = mapped_column(String(30), unique=True)
    rental_request_id: Mapped[int] = mapped_column(PK, ForeignKey("rental_request.id", ondelete="RESTRICT"), index=True)
    property_id: Mapped[int] = mapped_column(PK, ForeignKey("property.id", ondelete="RESTRICT"), index=True)
    owner_id: Mapped[int] = mapped_column(PK, ForeignKey("user.id", ondelete="RESTRICT"), index=True)
    payer_id: Mapped[int] = mapped_column(PK, ForeignKey("user.id", ondelete="RESTRICT"), index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    service_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    currency: Mapped[str] = mapped_column(String(3), default="TND")
    stripe_session_id: Mapped[str | None] = mapped_column(String(255))
    stripe_payment_intent_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    paid_at: Mapped[datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime] = created()
