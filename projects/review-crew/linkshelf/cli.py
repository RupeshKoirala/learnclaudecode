"""Command line entry point: python3 -m linkshelf.cli --help"""
import argparse

from linkshelf.dedupe import find_duplicates
from linkshelf.exporter import export_bookmarks
from linkshelf.store import Store


def main(argv=None):
    parser = argparse.ArgumentParser(prog="linkshelf")
    parser.add_argument("--db", default="shelf.db")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add")
    add.add_argument("url")
    add.add_argument("title")
    add.add_argument("--tag", action="append", default=[])

    search = sub.add_parser("search")
    search.add_argument("term")

    sub.add_parser("recent")
    sub.add_parser("dupes")

    export = sub.add_parser("export")
    export.add_argument("name")
    export.add_argument("--token", required=True)

    args = parser.parse_args(argv)
    store = Store(args.db)

    if args.command == "add":
        print(store.add(args.url, args.title, args.tag))
    elif args.command == "search":
        for row in store.search(args.term):
            print(*row, sep="\t")
    elif args.command == "recent":
        for row in store.listRecent():
            print(*row, sep="\t")
    elif args.command == "dupes":
        for url in find_duplicates(row[1] for row in store.listRecent(100000)):
            print(url)
    elif args.command == "export":
        print(export_bookmarks(store, args.name, args.token))


if __name__ == "__main__":
    main()
