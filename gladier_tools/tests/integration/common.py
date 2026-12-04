"""Shared by the integration tests"""

import time

# GCS mapped collections for Globus Tutorial Endpoint 1 and 2.
TUTORIAL_1 = "6c54cade-bde5-45c1-bdea-f4bd71dba2cc"
TUTORIAL_2 = "31ce9ba0-176d-45a5-add3-f37d233ba47d"


def wait_for_run(client, run):
    """Wait for a flow run to finish, cancelling it if it stalls. Returns the final status"""
    status = run["status"]
    for _ in range(60):
        if status != "ACTIVE":
            break
        time.sleep(5)
        status = client.get_status(run["run_id"])["status"]
    if status in ("ACTIVE", "INACTIVE"):
        client.flows_manager.flows_client.cancel_run(run["run_id"])
    return status
