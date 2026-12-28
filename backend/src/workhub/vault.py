import sys
from typing import Protocol, Self, cast
from uuid import UUID, uuid4

from pydantic import SecretStr


class SecureStore(Protocol):
    def set_password(self, service: str, username: str, password: str) -> None: ...
    def get_password(self, service: str, username: str) -> str | None: ...


class VaultUnavailable(Exception):
    pass


class Vault:
    service = "local.workhub.credentials"

    def __init__(self, store: SecureStore):
        self.store = store

    @classmethod
    def keychain(cls) -> Self:
        if sys.platform != "darwin":
            raise VaultUnavailable
        from keyring.backends.macOS import Keyring

        return cls(cast(SecureStore, Keyring()))

    def save(self, value: SecretStr, reference: UUID | None = None) -> UUID:
        reference = reference or uuid4()
        if not value.get_secret_value():
            raise ValueError("An empty credential cannot be saved.")
        try:
            self.store.set_password(self.service, str(reference), value.get_secret_value())
            return reference
        except Exception:
            raise VaultUnavailable from None

    def resolve(self, reference: UUID) -> SecretStr:
        try:
            value = self.store.get_password(self.service, str(reference))
        except Exception:
            raise VaultUnavailable from None
        if not value:
            raise VaultUnavailable
        return SecretStr(value)
