import inspect as isc
from typing import Annotated, Literal, Union, get_args, get_origin, get_type_hints

import numpy as np
import pandas as pan

import services.score_service as sc


def is_injected(annotation):
    """Type for injected parameter"""
    return get_origin(annotation) is Annotated and "injected" in get_args(annotation)[1:]


def python_type_to_schema(t):
    """
    Transform static type to string for llm function schema

    Parameters:
        t: type

    Returns:
        info (dict)
    """
    origin = get_origin(t)
    if t is str:
        return {"type": "string"}
    if t is int:
        return {"type": "integer"}
    if t is float:
        return {"type": "number"}
    if t is bool:
        return {"type": "boolean"}
    if t is np.ndarray:
        return {"type": "array", "item": {"type": "number"}}
    if origin is list:
        item_type = get_args(t)[0]
        return {"type": "array", "items": python_type_to_schema(item_type)}
    if origin is dict:
        value_type = get_args(t)[1]
        return {"type": "object", "additionalProperties": python_type_to_schema(value_type)}
    if origin is Union:
        args = [a for a in get_args(t) if a is not type(None)]

        if len(args) == 1:
            return python_type_to_schema(args[0])

        return {"anyOf": [python_type_to_schema(a) for a in args]}
    if origin is Literal:
        return {"type": "string", "enum": list(get_args(t))}


def function_to_tool_schema(func) -> dict:
    """
    Make schema for llm for tool calling based on stringdoc and static type

    Parameters:
        func (list): function

    Returns:
        schema (dict)
    """
    hints = get_type_hints(func, include_extras=True)
    sig = isc.signature(func)

    properties = {}
    required = []

    for name, param in sig.parameters.items():
        annotation = hints.get(name, str)
        if is_injected(annotation):
            continue
        properties[name] = python_type_to_schema(annotation)
        if param.default is isc.Parameter.empty:
            required.append(name)
    return {
        "type": "function",
        "function": {
            "name": func.__name__,
            "description": isc.getdoc(func) or "",
            "parameters": {"type": "object", "properties": properties, "required": required},
        },
    }


def get_universe_info_constraint(
    columns: list[str], constraint: dict[str, list[str | float]]
) -> dict:
    """
    Return information about Universe dataset

    Parameters:
        columns (list): Column of the dataset to select.
        constraint (dict[str,list]): Constraints to apply on the row selection.

    Returns:
        info (dict)
    """
    data = pan.DataFrame(sc.get_universe())
    for key, val in constraint.items():
        mask = data[key].isin(val)
        data = data[mask]
    return data[columns].to_dict()


def get_universe_info(columns: list[str]) -> dict:
    """
    Return information about Universe dataset columns

    Parameters:
        columns (list): Column of the dataset to select.

    Returns:
        info (dict)
    """
    data = pan.DataFrame(sc.get_universe())
    return data[columns].to_dict()


def count_universe_info_constraint(constraint: dict[str, list[str | float]]) -> int:
    """
    Return number of row with matching constraint in the Universe dataset

    Parameters:
        constraint (dict[str,list]): Constraints to apply on the row selection.

    Returns:
        info (dict)
    """
    data = pan.DataFrame(sc.get_universe())
    for key, val in constraint.items():
        mask = data[key].isin(val)
        data = data[mask]
    return len(data)
