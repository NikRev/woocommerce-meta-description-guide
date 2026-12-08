"""Check the meta description in a saved, UTF-8 HTML page."""

import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
import sys


WHITE_SPACE = re.compile(
    r"[\u0009-\u000D\u0020\u0085\u00A0\u1680"
    r"\u2000-\u200A\u2028\u2029\u202F\u205F\u3000]+"
)


class HeadParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.inside_head = False
        self.template_depth = 0
        self.descriptions: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "template":
            self.template_depth += 1
        if self.template_depth:
            return
        if tag == "head":
            self.inside_head = True
        if tag == "body":
            self.inside_head = False
        if self.inside_head and tag == "meta":
            values = {}
            for name, value in attrs:
                values.setdefault(name, value)
            if (values.get("name") or "").strip().casefold() == "description":
                self.descriptions.append(values.get("content") or "")

    def handle_endtag(self, tag):
        if self.template_depth:
            if tag == "template":
                self.template_depth -= 1
            return
        if tag == "head":
            self.inside_head = False


def check_description(html: str, limit: int) -> str:
    parser = HeadParser()
    parser.feed(html)
    parser.close()
    if len(parser.descriptions) != 1:
        raise ValueError(
            f"Ожидался один meta description, найдено {len(parser.descriptions)}."
        )
    description = WHITE_SPACE.sub(" ", parser.descriptions[0]).strip(" ")
    length = len(description)
    if not length:
        raise ValueError("Поле content пустое.")
    if length > limit:
        raise ValueError(f"Использовано {length} из {limit} символов. Описание длиннее лимита.")
    return f"Использовано {length} из {limit} символов."


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("html", type=Path)
    cli.add_argument("--limit", type=int, default=160)
    args = cli.parse_args()
    if args.limit < 1:
        cli.error("--limit должен быть положительным числом")
    try:
        report = check_description(
            args.html.read_text(encoding="utf-8-sig"), args.limit
        )
    except (OSError, UnicodeError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
