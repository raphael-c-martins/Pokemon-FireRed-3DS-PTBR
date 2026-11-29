#!/usr/bin/env python3
"""Stage the Brazilian Portuguese texts of the game into a bootstrapped tree.

    python tools/localize_portuguese.py --tree build/upstream            # stage
    python tools/localize_portuguese.py --tree build/upstream --check    # validate only
    python tools/localize_portuguese.py --tree build/upstream --status   # what is translated
    python tools/localize_portuguese.py --tree build/upstream --show data/text/save.inc
                                                   # each text's hash, width and English

The catalogs in tools/locales/pt_br/ mirror the source tree: the texts of
data/text/save.inc are in tools/locales/pt_br/data/text/save.inc.txt.
An entry names a label of that file, the hash of its English text and the
Portuguese text, written as in the source (\\n, \\l, \\p, {PLAYER}...):

    [gText_ConfirmSave] a1b2c3d4e5
    Deseja salvar o jogo?$

The text is the entry's lines joined as they are; a blank line ends it. The
English text is never copied here: the hash says which one was translated,
and staging stops when the source no longer has it. Labels without an entry
stay in English. Lines are measured in the normal font: a text of a .inc
or .s file (a message box, 27 tiles) may use up to MESSAGE_BOX_WIDTH pixels, a C
string (often a menu sized to its entries) only the width of its English
text. A header may end in width=N to allow N pixels.

Run by tools/bootstrap.py --port-lang pt_br, after the patches (0031 gives
the charmap ã, õ, Ã and Õ) and before the build.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "tools" / "locales" / "pt_br"
MARKER = "PT-BR"

# The message boxes are 27 tiles wide (216 px); keep margin on the right.
MESSAGE_BOX_WIDTH = 208

PLACEHOLDER_WIDTHS = {
    "PLAYER": 42,
    "RIVAL": 42,
    "STR_VAR_1": 72,
    "STR_VAR_2": 72,
    "STR_VAR_3": 72,
    "DYNAMIC": 42,
}

BATTLE_PLACEHOLDER_WIDTHS = [
    ("_WITH_PREFIX", 100),
    ("ABILITY", 72),
    ("MOVE", 72),
    ("ITEM", 72),
    ("_CLASS", 66),
    ("MON1_NAME", 60),
    ("MON2_NAME", 60),
    ("CREATOR_NAME", 60),
    ("_NAME", 42),
    ("BUFF", 60),
    ("PREFIX", 36),
]


def placeholder_width(name: str) -> int:
    if name in PLACEHOLDER_WIDTHS:
        return PLACEHOLDER_WIDTHS[name]
    if name.startswith("B_"):
        for ending, width in BATTLE_PLACEHOLDER_WIDTHS:
            if ending in name:
                return width
    return 0


def text_hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


@dataclass
class Entry:
    label: str
    digest: str
    text: str
    width: int | None
    line: int


def read_catalog(path: Path) -> list[Entry]:
    entries: list[Entry] = []
    current = None
    body: list[str] = []

    def close():
        if current is not None:
            entries.append(Entry(current[0], current[1], "".join(body), current[2], current[3]))

    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if raw.startswith("#"):
            continue
        header = re.match(r"^\[(\w+)\]\s+([0-9a-f]{10})(?:\s+width=(\d+))?\s*$", raw)
        if header:
            close()
            current = (header.group(1), header.group(2), int(header.group(3)) if header.group(3) else None, number)
            body = []
        elif not raw.strip():
            close()
            current = None
        elif current is None:
            raise ValueError("%s:%d: text outside an entry" % (path, number))
        else:
            body.append(raw)
    close()
    return entries


class Charset:
    """The charmap and FireRed normal Latin font widths, to measure each line."""

    def __init__(self, tree: Path):
        self.codes: dict[str, int] = {}
        self.names: set[str] = set()
        self.sizes: dict[str, int] = {}
        for line in (tree / "charmap.txt").read_text(encoding="utf-8").splitlines():
            line = line.split("@")[0].strip()
            m = re.match(r"^'(.+)'\s*=\s*([0-9A-Fa-f]{2})\b", line)
            if m:
                char = m.group(1)
                self.codes.setdefault(char[1:] if char.startswith("\\") else char, int(m.group(2), 16))
                continue
            m = re.match(r"^(\w+)\s*=\s*([0-9A-Fa-f ]+)$", line)
            if m:
                self.names.add(m.group(1))
                self.sizes[m.group(1)] = len(m.group(2).split())
                continue
            m = re.match(r"^(\w+)\s*=", line)
            if m:
                self.names.add(m.group(1))

        text_c = tree / "src" / "text.c"
        fonts_c = tree / "src" / "fonts.c"
        if text_c.exists():
            src = text_c.read_text(encoding="utf-8")
            m = re.search(r"sFontNormalLatinGlyphWidths\[\]\s*=\s*\{(.*?)\};", src, re.S)
        elif fonts_c.exists():
            src = fonts_c.read_text(encoding="utf-8")
            m = re.search(r"gFontNormalLatinGlyphWidths\[\]\s*=\s*\{(.*?)\};", src, re.S)
        else:
            raise FileNotFoundError("Missing src/text.c or src/fonts.c for glyph widths")
        if m is None:
            raise ValueError("Normal Latin glyph widths array not found")
        self.widths = [int(x) for x in re.findall(r"\d+", m.group(1))]

    def lines(self, text: str) -> list[list[str]]:
        """The text as lines (split at \\n, \\l, \\p) of characters and {tokens}."""
        lines, line, i = [], [], 0
        while i < len(text):
            c = text[i]
            if c == "\\" and i + 1 < len(text):
                if text[i + 1] in "nlp":
                    lines.append(line)
                    line = []
                i += 2
                continue
            if c == "{":
                end = text.index("}", i)
                line.append(text[i:end + 1])
                i = end + 1
                continue
            line.append(c)
            i += 1
        lines.append(line)
        return lines

    def check(self, text: str) -> list[str]:
        problems = []
        for line in self.lines(text):
            for item in line:
                if item.startswith("{"):
                    words = item[1:-1].split()
                    if not words or words[0] not in self.names:
                        problems.append("unknown placeholder " + item)
                elif item not in self.codes and item != "$":
                    problems.append("character not in the charmap: %r" % item)
        return problems

    def width(self, line: list[str]) -> int:
        total = 0
        for item in line:
            if item.startswith("{"):
                total += placeholder_width(item[1:-1].split()[0])
            elif item != "$":
                total += self.widths[self.codes[item]]
        return total

    def size(self, text: str) -> int:
        """The bytes the text takes in the game, its terminator aside."""
        total = len(re.findall(r"\\[nlp]", text))
        for line in self.lines(text):
            for item in line:
                if item.startswith("{"):
                    total += sum(self.sizes.get(word, 1) for word in item[1:-1].split())
                elif item != "$":
                    total += 1
        return total

    def widest(self, text: str) -> int:
        return max(self.width(line) for line in self.lines(text))


def placeholders(text: str) -> list[str]:
    return sorted(re.findall(r"\{[^}]*\}", text))


# --- sources ----------------------------------------------------------------

INC_LABEL = re.compile(r"^(\w+)::?(?:\s*@.*)?\s*$")
INC_STRING = re.compile(r'^\s*\.string\s+"(.*)"\s*$')
INC_BRAILLE = re.compile(r'^\s*\.braille\s+"(.*)"\s*$')
C_STRING = re.compile(r"_\(")
C_NAMED = re.compile(r"\bu8\s+(\w+)\[\w*\]\s*=\s*$")
C_DESIGNATED = re.compile(r"\[(\w+)\]\s*=\s*$")
C_FIELD = re.compile(r"\.\w+\s*=\s*$")
C_ENTRY = re.compile(r"\[(\w+)(?:\s*-\s*\w+)?\]\s*=\s*\{")
C_ITEM_ID = re.compile(r"\.itemId\s*=\s*(ITEM_\w+)")

# Fixed-size names: buffer size minus the terminator.
NAME_BYTES = {
    "src/data/text/move_names.h": 12,
    "src/data/pokemon/pokedex_entries.h": 11,
    "src/data/text/trainer_class_names.h": 12,
    "src/data/region_map/region_map_entry_strings.h": 18,
}
NAME_PREFIX_BYTES = {
    "src/data/items.h": ("ITEM_", 13),
    "src/data/text/abilities.h": ("ABILITY_", 12),
    "src/battle_main.c": ("TYPE_", 9),
    "src/battle_mega.c": ("sAbility_", 12),
    "src/data/trainers.h": ("TRAINER_", 11),
}
WIDEST_IN_FILE = {
    "src/move_descriptions.c",
    "src/data/text/move_names.h",
    "src/data/text/abilities.h",
    "src/battle_main.c",
    "src/data/pokemon/pokedex_entries.h",
    "src/data/pokemon/pokedex_text.h",
    "src/data/pokemon/pokedex_text_fr.h",
    "src/data/pokemon/pokedex_text_lg.h",
}
MAX_LINES = {
    "src/data/pokemon/pokedex_text.h": 4,
    "src/data/pokemon/pokedex_text_fr.h": 4,
    "src/data/pokemon/pokedex_text_lg.h": 4,
    "src/move_descriptions.c": 4,
}
# Battle messages: 26 tiles (208 px); Type names: B_WIN_MOVE_TYPE is 64 px wide
# (54 px for TERRESTRE with "TYPE/" cleared to empty in battle_message.c.txt).
FILE_WIDTH = {
    "src/data/items.h": 80,
    "src/battle_message.c": MESSAGE_BOX_WIDTH,
    "src/battle_mega.c": MESSAGE_BOX_WIDTH,
    "src/battle_main.c": 54,
    "src/berry.c": MESSAGE_BOX_WIDTH,
    "src/data/text/quest_log.h": MESSAGE_BOX_WIDTH,
    "src/data/text/teachy_tv.h": MESSAGE_BOX_WIDTH,
    "src/union_room_message.c": MESSAGE_BOX_WIDTH,
    "src/mystery_event_msg.c": MESSAGE_BOX_WIDTH,
    "src/data/region_map/region_map_entry_strings.h": 120,
    "src/data/text/trainer_class_names.h": 84,
}


def is_braille(relative: str) -> bool:
    return relative.replace("\\", "/") == "data/text/braille.inc"


def inc_texts(source: str, braille: bool = False) -> dict[str, tuple[int, int, str]]:
    """label -> (first line, end line, text) of each .string or .braille block."""
    lines = source.split("\n")
    pat = INC_BRAILLE if braille else INC_STRING
    found = {}
    i = 0
    while i < len(lines):
        m = INC_LABEL.match(lines[i])
        if m:
            start = j = i + 1
            parts = []
            active = True
            while j < len(lines):
                stripped = lines[j].strip()
                if stripped.startswith(("#ifdef BUGFIX", ".if REVISION < 1")):
                    active = False
                    j += 1
                    continue
                if stripped.startswith(("#else", ".else")):
                    active = True
                    j += 1
                    continue
                if stripped.startswith(("#endif", ".endif")):
                    active = True
                    j += 1
                    continue
                sm = pat.match(lines[j])
                if sm:
                    if active:
                        parts.append(sm.group(1))
                    j += 1
                    continue
                break
            if parts:
                found[m.group(1)] = (start, j, "".join(parts))
            i = j
            continue
        i += 1
    return found


def inc_lines(text: str, braille: bool = False) -> list[str]:
    """The text as .string or .braille lines, broken after each \\n, \\l and \\p."""
    directive = ".braille" if braille else ".string"
    pieces = re.split(r"(?<=\\[nlp])", text)
    return ['\t%s "%s"' % (directive, piece) for piece in pieces if piece]


def c_label(source: str, start: int) -> str | None:
    """The label of the _( ) at start."""
    before = source[max(0, start - 200):start]
    for pattern in (C_NAMED, C_DESIGNATED):
        m = pattern.search(before)
        if m:
            return m.group(1)
    if C_FIELD.search(before):
        brace = source.rfind("{", 0, start)
        near_entries = list(C_ENTRY.finditer(source, max(0, brace - 100), start))
        if near_entries and brace >= 0 and near_entries[-1].end() - 1 == brace:
            return near_entries[-1].group(1)
        after = source[start:min(len(source), start + 350)]
        end_brace = after.find("}")
        if end_brace >= 0:
            after = after[:end_brace]
        item_m = C_ITEM_ID.search(after)
        if item_m:
            return item_m.group(1)
        entries = list(C_ENTRY.finditer(source, 0, start))
        if entries:
            return entries[-1].group(1)
    return None


FOREIGN = re.compile(r"GAME_LANGUAGE\s*==\s*LANGUAGE_(SPANISH|FRENCH|ITALIAN|GERMAN|JAPANESE)")


def foreign_spans(source: str) -> list[tuple[int, int]]:
    """Spans compiled only by non-English builds (#if GAME_LANGUAGE == ...)."""
    spans, stack, pos = [], [], 0
    for line in source.splitlines(keepends=True):
        word = line.strip().split(None, 1)[0] if line.strip().startswith("#") else ""
        foreign = (
            word in ("#if", "#elif")
            and FOREIGN.search(line) is not None
            and "CTR_LANG_PT_BR" not in line
            and "!" not in line
        )
        if word in ("#if", "#ifdef", "#ifndef"):
            stack.append(pos + len(line) if foreign else None)
        elif word in ("#else", "#elif", "#endif") and stack:
            if stack[-1] is not None:
                spans.append((stack[-1], pos))
            if word == "#endif":
                stack.pop()
            else:
                stack[-1] = pos + len(line) if foreign else None
        pos += len(line)
    return spans


def is_script(relative: str) -> bool:
    return relative.endswith((".inc", ".s"))


def c_texts(source: str) -> dict[str, tuple[int, int, str]]:
    """label -> (start, end, text) of each _("...") with a label."""
    found = {}
    skip = foreign_spans(source)
    for m in C_STRING.finditer(source):
        if any(a <= m.start() < b for a, b in skip):
            continue
        label = c_label(source, m.start())
        if label is None or label in found:
            continue
        i = m.end()
        parts = []
        while True:
            while i < len(source) and source[i] in " \t\r\n":
                i += 1
            if i >= len(source) or source[i] != '"':
                break
            j = i + 1
            while j < len(source) and source[j] != '"':
                j += 2 if source[j] == "\\" else 1
            parts.append(source[i + 1:j])
            i = j + 1
        if parts and i < len(source) and source[i] == ")":
            found[label] = (m.end(), i, "".join(parts))
    return found


@dataclass
class Result:
    path: str
    entries: int
    applied: int
    problems: list[str]


def localize(tree: Path, relative: str, charset: Charset, write: bool) -> Result:
    catalog = CATALOG / (relative + ".txt")
    entries = read_catalog(catalog)
    path = tree / relative
    source = path.read_text(encoding="utf-8")
    is_inc = is_script(relative)
    braille = is_braille(relative)
    texts = inc_texts(source, braille=braille) if is_inc else c_texts(source)
    problems, edits = [], []
    seen = set()
    prefix, prefix_bytes = NAME_PREFIX_BYTES.get(relative, (None, 0))

    def kind(label: str) -> bool:
        return prefix is not None and label.startswith(prefix)

    file_widest = {}
    if relative in WIDEST_IN_FILE:
        for label, (_, _, text) in texts.items():
            file_widest[kind(label)] = max(file_widest.get(kind(label), 0), charset.widest(text))
    for entry in entries:
        where = "%s:%d [%s]" % (catalog.relative_to(ROOT), entry.line, entry.label)
        if entry.label in seen:
            problems.append(where + ": listed twice")
            continue
        seen.add(entry.label)
        if entry.label not in texts:
            problems.append(where + ": no such text in " + relative)
            continue
        start, end, english = texts[entry.label]
        if text_hash(english) != entry.digest:
            problems.append(where + ": the English text changed (hash %s)" % text_hash(english))
            continue
        local = [where + ": " + p for p in charset.check(entry.text)]
        if is_inc and not entry.text.endswith("$"):
            local.append(where + ": must end in $ like the English text")
        if braille and not re.fullmatch(r"(?:[A-Z0-9 .,]|\\n)+\$", entry.text):
            local.append(where + ": braille text allows only A-Z, 0-9, space, ., , and $")
        if '"' in entry.text:
            local.append(where + ': use “ ” rather than "')
        if placeholders(entry.text) != placeholders(english):
            local.append(
                where + ": placeholders %s, the English text has %s"
                % (placeholders(entry.text), placeholders(english))
            )
        if not local and relative in NAME_BYTES and charset.size(entry.text) > NAME_BYTES[relative]:
            local.append(where + ": %d bytes, at most %d" % (charset.size(entry.text), NAME_BYTES[relative]))
        if not local and kind(entry.label) and charset.size(entry.text) > prefix_bytes:
            local.append(where + ": %d bytes, at most %d" % (charset.size(entry.text), prefix_bytes))
        if not local and relative == "src/data/items.h":
            if entry.label.startswith("ITEM_") and len(charset.lines(entry.text)) > 1:
                local.append(where + ": item name must be 1 line")
            elif entry.label.startswith("gItemDescription_"):
                if len(charset.lines(entry.text)) > 3:
                    local.append(where + ": %d lines, at most 3" % len(charset.lines(entry.text)))
                if "\\p" in entry.text:
                    local.append(where + ": no \\p in an item description")
        if not local and relative in MAX_LINES and len(charset.lines(entry.text)) > MAX_LINES[relative]:
            local.append(where + ": %d lines, at most %d" % (len(charset.lines(entry.text)), MAX_LINES[relative]))
        if not local and relative in MAX_LINES and "\\p" in entry.text:
            local.append(where + ": no \\p in a window of %d lines" % MAX_LINES[relative])
        if not local:
            limit = entry.width or charset.widest(english)
            if is_inc and not entry.width:
                limit = max(limit, MESSAGE_BOX_WIDTH)
            if relative in WIDEST_IN_FILE and not entry.width:
                limit = max(limit, file_widest[kind(entry.label)])
            if relative in FILE_WIDTH and not entry.width:
                if relative == "src/data/items.h" and entry.label.startswith("gItemDescription_"):
                    limit = max(limit, 204)
                else:
                    limit = max(limit, FILE_WIDTH[relative])
            for number, line in enumerate(charset.lines(entry.text), 1):
                if charset.width(line) > limit:
                    local.append(
                        where + ": line %d is %d px wide, at most %d"
                        % (number, charset.width(line), limit)
                    )
        problems += local
        edits.append((start, end, entry.text))
    if write and not problems:
        if is_inc:
            lines = source.split("\n")
            for start, end, text in sorted(edits, reverse=True):
                lines[start:end] = inc_lines(text, braille=braille)
            source = "\n".join(lines)
        else:
            for start, end, text in sorted(edits, reverse=True):
                source = source[:start] + '"' + text + '"' + source[end:]
        path.write_text(source, encoding="utf-8", newline="")
    return Result(relative, len(entries), len(edits), problems)


GENERATED = {"src/data/region_map/region_map_entry_strings.h", "src/data/items.h"}


def present(tree: Path) -> list[str]:
    """The catalogs whose source is in the tree; generated ones wait for make generated."""
    missing = [r for r in catalogs() if r in GENERATED and not (tree / r).exists()]
    for relative in missing:
        print("localize_portuguese: %s not generated yet, left for the build" % relative)
    return [r for r in catalogs() if r not in missing]


def catalogs() -> list[str]:
    return sorted(
        str(p.relative_to(CATALOG).with_suffix("")).replace("\\", "/")
        for p in CATALOG.rglob("*.txt")
        if p.relative_to(CATALOG).parts[0] != "referencia"
    )


def status(tree: Path) -> None:
    done = {}
    for relative in catalogs():
        done[relative] = len(read_catalog(CATALOG / (relative + ".txt")))
    c_sources = {
        "src/strings.c",
        "src/battle_message.c",
        "src/battle_mega.c",
        *[r for r in done if r.endswith((".c", ".h"))],
    }
    sources = (
        sorted(tree.glob("data/text/*.inc"))
        + sorted(tree.glob("data/maps/*/text.inc"))
        + sorted(tree.glob("data/maps/*/scripts.inc"))
        + sorted(tree.glob("data/scripts/*.inc"))
        + [
            tree / "data/event_scripts.s",
            tree / "data/mystery_event_msg.s",
            *[tree / r for r in sorted(c_sources)],
        ]
    )
    total = translated = 0
    seen_paths = set()
    for path in sources:
        if not path.exists() or path in seen_paths:
            continue
        seen_paths.add(path)
        relative = path.relative_to(tree).as_posix()
        source = path.read_text(encoding="utf-8")
        if is_script(relative):
            count = len(inc_texts(source, braille=is_braille(relative)))
        else:
            count = len(c_texts(source))
        total += count
        translated += done.get(relative, 0)
        if done.get(relative):
            print("%5d / %-5d %s" % (done[relative], count, relative))
    print("%5d / %-5d texts across scripts, menus, items, moves and game data" % (translated, total))


def show(tree: Path, relative: str) -> None:
    charset = Charset(tree)
    source = (tree / relative).read_text(encoding="utf-8")
    texts = inc_texts(source, braille=is_braille(relative)) if is_script(relative) else c_texts(source)
    for label, (_, _, text) in texts.items():
        print("[%s] %s  (%d px)\n%s\n" % (label, text_hash(text), charset.widest(text), text))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tree", type=Path, required=True)
    parser.add_argument("--check", action="store_true", help="validate the catalogs, change nothing")
    parser.add_argument("--status", action="store_true", help="count the translated texts")
    parser.add_argument("--show", metavar="SOURCE", help="print the texts of a source, with their hashes")
    args = parser.parse_args()
    tree = args.tree.resolve()
    if args.status:
        status(tree)
        return 0
    if args.show:
        show(tree, args.show)
        return 0
    charset = Charset(tree)
    if "ã" not in charset.codes:
        raise SystemExit("localize_portuguese: the charmap has no ã; apply patch 0031 first")
    results = [localize(tree, relative, charset, write=False) for relative in present(tree)]
    problems = [p for r in results for p in r.problems]
    if problems:
        print("\n".join(problems), file=sys.stderr)
        raise SystemExit("localize_portuguese: %d problem(s), nothing staged" % len(problems))
    if args.check:
        print(
            "localize_portuguese: %d texts in %d files check out"
            % (sum(r.applied for r in results), len(results))
        )
        return 0
    for relative in present(tree):
        localize(tree, relative, charset, write=True)
    (tree / ".firered3ds-locale").write_text(MARKER + "\n", encoding="utf-8")
    print(
        "localize_portuguese: %d texts staged from %d files"
        % (sum(r.applied for r in results), len(results))
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
