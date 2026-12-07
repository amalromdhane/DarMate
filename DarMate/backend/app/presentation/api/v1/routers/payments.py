from fastapi import APIRouter, Depends, Header, Request

from app.application.interfaces.services import PaymentGateway
from app.application.use_cases import rentals as uc
from app.core.exceptions import ValidationFailedError
from app.presentation.dependencies.security import provide

router = APIRouter(prefix="/payments", tags=["Paiements"])


@router.post("/stripe/webhook", include_in_schema=False)
async def stripe_webhook(request: Request, stripe_signature: str | None = Header(default=None, alias="Stripe-Signature"),
                         gateway: PaymentGateway = Depends(provide(PaymentGateway)),
                         finalize: uc.FinalizeRentalPayment = Depends(provide(uc.FinalizeRentalPayment))):
    """Webhook Stripe : pas d'authentification utilisateur, la SIGNATURE Stripe fait foi (corps brut obligatoire)."""
    if not stripe_signature:
        raise ValidationFailedError("Signature Stripe manquante.")
    paid = gateway.parse_webhook(await request.body(), stripe_signature)
    if paid:
        finalize.execute(paid)
    return {"received": True}
