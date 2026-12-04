import pytest

from gladier import GladierBaseClient


@pytest.fixture
def make_client(tmp_path, monkeypatch):
    """
    Create Gladier clients which share only a secrets config and token database, in a temporary
    directory. Every flow deployed is deleted afterwards.

    ``client_cls`` is a client class, usually made with ``@generate_flow_definition``.
    """
    clients = []
    secrets = str(tmp_path / "gladier-secrets.cfg")

    def _make(client_cls):
        # Classes made by @generate_flow_definition can't be subclassed
        monkeypatch.setattr(GladierBaseClient, "secret_config_filename", secrets)
        clients.append(client_cls())
        return clients[-1]

    yield _make

    deleted = set()
    for client in clients:
        flow_id = client.get_flow_id()
        if flow_id and flow_id not in deleted:
            client.flows_manager.flows_client.delete_flow(flow_id)
            deleted.add(flow_id)
    if clients:
        clients[0].logout()
