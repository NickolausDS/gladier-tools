from gladier import GladierBaseTool, generate_flow_definition


def encrypt(**data):
    import pathlib
    import base64
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.concatkdf import ConcatKDFHash

    password = bytes(data['encrypt_key'], 'utf-8')
    ckdf = ConcatKDFHash(algorithm=hashes.SHA256(), length=32,
                         otherinfo=None)
    key = base64.urlsafe_b64encode(ckdf.derive(password))
    fernet = Fernet(key)

    infile = pathlib.Path(data['encrypt_input']).expanduser()
    if data.get('encrypt_output'):
        outfile = pathlib.Path(data['encrypt_output']).expanduser()
    else:
        outfile = infile.with_suffix(f'{infile.suffix}.aes')

    # Encrypt and write the new file
    with open(infile, 'rb') as file:
        encrypted = fernet.encrypt(file.read())
    with open(outfile, 'wb+') as encrypted_file:
        encrypted_file.write(encrypted)
    return str(outfile)


@generate_flow_definition(modifiers={
    'encrypt': {'ExceptionOnActionFailure': True}
})
class Encrypt(GladierBaseTool):
    """
    The Encrypt tool takes in a file and a password to perform
    Fernet (AES-128-CBC with HMAC-SHA256) symmetric key encryption on the file.
    The original file is left in place and the encrypted contents are written
    to a new file, which has the extension (.aes) added to its name.
    The whole file is read into memory, so this is not suitable for large files.
    It has not been found to be compatible with 3rd party encryption/decryption
    tools.

    .. deprecated:: 0.6.0
        Fernet encryption reads the entire file into memory (several times the file size), so it is
        unsuitable for large files, and the password is converted to a key with an unsalted, fast
        hash that offers little protection against brute-force attacks.
        This tool will be removed in a future release.

    FuncX Functions:

    * encrypt (funcx_endpoint_compute)

    :param encrypt_input: Path to the file which needs to be encrypted.
    :param encrypt_output: Custom path to outputfile. Default is the same
        file with the '.aes' suffix added
    :param encrypt_key: Symmetric key or "password" which can be used to
        decrypt the encrypted file.
    :param funcx_endpoint_compute: By default, uses the ``compute``
        funcx endpoint.
    :returns output_path: Location of the encrypted file.
    """

    def __init__(self, *args, **kwargs):
        import warnings
        warnings.warn(
            'The Encrypt tool is deprecated and will be removed in a future '
            'release. Fernet encryption reads the entire file into memory (several '
            'times the file size), so it is unsuitable for large files, and the '
            'password is converted to a key with an unsalted, fast hash that offers '
            'little protection against brute-force attacks.',
            DeprecationWarning,
            stacklevel=2,
        )
        super().__init__(*args, **kwargs)

    compute_functions = [encrypt]
    required_input = [
        'encrypt_input',
        'encrypt_key',
        'compute_endpoint'
    ]
