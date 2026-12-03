from gladier import GladierBaseTool, generate_flow_definition


def asymmetric_decrypt(**data):
    import os
    from cryptography.hazmat.primitives.serialization import \
        load_ssh_private_key
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives import hashes

    private_file = data['private_key_path']
    if '~' in private_file:
        private_file = os.path.expanduser(private_file)

    password = data.get('asym_decrypt_password', None)
    if isinstance(password, str):
        # Flow inputs are JSON, so the password arrives as a string
        password = password.encode('utf-8')

    with open(private_file, 'rb') as pri_file:
        private_key = load_ssh_private_key(pri_file.read(), password)

    infile = data['asym_decrypt_file']
    if '~' in infile:
        infile = os.path.expanduser(infile)

    with open(infile, 'rb') as in_file:
        ciphertext = in_file.read()

    plaintext = private_key.decrypt(
        ciphertext,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )

    output_file = data.get('output_file', infile[:len(infile)-4])
    if '~' in output_file:
        output_file = os.path.expanduser(output_file)

    with open(output_file, 'wb') as outfile:
        outfile.write(plaintext)

    return output_file


@generate_flow_definition
class AsymmetricDecrypt(GladierBaseTool):
    """
    The Asymmetric Decrypt tool takes in a file encrypted by the asymmetric
    encryption tool and  the path to the RSA public key to perform decryption
    on the file.
    The output file can be passed in as a flow_input. If no output file
    passed, the last 4 characters (.rsa) of the input file are removed.
    It has not been found to be compatible with 3rd party encryption/decryption
    tools.

    .. deprecated:: 0.6.0
        RSA-OAEP can only encrypt a payload smaller than the key size (190 bytes for a 2048-bit
        key), so this tool fails on any real file. Use a hybrid scheme or an established tool such
        as age or GPG.
        This tool will be removed in a future release.

    FuncX Functions:

    * asymmetric_decrypt (funcx_endpoint_compute)

    :param private_key_path: Path to the id_rsa file which contains
        the RSA private key. Defaults to ~/.ssh/id_rsa if not passed in.
    :param asym_decrypt_file: File which needs to be decrypted.
    :param funcx_endpoint_compute: By default, uses the ``compute``
        funcx endpoint.
    :param asym_decrypt_password: (Optional) If the private file is password
        protected, pass it in through this argument. Password protected
        OpenSSH keys require the ``bcrypt`` package on the endpoint.
    :param output_file: (Optional) Path to the output file which holds the
        decrypted contents.
    :returns output_path: Location of the decrypted file.
    """

    def __init__(self, *args, **kwargs):
        import warnings
        warnings.warn(
            'The AsymmetricDecrypt tool is deprecated and will be removed in a '
            'future release. RSA-OAEP can only encrypt a payload smaller than the '
            'key size (190 bytes for a 2048-bit key), so this tool fails on any '
            'real file. Use a hybrid scheme or an established tool such as age or '
            'GPG.',
            DeprecationWarning,
            stacklevel=2,
        )
        super().__init__(*args, **kwargs)

    compute_functions = [asymmetric_decrypt]
    required_input = [
        'private_key_path',
        'asym_decrypt_file',
        'compute_endpoint'
    ]

    flow_input = {
        'private_key_path': '~/.ssh/id_rsa'
    }
