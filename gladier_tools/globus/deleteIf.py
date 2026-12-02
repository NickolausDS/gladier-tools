from gladier import GladierBaseTool


class DeleteIf(GladierBaseTool):
    """
    Gladier Tool which deletes a file or directory on a Globus collection.

    Example Input:

        {
            "delete_if_endpoint_id": "my-endpoint-uuid",
            "delete_if_path": "/my/path/",
            "delete_if_parent_directory": "/my/",

            # Optional
            "delete_if_fail_on_skip": True,
        }

    By default, the tool checks if the path is valid and within the parent_directory.
    Optionally, a modifier can be passed for optional expression evaluation, which adds
    an additional condition which must pass for a successful delete. For example:

        @generate_flow_definition(modifiers={
            'DeleteIfEvaluate': {
                'Parameters': {'delete.=': "InputTransfer.status == 'SUCCEEDED'"},
            },
        })
        class MyClient(GladierBaseClient):
            gladier_tools = [InputTransfer, DeleteIf]

    Inputs:
        delete_if_endpoint_id: Globus collection id.
        delete_if_path: Path of the file or directory to delete.
        delete_if_parent_directory: Directory the delete must stay within,
            ending in '/'. Only paths strictly inside it are deleted, never
            the directory itself, and paths containing '..' are refused.
        delete_if_fail_on_skip: Optional. If true, the flow fails with
            the error DeleteIfSkipped when the delete is skipped for any reason.
    """

    flow_definition = {
        "Comment": "Delete a path if it is inside the parent directory.",
        "StartAt": "DeleteIfEvaluate",
        "States": {
            "DeleteIfEvaluate": {
                "Comment": "Evaluate whether the path is inside the parent directory and the optional extra condition is true.",
                "Type": "ExpressionEval",
                "Parameters": {
                    "delete.=": "True",
                    "parent_ends_with_slash.=": "input.delete_if_parent_directory[-1:] == '/'",
                    "longer_than_parent.=": "len(input.delete_if_path) > len(input.delete_if_parent_directory)",
                    "starts_with_parent.=": "input.delete_if_path[:len(input.delete_if_parent_directory)] == input.delete_if_parent_directory",
                    "no_traversal.=": "'..' not in input.delete_if_path",
                },
                "ResultPath": "$.DeleteIfEvaluate",
                "Next": "DeleteIfChoice",
            },
            "DeleteIfChoice": {
                "Comment": "Decide whether to delete the directory.",
                "Type": "Choice",
                "Choices": [
                    {
                        "And": [
                            {
                                "Variable": "$.DeleteIfEvaluate.delete",
                                "BooleanEquals": True,
                            },
                            {
                                "Variable": "$.DeleteIfEvaluate.parent_ends_with_slash",
                                "BooleanEquals": True,
                            },
                            {
                                "Variable": "$.DeleteIfEvaluate.longer_than_parent",
                                "BooleanEquals": True,
                            },
                            {
                                "Variable": "$.DeleteIfEvaluate.starts_with_parent",
                                "BooleanEquals": True,
                            },
                            {
                                "Variable": "$.DeleteIfEvaluate.no_traversal",
                                "BooleanEquals": True,
                            },
                        ],
                        "Next": "DeleteIfDelete",
                    },
                ],
                "Default": "DeleteIfFailOnSkipPresent",
            },
            "DeleteIfFailOnSkipPresent": {
                "Comment": "The delete was skipped. Is the optional fail on skip input given?",
                "Type": "Choice",
                "Choices": [
                    {
                        "Variable": "$.input.delete_if_fail_on_skip",
                        "IsPresent": True,
                        "Next": "DeleteIfFailOnSkipChoice",
                    },
                ],
                "Default": "DeleteIfSkip",
            },
            "DeleteIfFailOnSkipChoice": {
                "Comment": "Fail the flow if the input asks to fail when the delete is skipped.",
                "Type": "Choice",
                "Choices": [
                    {
                        "Variable": "$.input.delete_if_fail_on_skip",
                        "BooleanEquals": True,
                        "Next": "DeleteIfFail",
                    },
                ],
                "Default": "DeleteIfSkip",
            },
            "DeleteIfFail": {
                "Comment": "Fail the flow because the delete was skipped.",
                "Type": "Fail",
                "Error": "DeleteIfSkipped",
                "Cause": "The delete was skipped: the path is outside the parent directory, or the extra delete condition was false. See DeleteIfEvaluate in the run for the results of each check.",
            },
            "DeleteIfDelete": {
                "Comment": "Recursively delete the directory.",
                "Type": "Action",
                "ActionUrl": "https://transfer.actions.globus.org/delete",
                "Parameters": {
                    "endpoint.$": "$.input.delete_if_endpoint_id",
                    "recursive": True,
                    "DATA": [
                        {
                            "DATA_TYPE": "delete_item",
                            "path.$": "$.input.delete_if_path",
                        },
                    ],
                },
                "ResultPath": "$.DeleteIfDelete",
                "WaitTime": 600,
                "End": True,
            },
            "DeleteIfSkip": {
                "Comment": "The path is outside the parent directory or the extra condition was false, skip the delete.",
                "Type": "Pass",
                "End": True,
            },
        },
    }

    flow_transition_states = ["DeleteIfDelete", "DeleteIfSkip"]

    required_input = [
        "delete_if_endpoint_id",
        "delete_if_path",
        "delete_if_parent_directory",
    ]
