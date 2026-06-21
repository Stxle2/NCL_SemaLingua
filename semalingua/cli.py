from __future__ import annotations

import argparse

from semalingua.codec import Codec


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="semalingua")
    parser.add_argument(
        "--registers",
        default=None,
        help="Path to SemaLingua registers dir (default: env SEMALINGUA_REGISTERS "
        "or sibling ../SemaLingua/registers)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    enc = sub.add_parser("encode", help="meaning -> atoms")
    enc.add_argument("text")
    enc.add_argument("--form", choices=["glyph", "code"], default="glyph")

    dec = sub.add_parser("decode", help="atoms -> meaning")
    dec.add_argument("text")

    sub.add_parser("legend", help="print the loaded register vocabulary")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    codec = Codec(registers_path=args.registers)

    if args.command == "encode":
        print(codec.encode(args.text, form=args.form))
        return 0
    if args.command == "decode":
        print(codec.decode(args.text))
        return 0
    if args.command == "legend":
        print(codec.legend())
        return 0

    parser.error("Unsupported command")
    return 2
