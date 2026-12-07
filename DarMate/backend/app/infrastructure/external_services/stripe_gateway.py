"""Passerelle Stripe Checkout (page de paiement hébergée par Stripe : aucune donnée de carte ne transite par notre serveur)."""
import logging

import stripe

from app.application.interfaces import services as ports
from app.core.config import settings
from app.core.exceptions import AppError, ValidationFailedError

logger = logging.getLogger("darmate.stripe")


class PaymentProviderError(AppError):
    status_code = 502
    default_message = "Le service de paiement est momentanément indisponible. Réessayez dans un instant."


def _to_info(session) -> ports.PaymentSessionInfo:
    meta = session["metadata"] or {}
    rid = meta["rental_request_id"] if "rental_request_id" in meta else None
    return ports.PaymentSessionInfo(
        id=session["id"],
        rental_request_id=int(rid) if rid else None,
        paid=session["payment_status"] == "paid",
        payment_intent_id=session["payment_intent"],
        amount_total=session["amount_total"],
        currency=session["currency"],
    )


class StripePaymentGateway(ports.PaymentGateway):
    def _key(self) -> str:
        if not settings.stripe_secret_key:
            raise PaymentProviderError("Le paiement n'est pas configuré (STRIPE_SECRET_KEY manquant).")
        return settings.stripe_secret_key

    def create_checkout_session(self, *, rental_request_id, title, rent_minor, fee_minor, fee_percent, currency,
                                customer_email, success_url, cancel_url):
        def line(name: str, amount: int) -> dict:
            return {"quantity": 1, "price_data": {"currency": currency, "unit_amount": amount, "product_data": {"name": name}}}
        try:
            session = stripe.checkout.Session.create(
                api_key=self._key(), mode="payment", client_reference_id=str(rental_request_id),
                customer_email=customer_email, metadata={"rental_request_id": str(rental_request_id)},
                payment_intent_data={"metadata": {"rental_request_id": str(rental_request_id)}},
                line_items=[line(f"Loyer – {title}"[:250], rent_minor), line(f"Frais de service ({fee_percent} %)", fee_minor)],
                success_url=success_url, cancel_url=cancel_url,
                # idempotence : un double clic ne crée pas deux sessions distinctes pour les mêmes montants
                idempotency_key=f"checkout-{rental_request_id}-{rent_minor}-{fee_minor}-{currency}",
            )
        except stripe.StripeError as exc:
            logger.exception("Stripe: création de session impossible")
            raise PaymentProviderError() from exc
        return ports.CheckoutSessionInfo(id=session["id"], url=session["url"])

    def retrieve_session(self, session_id):
        try:
            return _to_info(stripe.checkout.Session.retrieve(session_id, api_key=self._key()))
        except stripe.StripeError as exc:
            logger.exception("Stripe: lecture de session impossible")
            raise PaymentProviderError() from exc

    def parse_webhook(self, payload, signature):
        if not settings.stripe_webhook_secret:
            raise PaymentProviderError("STRIPE_WEBHOOK_SECRET manquant.")
        try:
            event = stripe.Webhook.construct_event(payload, signature, settings.stripe_webhook_secret)
        except (ValueError, stripe.SignatureVerificationError) as exc:
            raise ValidationFailedError("Signature Stripe invalide.") from exc
        if event["type"] in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
            info = _to_info(event["data"]["object"])
            return info if info.paid else None
        return None

    def refund(self, payment_intent_id):
        try:
            stripe.Refund.create(payment_intent=payment_intent_id, api_key=self._key(),
                                 idempotency_key=f"refund-{payment_intent_id}")
        except stripe.StripeError:
            logger.exception("Stripe: remboursement automatique échoué pour %s — à traiter à la main", payment_intent_id)
