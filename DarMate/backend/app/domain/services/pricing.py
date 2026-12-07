"""Calcul du prix à payer : loyer + frais de service (5 % par défaut). Fonction pure, sans dépendance framework."""
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

_CENT = Decimal("0.01")


@dataclass(frozen=True)
class Pricing:
    # montants affichés à l'utilisateur, en euros
    rent_dt: Decimal
    fee_dt: Decimal
    total_dt: Decimal
    # montants réellement envoyés à Stripe, en plus petite unité de la devise (centimes)
    rent_minor: int
    fee_minor: int
    total_minor: int
    currency: str


def compute_pricing(rent_dt: Decimal, fee_percent: Decimal, dt_to_currency: Decimal, currency: str) -> Pricing:
    rent_dt = Decimal(rent_dt).quantize(_CENT, ROUND_HALF_UP)
    fee_dt = (rent_dt * fee_percent / 100).quantize(_CENT, ROUND_HALF_UP)
    rent_minor = int((rent_dt * dt_to_currency * 100).quantize(Decimal("1"), ROUND_HALF_UP))
    fee_minor = int((Decimal(rent_minor) * fee_percent / 100).quantize(Decimal("1"), ROUND_HALF_UP))
    return Pricing(rent_dt, fee_dt, rent_dt + fee_dt, rent_minor, fee_minor, rent_minor + fee_minor, currency.lower())
