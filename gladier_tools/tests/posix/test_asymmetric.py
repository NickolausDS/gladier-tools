import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from gladier_tools.posix.asymmetric_decrypt import asymmetric_decrypt
from gladier_tools.posix.asymmetric_encrypt import asymmetric_encrypt


def make_keys(tmp_path, password=None):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    encryption = (serialization.BestAvailableEncryption(password)
                  if password else serialization.NoEncryption())
    private_path = tmp_path / 'id_rsa'
    private_path.write_bytes(private_key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.OpenSSH, encryption))
    public_path = tmp_path / 'id_rsa.pub'
    public_path.write_bytes(private_key.public_key().public_bytes(
        serialization.Encoding.OpenSSH, serialization.PublicFormat.OpenSSH))
    return str(private_path), str(public_path)


def test_round_trip(tmp_path):
    private, public = make_keys(tmp_path)
    infile = tmp_path / 'secret.txt'
    infile.write_bytes(b'small secret')

    encrypted = asymmetric_encrypt(public_key_path=public, asym_encrypt_file=str(infile))
    assert encrypted == f'{infile}.rsa'
    infile.unlink()

    decrypted = asymmetric_decrypt(private_key_path=private, asym_decrypt_file=encrypted)
    assert decrypted == str(infile)
    assert infile.read_bytes() == b'small secret'


def test_encrypt_file_too_large(tmp_path):
    _, public = make_keys(tmp_path)
    infile = tmp_path / 'big.bin'
    infile.write_bytes(b'x' * 191)
    with pytest.raises(ValueError, match='can only encrypt up to 190 bytes'):
        asymmetric_encrypt(public_key_path=public, asym_encrypt_file=str(infile))


def test_encrypt_max_size_file(tmp_path):
    _, public = make_keys(tmp_path)
    infile = tmp_path / 'max.bin'
    infile.write_bytes(b'x' * 190)
    assert asymmetric_encrypt(public_key_path=public, asym_encrypt_file=str(infile))


def test_decrypt_password_as_string(tmp_path):
    private, public = make_keys(tmp_path, password=b'hunter2')
    infile = tmp_path / 'secret.txt'
    infile.write_bytes(b'small secret')
    encrypted = asymmetric_encrypt(public_key_path=public, asym_encrypt_file=str(infile))

    decrypted = asymmetric_decrypt(private_key_path=private, asym_decrypt_file=encrypted,
                                   asym_decrypt_password='hunter2',
                                   output_file=str(tmp_path / 'out.txt'))
    assert (tmp_path / 'out.txt').read_bytes() == b'small secret'
    assert decrypted == str(tmp_path / 'out.txt')


def test_decrypt_custom_output_home_does_not_overwrite_input(tmp_path, monkeypatch):
    monkeypatch.setenv('HOME', str(tmp_path))
    private, public = make_keys(tmp_path)
    infile = tmp_path / 'secret.txt'
    infile.write_bytes(b'small secret')
    encrypted = asymmetric_encrypt(public_key_path=public, asym_encrypt_file=str(infile))
    encrypted_bytes = (tmp_path / 'secret.txt.rsa').read_bytes()

    result = asymmetric_decrypt(private_key_path=private, asym_decrypt_file=encrypted,
                                output_file='~/decrypted.txt')
    assert result == str(tmp_path / 'decrypted.txt')
    assert (tmp_path / 'decrypted.txt').read_bytes() == b'small secret'
    # The encrypted input must be untouched
    assert (tmp_path / 'secret.txt.rsa').read_bytes() == encrypted_bytes
