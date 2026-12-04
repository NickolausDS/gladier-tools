"""
Integration tests for the DeleteIf tool. Most of what it does happens in the Globus Flows
service: the path checks are flow expressions and the delete is a Transfer action.

Skipped unless GLADIER_CLIENT_ID and GLADIER_CLIENT_SECRET are set. See README.md.
"""

import os

import globus_sdk
import pytest
from gladier import GladierBaseClient, generate_flow_definition

from gladier_tools.globus import DeleteIf, Transfer
from gladier_tools.tests.integration.common import TUTORIAL_1, TUTORIAL_2, wait_for_run

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not (os.getenv("GLADIER_CLIENT_ID") and os.getenv("GLADIER_CLIENT_SECRET")),
        reason="GLADIER_CLIENT_ID and GLADIER_CLIENT_SECRET are required",
    ),
]

PARENT = "/~/"
# The only file ever deleted for real. It is transferred by the test, to the home directory of
# the client on tutorial collection 2.
TRANSFERRED_FILE = "/~/gladier-tools-integration-delete-if.txt"
# Relative paths, like ``foo/bar`` instead of ``/foo/bar``. A file can't be deleted directly in the
# top level directory, since the parent directory must end in '/', so this directory is created
# for the test, and removed afterwards.
RELATIVE_DIRECTORY = "gladier-tools-integration-relative/"
RELATIVE_FILE = RELATIVE_DIRECTORY + "file.txt"
# Never exists, for runs which must not delete anything. If a guard failed open this would be
# deleted, which fails the run, rather than deleting anything real.
MISSING_FILE = "/~/gladier-tools-integration-does-not-exist.txt"


@generate_flow_definition
class JustDeleteIf(GladierBaseClient):
    mapped_collections = [TUTORIAL_2]
    gladier_tools = [DeleteIf]


@generate_flow_definition
class TransferAndDelete(GladierBaseClient):
    mapped_collections = [TUTORIAL_1, TUTORIAL_2]
    gladier_tools = [Transfer, DeleteIf]


@generate_flow_definition(
    modifiers={
        "DeleteIfEvaluate": {
            "Parameters": {"delete.=": "Transfer.status == 'SUCCEEDED' and input.cleanup"}
        },
    }
)
class TransferAndDeleteIfRequested(GladierBaseClient):
    mapped_collections = [TUTORIAL_1, TUTORIAL_2]
    gladier_tools = [Transfer, DeleteIf]


def delete_input(path, parent=PARENT, **extra):
    return {
        "delete_if_endpoint_id": TUTORIAL_2,
        "delete_if_path": path,
        "delete_if_parent_directory": parent,
        **extra,
    }


def transfer_input(**extra):
    return {
        "transfer_source_endpoint_id": TUTORIAL_1,
        "transfer_destination_endpoint_id": TUTORIAL_2,
        "transfer_source_path": "/home/share/godata/file3.txt",
        "transfer_destination_path": TRANSFERRED_FILE,
        "transfer_recursive": False,
        **extra,
    }


def run_flow(client, flow_input):
    """Run the flow. Returns the final status and the output of the flow."""
    run = client.run_flow({"input": flow_input}, label="Gladier Tools integration delete-if")
    status = wait_for_run(client, run)
    return status, client.get_status(run["run_id"])["details"].get("output", {})


@pytest.mark.parametrize(
    "path, parent, failed_check",
    [
        (PARENT, PARENT, "longer_than_parent"),  # the parent itself is never deleted
        ("/~", PARENT, "longer_than_parent"),  # the parent, without the trailing slash
        ("/other/gladier-tools-it.txt", PARENT, "starts_with_parent"),  # outside the parent
        ("/~/../etc/passwd", PARENT, "no_traversal"),  # traversal
        ("/~/dir/../../etc", PARENT, "no_traversal"),  # traversal, nested
        ("/~/file..txt", PARENT, "no_traversal"),  # '..' anywhere is refused
        ("/~x/gladier-tools-it.txt", "/~", "parent_ends_with_slash"),  # sibling sharing a prefix
        # Relative paths, which have the same rules as absolute paths
        ("gladier-tools-it/", "gladier-tools-it/", "longer_than_parent"),  # the parent itself
        ("gladier-tools-it/file.txt", "gladier-tools-it", "parent_ends_with_slash"),
        ("gladier-tools-it/../file.txt", "gladier-tools-it/", "no_traversal"),
        ("gladier-tools-it/dir/../../x", "gladier-tools-it/", "no_traversal"),
        ("gladier-tools-itx/file.txt", "gladier-tools-it/", "starts_with_parent"),  # sibling
        ("other/file.txt", "gladier-tools-it/", "starts_with_parent"),  # outside the parent
        ("file.txt", "", "parent_ends_with_slash"),  # no parent at all
        # Absolute and relative paths are never mixed, even when they name the same place
        ("gladier-tools-it/file.txt", "/gladier-tools-it/", "starts_with_parent"),
        ("/gladier-tools-it/file.txt", "gladier-tools-it/", "starts_with_parent"),
    ],
)
def test_delete_is_skipped(make_client, path, parent, failed_check):
    client = make_client(JustDeleteIf)
    status, output = run_flow(client, delete_input(path, parent))
    assert status == "SUCCEEDED"
    assert output["DeleteIfEvaluate"][failed_check] is False
    assert "DeleteIfDelete" not in output


def test_fail_on_skip_fails_the_run(make_client):
    client = make_client(JustDeleteIf)
    status, output = run_flow(
        client, delete_input("/other/gladier-tools-it.txt", delete_if_fail_on_skip=True)
    )
    assert status == "FAILED"
    assert "DeleteIfDelete" not in output


def test_fail_on_skip_false_skips_quietly(make_client):
    client = make_client(JustDeleteIf)
    status, output = run_flow(
        client, delete_input("/other/gladier-tools-it.txt", delete_if_fail_on_skip=False)
    )
    assert status == "SUCCEEDED"
    assert "DeleteIfDelete" not in output


def test_transferred_file_is_deleted(make_client):
    """Transfer a file, then delete it with the tool in the same flow"""
    client = make_client(TransferAndDelete)
    status, output = run_flow(client, {**transfer_input(), **delete_input(TRANSFERRED_FILE)})
    assert status == "SUCCEEDED"
    assert output["Transfer"]["status"] == "SUCCEEDED"
    assert output["DeleteIfEvaluate"] == {
        "delete": True,
        "parent_ends_with_slash": True,
        "longer_than_parent": True,
        "starts_with_parent": True,
        "no_traversal": True,
    }
    assert output["DeleteIfDelete"]["status"] == "SUCCEEDED"


@pytest.fixture
def relative_directory():
    """Create the directory used for relative paths, and remove it with everything in it"""
    app = globus_sdk.ClientApp(
        "gladier-tools-integration",
        client_id=os.environ["GLADIER_CLIENT_ID"],
        client_secret=os.environ["GLADIER_CLIENT_SECRET"],
    )
    transfer = globus_sdk.TransferClient(app=app)
    transfer.add_app_data_access_scope(TUTORIAL_2)

    absolute = f"/~/{RELATIVE_DIRECTORY}"
    try:
        transfer.operation_mkdir(TUTORIAL_2, absolute)
    except globus_sdk.TransferAPIError as err:
        if err.code != "ExternalError.MkdirFailed.Exists":
            raise

    yield RELATIVE_DIRECTORY

    delete = globus_sdk.DeleteData(TUTORIAL_2, recursive=True)
    delete.add_item(absolute)
    task = transfer.submit_delete(delete)
    transfer.task_wait(task["task_id"], timeout=300, polling_interval=5)


def test_transferred_file_is_deleted_with_relative_paths(make_client, relative_directory):
    """Transfer a file to a relative path, then delete it using only relative paths"""
    client = make_client(TransferAndDelete)
    status, output = run_flow(
        client,
        {
            **transfer_input(transfer_destination_path=RELATIVE_FILE),
            **delete_input(RELATIVE_FILE, relative_directory),
        },
    )
    assert status == "SUCCEEDED"
    assert output["Transfer"]["status"] == "SUCCEEDED"
    assert output["DeleteIfEvaluate"] == {
        "delete": True,
        "parent_ends_with_slash": True,
        "longer_than_parent": True,
        "starts_with_parent": True,
        "no_traversal": True,
    }
    assert output["DeleteIfDelete"]["status"] == "SUCCEEDED"


def test_modifiers_only_change_what_they_set(make_client):
    default = make_client(TransferAndDelete).flow_definition["States"]
    modified = make_client(TransferAndDeleteIfRequested).flow_definition["States"]

    params = modified["DeleteIfEvaluate"]["Parameters"]
    assert params["delete.="] == "Transfer.status == 'SUCCEEDED' and input.cleanup"
    # The path checks are all still there
    assert params == {
        **default["DeleteIfEvaluate"]["Parameters"],
        "delete.=": params["delete.="],
    }
    # The tool itself is never modified
    assert DeleteIf.flow_definition["States"]["DeleteIfEvaluate"]["Parameters"]["delete.="] == "True"


def test_extra_condition_can_prevent_a_delete(make_client):
    """The transferred file is left alone unless the ``cleanup`` input asks for it to be deleted"""
    client = make_client(TransferAndDeleteIfRequested)

    status, output = run_flow(client, {**transfer_input(), **delete_input(TRANSFERRED_FILE),
                                       "cleanup": False})
    assert status == "SUCCEEDED"
    assert output["Transfer"]["status"] == "SUCCEEDED"
    assert output["DeleteIfEvaluate"]["delete"] is False
    assert "DeleteIfDelete" not in output

    # The extra condition can't override the path checks, even when it is true
    status, output = run_flow(client, {**transfer_input(), **delete_input(TRANSFERRED_FILE, "/other/"),
                                       "cleanup": True})
    assert status == "SUCCEEDED"
    assert output["DeleteIfEvaluate"]["delete"] is True
    assert output["DeleteIfEvaluate"]["starts_with_parent"] is False
    assert "DeleteIfDelete" not in output

    # Now delete the file transferred by the runs above
    status, output = run_flow(client, {**transfer_input(), **delete_input(TRANSFERRED_FILE),
                                       "cleanup": True})
    assert status == "SUCCEEDED"
    assert output["DeleteIfDelete"]["status"] == "SUCCEEDED"
