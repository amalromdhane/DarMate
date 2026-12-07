"""Ports des services externes et utilitaires (implémentés par l'infrastructure)."""
from abc import ABC, abstractmethod
from dataclasses import dataclass


class UnitOfWork(ABC):
    @abstractmethod
    def commit(self) -> None: ...
    @abstractmethod
    def rollback(self) -> None: ...


class PasswordHasher(ABC):
    @abstractmethod
    def hash(self, password: str) -> str: ...
    @abstractmethod
    def verify(self, password: str, password_hash: str) -> bool: ...


class TokenService(ABC):
    @abstractmethod
    def create_access_token(self, user_id: int, roles: list[str]) -> str: ...
    @abstractmethod
    def new_opaque_token(self) -> tuple[str, str]: ...
    @abstractmethod
    def hash_token(self, raw: str) -> str: ...


@dataclass
class UploadedFile:
    filename: str
    content_type: str
    data: bytes


class FileStorage(ABC):
    """Stockage de fichiers. `private=True` : jamais servi publiquement."""

    @abstractmethod
    def save(self, folder: str, file: UploadedFile, allowed_mimes: dict[str, str],
             max_bytes: int, private: bool) -> str: ...
    @abstractmethod
    def read(self, path: str) -> bytes: ...
    @abstractmethod
    def delete(self, path: str) -> None: ...


class EmailSender(ABC):
    @abstractmethod
    def send(self, to: str, subject: str, body: str) -> None: ...


class RealtimePublisher(ABC):
    @abstractmethod
    def publish_message(self, user_ids: list[int], payload: dict) -> None: ...


@dataclass
class CheckoutSessionInfo:
    id: str
    url: str


@dataclass
class PaymentSessionInfo:
    """État d'une session de paiement, tel que rapporté par le prestataire (Stripe)."""
    id: str
    rental_request_id: int | None
    paid: bool
    payment_intent_id: str | None = None
    amount_total: int | None = None
    currency: str | None = None


class PaymentGateway(ABC):
    @abstractmethod
    def create_checkout_session(self, *, rental_request_id: int, title: str, rent_minor: int, fee_minor: int,
                                fee_percent: str, currency: str, customer_email: str | None,
                                success_url: str, cancel_url: str) -> CheckoutSessionInfo: ...
    @abstractmethod
    def retrieve_session(self, session_id: str) -> PaymentSessionInfo: ...
    @abstractmethod
    def parse_webhook(self, payload: bytes, signature: str) -> PaymentSessionInfo | None:
        """Vérifie la signature ; retourne la session payée, ou None si l'événement ne nous concerne pas."""
    @abstractmethod
    def refund(self, payment_intent_id: str) -> None: ...
