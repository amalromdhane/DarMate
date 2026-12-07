from sqlalchemy import or_, select

from app.domain.entities import entities as e
from app.domain.repositories import ports
from app.infrastructure.models.payment import PaymentReceiptModel as M
from app.infrastructure.repositories.base import SqlRepository


class SqlPaymentReceiptRepository(SqlRepository[e.PaymentReceipt], ports.PaymentReceiptRepository):
    model, entity = M, e.PaymentReceipt

    def find_by_payment_intent(self, payment_intent_id):
        return self._first(select(M).where(M.stripe_payment_intent_id == payment_intent_id))

    def list_for_user(self, user_id, box):
        if box == "paid":
            cond = M.payer_id == user_id
        elif box == "received":
            cond = M.owner_id == user_id
        else:
            cond = or_(M.payer_id == user_id, M.owner_id == user_id)
        return self._all(select(M).where(cond).order_by(M.paid_at.desc(), M.id.desc()))

    def list_all(self):
        return self._all(select(M).order_by(M.paid_at.desc(), M.id.desc()))
