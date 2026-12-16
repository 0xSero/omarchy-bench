"""Saved smart-folder definitions used by the folder editor."""

from dataclasses import dataclass
import json
from pathlib import Path
from query import Parser, matches
from indexer import refresh


@dataclass(frozen=True)
class Folder:
    name: str
    expression: str

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("empty folder title")
        Parser(self.expression).parse()

    def matching(self, docs):
        predicate = Parser(self.expression).parse()
        return sorted(k for k, doc in docs.items() if matches(predicate, doc))


def load(path):
    definitions = json.loads(path.read_text())
    if not isinstance(definitions, list):
        raise ValueError("expected folder list")
    folders = {}
    for entry in definitions:
        folder = Folder(**entry)
        if folder.name in folders:
            raise ValueError(f"duplicate folder {folder.name}")
        folders[folder.name] = folder
    return folders


def counts(folder_file, maildir, cache):
    folders = load(folder_file)
    docs = refresh(maildir, cache)
    return {name: len(f.matching(docs)) for name, f in folders.items()}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Count matches for each saved folder")
    for argument in ("folders", "maildir", "cache"):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    print(
        json.dumps(counts(args.folders, args.maildir, args.cache), ensure_ascii=False)
    )
