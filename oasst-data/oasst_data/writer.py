import gzip
import json
from datetime import datetime
from pathlib import Path
from typing import Iterable, Optional, TextIO

from oasst_data.schemas import ExportMessageNode, ExportMessageTree
from oasst_data.validator import validate_message_tree


def default_serializer(obj):
    """JSON serializer for objects not serializable by default json code"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError("Type %s not serializable" % type(obj))


def open_jsonl_write(file_name: str | Path) -> TextIO:
    file_name = Path(file_name)
    if file_name.suffix == ".gz":
        return gzip.open(str(file_name), mode="wt", encoding="UTF-8")
    else:
        return file_name.open("w", encoding="UTF-8")


def write_tree(
    file: TextIO,
    tree: ExportMessageTree,
    exclude_none: bool = False,
) -> None:
    json.dump(tree.dict(exclude_none=exclude_none), file, default=default_serializer)
    file.write("\n")


def write_message_trees(
    output_file_name: str | Path,
    trees: Iterable[ExportMessageTree],
    exclude_none: bool,
) -> None:
    with open_jsonl_write(output_file_name) as file:
        # write one tree per line
        for tree in trees:
            write_tree(file, tree)


def write_message(
    file: TextIO,
    message: ExportMessageNode,
    exclude_none: bool = False,
) -> None:
    message = message.copy(deep=False, exclude={"replies"})
    json.dump(
        message.dict(exclude_none=exclude_none),
        file,
        default=default_serializer,
    )
    file.write("\n")


def write_messages(
    output_file_name: str | Path,
    messages: Iterable[ExportMessageNode],
    exclude_none: bool,
) -> None:
    with open_jsonl_write(output_file_name) as file:
        # write one message per line
        for message in messages:
            write_message(file, message, exclude_none)


def write_validated_trees(
    output_file_name: str | Path,
    trees: Iterable[ExportMessageTree],
    exclude_none: bool = False,
    skip_invalid: bool = True,
    max_text_length: Optional[int] = None,
) -> dict:
    """
    Write message trees to file with optional validation.

    Args:
        output_file_name: Path to output file
        trees: Trees to write
        exclude_none: Whether to exclude None fields
        skip_invalid: If True, skip invalid trees; if False, raise on invalid
        max_text_length: Max text length for validation (None to use default)

    Returns:
        Dict with counts of written and skipped trees
    """
    written = 0
    skipped = 0

    with open_jsonl_write(output_file_name) as file:
        for tree in trees:
            validation_args = {"tree": tree}
            if max_text_length:
                validation_args["max_text_length"] = max_text_length

            result = validate_message_tree(**validation_args)

            if result.is_valid:
                write_tree(file, tree, exclude_none)
                written += 1
            elif skip_invalid:
                skipped += 1
            else:
                raise ValueError(f"Invalid tree {tree.message_tree_id}: {result.errors}")

    return {"written": written, "skipped": skipped}
