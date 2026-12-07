"""Reçu de paiement détaillé (texte + HTML) envoyé au locataire après un paiement Stripe réussi."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from html import escape

_SYMBOLS = {"eur": "€", "usd": "$", "gbp": "£", "tnd": "DT"}


@dataclass
class ReceiptData:
    number: str
    paid_at: datetime
    payer_name: str
    payer_email: str
    owner_name: str
    property_title: str
    property_address: str | None
    desired_move_in: str | None
    rent: Decimal
    fee: Decimal
    fee_percent: str
    total: Decimal
    currency: str
    payment_reference: str | None
    request_id: int


def _money(v: Decimal, currency: str) -> str:
    sym = _SYMBOLS.get(currency.lower(), currency.upper())
    return f"{v:,.2f} {sym}".replace(",", " ")


def build_receipt(d: ReceiptData) -> tuple[str, str, str]:
    """Retourne (sujet, texte, html)."""
    when = d.paid_at.strftime("%d/%m/%Y à %H:%M")
    subject = f"Reçu de paiement {d.number} – {d.property_title}"
    rows = [
        ("Loyer", _money(d.rent, d.currency)),
        (f"Frais de service ({d.fee_percent} %)", _money(d.fee, d.currency)),
    ]
    info = [
        ("N° de reçu", d.number), ("Date du paiement", when), ("Payé par", f"{d.payer_name} ({d.payer_email})"),
        ("Propriétaire", d.owner_name), ("Logement", d.property_title),
    ]
    if d.property_address:
        info.append(("Adresse", d.property_address))
    if d.desired_move_in:
        info.append(("Date d'emménagement souhaitée", d.desired_move_in))
    info.append(("Demande de location", f"#{d.request_id}"))
    if d.payment_reference:
        info.append(("Référence de paiement (Stripe)", d.payment_reference))
    info.append(("Moyen de paiement", "Carte bancaire (Stripe)"))

    text = "\n".join([
        "DarMate – REÇU DE PAIEMENT", "=" * 32, "",
        *[f"{k} : {v}" for k, v in info], "", "DÉTAIL",
        *[f"  {k:<32}{v:>14}" for k, v in rows],
        f"  {'TOTAL PAYÉ':<32}{_money(d.total, d.currency):>14}", "",
        "Statut : PAYÉ – location confirmée.", "Conservez ce reçu comme justificatif de paiement.", "", "L'équipe DarMate",
    ])

    def tr(k, v, bold=False):
        w = "font-weight:700;" if bold else ""
        return (f"<tr><td style='padding:8px 0;color:#555;{w}'>{escape(k)}</td>"
                f"<td style='padding:8px 0;text-align:right;{w}'>{escape(v)}</td></tr>")

    html = f"""<div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;border:1px solid #e5e7eb;border-radius:12px;overflow:hidden">
  <div style="background:#0f766e;color:#fff;padding:20px 24px"><h2 style="margin:0">DarMate</h2><div>Reçu de paiement</div></div>
  <div style="padding:24px">
    <p style="margin-top:0">Bonjour {escape(d.payer_name)}, votre paiement a bien été reçu et votre location est <b>confirmée</b>.</p>
    <table style="width:100%;border-collapse:collapse">{''.join(tr(k, v) for k, v in info)}</table>
    <h3 style="border-bottom:2px solid #0f766e;padding-bottom:6px">Détail du paiement</h3>
    <table style="width:100%;border-collapse:collapse">{''.join(tr(k, v) for k, v in rows)}
      <tr><td colspan="2"><hr style="border:none;border-top:1px solid #e5e7eb"></td></tr>
      {tr("TOTAL PAYÉ", _money(d.total, d.currency), True)}</table>
    <p style="color:#777;font-size:12px;margin-bottom:0">Conservez ce reçu comme justificatif de paiement.</p>
  </div></div>"""
    return subject, text, html