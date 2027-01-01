"""Main castep parser access routines."""
from __future__ import annotations

import io
import logging
import sys
from collections import ChainMap
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, TextIO

from castep_outputs.bin_parsers import PARSERS as BIN_PARSERS
from castep_outputs.parsers import PARSERS
from castep_outputs.parsers.castep_file_parser import Filters
from castep_outputs.utilities.dumpers import get_dumpers
from castep_outputs.utilities.utility import flatten_dict, json_safe, normalise

from .args import extract_parsables, parse_args

if TYPE_CHECKING:
    import argparse

    from castep_outputs.utilities.constants import OutFormats

ALL_PARSERS = ChainMap(PARSERS, BIN_PARSERS)


def parse_single(in_file: str | Path | TextIO,
                 parser: Callable[[TextIO], list[dict[str, Any]]] | None = None,
                 out_format: OutFormats = "print",
                 *,
                 loglevel: int = logging.WARNING,
                 testing: bool = False) -> list[dict]:
    """
    Parse a file using the given parser and post-process according to options.

    Parameters
    ----------
    in_file
        Input file to parse.
    parser
        Castep parser to use. If `None` will be determined from extension.
    out_format
        Format to dump as.
    loglevel
        Logging level.
    testing
        Whether used for test suite (disable processing fragile properties).

    Returns
    -------
    :
        Parsed data.

    Raises
    ------
    ValueError
        If invalid `parser` provided.
    """
    logging.basicConfig(format="%(levelname)s: %(message)s", level=loglevel)

    if isinstance(in_file, str):
        in_file = Path(in_file)

    if isinstance(parser, str):
        parser = PARSERS.get(parser)

    if parser is None and isinstance(in_file, Path):
        ext = in_file.suffix.strip(".")

        if ext not in ALL_PARSERS:
            raise ValueError(f"Parser for file {in_file} (assumed type: {ext}) not found")

        parser = ALL_PARSERS[ext]

    if parser is None:
        raise ValueError("Unable to determine parser. Please specify through arguments.")

    if parser is ALL_PARSERS["castep"] and testing:
        data = parser(in_file, filters=Filters.TESTING)
    else:
        data = parser(in_file)

    if out_format == "json" or testing:
        data = normalise(data, {dict: json_safe, complex: json_safe})
    elif out_format in {"yaml", "ruamel"}:
        data = normalise(data, {tuple: list})

    if testing:
        if isinstance(data, Sequence):
            data = [flatten_dict(run) for run in data]
        else:
            data = flatten_dict(data)

    return data


def parse_all(
        output: str | Path | TextIO | None = None,
        out_format: OutFormats = "json",
        *,
        loglevel: int = logging.WARNING,
        testing: bool = False,
        always_dict: bool = True,
        **files: Sequence[Path],
) -> None:
    """
    Parse all files in files dict.

    Parameters
    ----------
    output
        Filepath or handle to dump output to.
    out_format
        Format to dump as.
    loglevel
        Logging level.
    testing
        Whether used for test suite (disable processing fragile properties).
    **files
        Dictionary of {parser needed: Sequence of paths to parse}.
    """
    file_dumper = get_dumpers(out_format)

    data = {}
    for typ, paths in files.items():
        parser = ALL_PARSERS[typ]
        for path in paths:
            data[str(path)] = parse_single(path, parser, out_format, loglevel=loglevel, testing=testing)

    if not always_dict and len(data) == 1:
        data = data.popitem()[1]

    if output is None:
        file_dumper(data, sys.stdout)
    elif isinstance(output, io.TextIOBase):
        file_dumper(data, output)
    else:
        output = Path(output)
        with output.open("a+", encoding="utf-8") as out_file:
            file_dumper(data, out_file)


def run(args: argparse.Namespace) -> None:
    """Runner for main program.

    Parameters
    ----------
    args
        Run arguments.
    """
    dict_args = extract_parsables(args)

    parse_all(output=args.output,
              loglevel=getattr(logging, args.log.upper()),
              testing=args.testing,
              out_format=args.out_format,
              always_dict=not args.single_file,
              **dict_args)


def main() -> None:
    """Run the main program from command line."""
    args = parse_args()
    run(args)


if __name__ == "__main__":
    main()
