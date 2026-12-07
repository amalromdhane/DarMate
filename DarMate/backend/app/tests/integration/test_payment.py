"""Paiement Stripe : +5 % de frais, confirmation uniquement après paiement, webhook signé, idempotence, remboursement."""
import hashlib
import hmac
import json
import time
from decimal import Decimal

import pytest

from app.application.interfaces import services as sp
from app.core.config import settings
from app.infrastructure import container
from app.infrastructure.external_services.stripe_gateway import StripePaymentGateway
from app.tests.integration.test_properties import make_property

API = "/api/v1"
WHSEC = "whsec_test_secret"


class FakeGateway(StripePaymentGateway):
    """Même logique de webhook (vérification de signature réelle), mais sans appel réseau vers Stripe."""
    def __init__(self):
        self.created, self.refunded, self.paid_sessions = [], [], set()

    def create_checkout_session(self, **kw):
        self.created.append(kw)
        return sp.CheckoutSessionInfo(id=f"cs_test_{kw['rental_request_id']}", url="https://checkout.stripe.test/pay/abc")

    def retrieve_session(self, session_id):
        rid = int(session_id.rsplit("_", 1)[1])
        return sp.PaymentSessionInfo(session_id, rid, session_id in self.paid_sessions, "pi_123", 20475, "eur")

    def refund(self, payment_intent_id):
        self.refunded.append(payment_intent_id)


@pytest.fixture
def gateway(monkeypatch):
    gw = FakeGateway()
    monkeypatch.setitem(container._SINGLETONS, sp.PaymentGateway, gw)
    monkeypatch.setattr(settings, "stripe_webhook_secret", WHSEC)
    monkeypatch.setattr(settings, "stripe_currency", "eur")
    monkeypatch.setattr(settings, "dt_to_stripe_rate", Decimal("1"))
    monkeypatch.setattr(settings, "service_fee_percent", Decimal("5"))
    return gw


def user(client, email, role):
    r = client.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rdOK", "first_name": "T", "last_name": "U", "roles": [role]})
    assert r.status_code == 201, r.text
    t = client.post(f"{API}/auth/login", json={"email": email, "password": "Passw0rdOK"}).json()["access_token"]
    return {"Authorization": f"Bearer {t}"}


def accepted_request(client, city_id, category_id):
    owner, seeker = user(client, "owner@test.tn", "OWNER"), user(client, "seeker@test.tn", "SEEKER")
    pid = make_property(client, owner, city_id, category_id)["id"]  # loyer 650.00 €
    rid = client.post(f"{API}/rental-requests", json={"property_id": pid}, headers=seeker).json()["id"]
    return owner, seeker, pid, rid


def signed_webhook(client, session_id, rid, event="checkout.session.completed", secret=WHSEC):
    body = json.dumps({"id": "evt_1", "object": "event", "type": event, "data": {"object": {
        "id": session_id, "object": "checkout.session", "payment_status": "paid", "payment_intent": "pi_123",
        "amount_total": 20475, "currency": "eur", "metadata": {"rental_request_id": str(rid)}}}})
    ts = str(int(time.time()))
    sig = hmac.new(secret.encode(), f"{ts}.{body}".encode(), hashlib.sha256).hexdigest()
    return client.post(f"{API}/payments/stripe/webhook", content=body, headers={"Stripe-Signature": f"t={ts},v1={sig}", "Content-Type": "application/json"})


def test_checkout_adds_5_percent_and_confirms_only_after_payment(client, city_id, category_id, gateway):
    owner, seeker, pid, rid = accepted_request(client, city_id, category_id)
    # pas de paiement tant que le propriétaire n'a pas accepté
    assert client.post(f"{API}/rental-requests/{rid}/checkout", headers=seeker).status_code == 409
    client.patch(f"{API}/rental-requests/{rid}/status", json={"status": "ACCEPTED"}, headers=owner)
    # le propriétaire ne peut pas payer à la place du client
    assert client.post(f"{API}/rental-requests/{rid}/checkout", headers=owner).status_code == 403

    r = client.post(f"{API}/rental-requests/{rid}/checkout", headers=seeker)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["checkout_url"].startswith("https://checkout.stripe.test")
    assert Decimal(body["rent_amount"]) == Decimal("650.00") and Decimal(body["service_fee"]) == Decimal("32.50")
    assert Decimal(body["total_amount"]) == Decimal("682.50")
    sent = gateway.created[0]  # 650,00 € ; frais 5 % = 32,50 € ; total 682,50 €
    assert (sent["rent_minor"], sent["fee_minor"]) == (65000, 3250)
    # tant que Stripe n'a rien confirmé : rien n'est loué
    assert client.get(f"{API}/rental-requests/{rid}", headers=seeker).json()["status"] == "ACCEPTED"
    assert client.get(f"{API}/properties/{pid}").json()["status"] != "RENTED"

    # webhook non signé / mal signé : refusé
    assert client.post(f"{API}/payments/stripe/webhook", content="{}").status_code == 422
    assert signed_webhook(client, f"cs_test_{rid}", rid, secret="whsec_wrong").status_code == 422
    assert client.get(f"{API}/rental-requests/{rid}", headers=seeker).json()["status"] == "ACCEPTED"

    # webhook signé : location confirmée ; un rejeu ne casse rien
    assert signed_webhook(client, f"cs_test_{rid}", rid).status_code == 200
    assert signed_webhook(client, f"cs_test_{rid}", rid).status_code == 200
    done = client.get(f"{API}/rental-requests/{rid}", headers=seeker).json()
    assert done["status"] == "CONFIRMED" and Decimal(done["total_amount"]) == Decimal("682.50") and done["paid_at"]
    assert client.get(f"{API}/properties/{pid}").json()["status"] == "RENTED"
    assert gateway.refunded == []


def test_sync_on_return_from_stripe(client, city_id, category_id, gateway):
    owner, seeker, pid, rid = accepted_request(client, city_id, category_id)
    client.patch(f"{API}/rental-requests/{rid}/status", json={"status": "ACCEPTED"}, headers=owner)
    client.post(f"{API}/rental-requests/{rid}/checkout", headers=seeker)
    assert client.post(f"{API}/rental-requests/{rid}/payment/sync", headers=seeker).json()["status"] == "ACCEPTED"  # pas encore payé
    gateway.paid_sessions.add(f"cs_test_{rid}")
    assert client.post(f"{API}/rental-requests/{rid}/payment/sync", headers=seeker).json()["status"] == "CONFIRMED"


def test_payment_after_cancellation_is_refunded(client, city_id, category_id, gateway):
    owner, seeker, pid, rid = accepted_request(client, city_id, category_id)
    client.patch(f"{API}/rental-requests/{rid}/status", json={"status": "ACCEPTED"}, headers=owner)
    client.post(f"{API}/rental-requests/{rid}/checkout", headers=seeker)
    client.patch(f"{API}/rental-requests/{rid}/status", json={"status": "CANCELLED"}, headers=seeker)
    assert signed_webhook(client, f"cs_test_{rid}", rid).status_code == 200
    assert gateway.refunded == ["pi_123"]
    assert client.get(f"{API}/rental-requests/{rid}", headers=seeker).json()["status"] == "CANCELLED"
