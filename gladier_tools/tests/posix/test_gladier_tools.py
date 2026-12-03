import pytest
from gladier import GladierBaseClient, generate_flow_definition

from .mocks import MOCK_LOGIN_MANAGER

GLADIER_TOOLS = [
    # Posix
    'gladier_tools.posix.Tar',
    'gladier_tools.posix.UnTar',
    'gladier_tools.posix.Encrypt',
    'gladier_tools.posix.Decrypt',
    'gladier_tools.posix.AsymmetricEncrypt',
    'gladier_tools.posix.AsymmetricDecrypt',
    'gladier_tools.posix.HttpsDownloadFile',

    # Globus
    'gladier_tools.globus.Transfer',

    # Publish
    'gladier_tools.publish.Publishv2',
]


@pytest.mark.parametrize('import_string', GLADIER_TOOLS)
def test_use_gladier_tool(import_string):

    @generate_flow_definition
    class MyGladierClass(GladierBaseClient):
        gladier_tools = [import_string]

    MyGladierClass(login_manager=MOCK_LOGIN_MANAGER)


DEPRECATED_TOOLS = [
    'gladier_tools.posix.Encrypt',
    'gladier_tools.posix.Decrypt',
    'gladier_tools.posix.AsymmetricEncrypt',
    'gladier_tools.posix.AsymmetricDecrypt',
]


@pytest.mark.parametrize('import_string', DEPRECATED_TOOLS)
def test_encryption_tools_deprecated(import_string):
    import importlib
    module_name, class_name = import_string.rsplit('.', 1)
    tool_class = getattr(importlib.import_module(module_name), class_name)
    with pytest.warns(DeprecationWarning, match='deprecated and will be removed'):
        tool_class()
