import pytest
from app_bff.adapters.aes_gcm_value_sealer import AesGcmValueSealer
from app_bff.adapters.hmac_csrf_signer import HmacCsrfSigner
from app_bff.adapters.key_ring import KeyRing
from app_bff.application.sealed_value_rejected import SealedValueRejectedError

OLD_RING = KeyRing("k1", {"k1": b"o" * 32})
ROTATED_RING = KeyRing("k2", {"k1": b"o" * 32, "k2": b"n" * 32})


def test_sealer_rotated_key_ring_opens_values_sealed_with_previous_key() -> None:
    sealed = AesGcmValueSealer(OLD_RING).seal(b"synthetic-tokens", b"session-a")

    assert AesGcmValueSealer(ROTATED_RING).unseal(sealed, b"session-a") == b"synthetic-tokens"


def test_sealer_other_session_binding_fails_authentication() -> None:
    sealer = AesGcmValueSealer(OLD_RING)
    sealed = sealer.seal(b"synthetic-tokens", b"session-a")

    with pytest.raises(SealedValueRejectedError):
        sealer.unseal(sealed, b"session-b")


def test_csrf_signer_token_of_other_session_is_rejected_and_rotation_keeps_old_tokens() -> None:
    token = HmacCsrfSigner(OLD_RING).sign("session-a")
    rotated = HmacCsrfSigner(ROTATED_RING)

    assert rotated.verify("session-a", token)
    assert not rotated.verify("session-b", token)
