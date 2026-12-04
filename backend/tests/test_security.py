from app.core.security import hash_password, verify_password

def test_password_hash_is_not_plain_text():
    hashed = hash_password("Strong-Passphrase-2026!")
    assert hashed != "Strong-Passphrase-2026!"
    assert verify_password("Strong-Passphrase-2026!", hashed)
    assert not verify_password("incorrect", hashed)
