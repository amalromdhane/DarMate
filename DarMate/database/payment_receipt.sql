-- Table des reçus de paiement (à exécuter dans phpMyAdmin > onglet SQL, ou via Alembic)
CREATE TABLE IF NOT EXISTS payment_receipt (
    id BIGINT NOT NULL AUTO_INCREMENT,
    receipt_number VARCHAR(30) NOT NULL,
    rental_request_id BIGINT NOT NULL,
    property_id BIGINT NOT NULL,
    owner_id BIGINT NOT NULL,
    payer_id BIGINT NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    service_fee DECIMAL(10, 2) NOT NULL DEFAULT 0,
    currency VARCHAR(3) NOT NULL DEFAULT 'TND',
    stripe_session_id VARCHAR(255) NULL,
    stripe_payment_intent_id VARCHAR(255) NULL,
    paid_at DATETIME NOT NULL,
    created_at DATETIME NOT NULL DEFAULT (CURRENT_TIMESTAMP),
    PRIMARY KEY (id),
    UNIQUE KEY uq_receipt_number (receipt_number),
    UNIQUE KEY uq_receipt_payment_intent (stripe_payment_intent_id),
    CONSTRAINT ck_receipt_amount_positive CHECK (amount > 0),
    KEY ix_payment_receipt_rental_request_id (rental_request_id),
    KEY ix_payment_receipt_property_id (property_id),
    KEY ix_payment_receipt_owner_id (owner_id),
    KEY ix_payment_receipt_payer_id (payer_id),
    FOREIGN KEY (rental_request_id) REFERENCES rental_request (id) ON DELETE RESTRICT,
    FOREIGN KEY (property_id) REFERENCES property (id) ON DELETE RESTRICT,
    FOREIGN KEY (owner_id) REFERENCES user (id) ON DELETE RESTRICT,
    FOREIGN KEY (payer_id) REFERENCES user (id) ON DELETE RESTRICT
);

-- Rattrapage : un reçu pour chaque paiement déjà enregistré dans rental_request (vos 2 lignes payées)
INSERT INTO payment_receipt
    (receipt_number, rental_request_id, property_id, owner_id, payer_id, amount, service_fee,
     stripe_session_id, stripe_payment_intent_id, paid_at)
SELECT CONCAT('REC-', DATE_FORMAT(rr.paid_at, '%Y%m%d'), '-', LPAD(rr.id, 8, '0')),
       rr.id, rr.property_id, p.owner_id, COALESCE(rr.applicant_user_id, rr.created_by_id),
       rr.total_amount, rr.service_fee, rr.stripe_session_id, rr.stripe_payment_intent_id, rr.paid_at
FROM rental_request rr
JOIN property p ON p.id = rr.property_id
WHERE rr.paid_at IS NOT NULL AND rr.total_amount > 0
  AND NOT EXISTS (SELECT 1 FROM payment_receipt r WHERE r.stripe_payment_intent_id = rr.stripe_payment_intent_id);
