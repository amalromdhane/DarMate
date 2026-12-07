"""Reçus de paiement : émission (appelée par le code de paiement) et consultation (API en lecture seule)."""
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from app.application.dto.dto import Actor, ReceiptView
from app.application.interfaces.services import UnitOfWork
from app.application.use_cases.common import AuditService, NotificationService, UserDirectory
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationFailedError
from app.domain.entities import entities as e
from app.domain.entities.enums import NotificationType
from app.domain.repositories import ports


class IssueReceipt:
    """Émet le reçu d'un paiement confirmé (ex. webhook Stripe). Idempotent sur stripe_payment_intent_id.

    Le propriétaire est déduit de l'annonce ; le payeur est celui qui a payé (par défaut l'auteur de la demande).
    Aucune route publique ne l'expose : un reçu ne peut pas être créé, modifié ou supprimé depuis l'API.
    """

    def __init__(self, requests: ports.RentalRequestRepository, props: ports.PropertyRepository,
                 receipts: ports.PaymentReceiptRepository, directory: UserDirectory, notifications: NotificationService,
                 audit: AuditService, uow: UnitOfWork) -> None:
        self.requests, self.props, self.receipts = requests, props, receipts
        self.directory, self.notifications, self.audit, self.uow = directory, notifications, audit, uow

    def execute(self, rental_request_id: int, amount: Decimal, *, payer_id: int | None = None,
                service_fee: Decimal = Decimal("0"), currency: str = "TND", paid_at: datetime | None = None,
                stripe_session_id: str | None = None, stripe_payment_intent_id: str | None = None) -> e.PaymentReceipt:
        if stripe_payment_intent_id:
            existing = self.receipts.find_by_payment_intent(stripe_payment_intent_id)
            if existing:
                return existing
        amount, service_fee = Decimal(amount), Decimal(service_fee)
        if amount <= 0 or service_fee < 0 or service_fee > amount:
            raise ValidationFailedError("Montant de paiement invalide.")
        req = self.requests.get(rental_request_id)
        if req is None:
            raise NotFoundError("Demande introuvable.")
        prop = self.props.get(req.property_id)
        paid_at = paid_at or datetime.now(timezone.utc).replace(tzinfo=None)
        payer = payer_id or req.created_by_id
        receipt = self.receipts.add(e.PaymentReceipt(
            receipt_number=f"REC-{paid_at:%Y%m%d}-{uuid4().hex[:8].upper()}", rental_request_id=req.id,
            property_id=prop.id, owner_id=prop.owner_id, payer_id=payer, amount=amount, service_fee=service_fee,
            currency=currency, stripe_session_id=stripe_session_id,
            stripe_payment_intent_id=stripe_payment_intent_id, paid_at=paid_at))
        self.notifications.notify(prop.owner_id, NotificationType.RENTAL_RESPONSE, "Paiement reçu",
                                  f"{self.directory.name_of(payer)} a payé {amount} {currency} pour « {prop.title} ».",
                                  f"/receipts/{receipt.id}")
        self.notifications.notify(payer, NotificationType.RENTAL_RESPONSE, "Reçu de paiement",
                                  f"Votre paiement de {amount} {currency} pour « {prop.title} » est enregistré.",
                                  f"/receipts/{receipt.id}")
        self.audit.log(payer, "payment.receipt", "payment_receipt", receipt.id, amount=str(amount),
                       receipt_number=receipt.receipt_number, owner_id=prop.owner_id)
        self.uow.commit()
        return receipt


class ReceiptViews:
    def __init__(self, props: ports.PropertyRepository, directory: UserDirectory) -> None:
        self.props, self.directory = props, directory

    def build(self, receipts: list[e.PaymentReceipt]) -> list[ReceiptView]:
        out = []
        for r in receipts:
            prop = self.props.get(r.property_id)
            out.append(ReceiptView(r, prop.title if prop else "", self.directory.name_of(r.owner_id),
                                   self.directory.name_of(r.payer_id)))
        return out


class ListReceipts:
    def __init__(self, receipts: ports.PaymentReceiptRepository, views: ReceiptViews) -> None:
        self.receipts, self.views = receipts, views

    def execute(self, actor: Actor, box: str | None) -> list[ReceiptView]:
        if box == "all":
            if not actor.is_admin:
                raise ForbiddenError("Réservé aux administrateurs.")
            return self.views.build(self.receipts.list_all())
        return self.views.build(self.receipts.list_for_user(actor.id, box))


class GetReceipt:
    def __init__(self, receipts: ports.PaymentReceiptRepository, views: ReceiptViews) -> None:
        self.receipts, self.views = receipts, views

    def execute(self, actor: Actor, receipt_id: int) -> ReceiptView:
        r = self.receipts.get(receipt_id)
        # 404 (et non 403) pour ne pas révéler l'existence d'un reçu à un tiers
        if r is None or not (actor.is_admin or actor.id in (r.payer_id, r.owner_id)):
            raise NotFoundError("Reçu introuvable.")
        return self.views.build([r])[0]
