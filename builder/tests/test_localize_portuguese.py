"""Validate tools/localize_portuguese.py rules, starter PT-BR catalogs and metric patch logic."""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import localize_portuguese as L  # noqa: E402

CC = shutil.which("cc") or shutil.which("gcc")

TEST_CHARMAP = "\n".join(
    ["' ' = 00", "'Ç' = 04", "'á' = 17", "'ç' = 19", "'é' = 1B", "'ó' = 23", "'ú' = 27",
     "'Ã' = 2F", "'Õ' = 30", "'ã' = 31", "'õ' = 32", "'í' = 6F"]
    + [f"'{chr(ord('A') + i)}' = {0xBB + i:02X}" for i in range(26)]
    + [f"'{chr(ord('a') + i)}' = {0xD5 + i:02X}" for i in range(26)]
    + ["'!' = AB", "'?' = AC", "'.' = AD", "'$' = FF", "'\\n' = FE", "PLAYER = FD 01", ""]
)
TEST_TEXT_C = "static const u8 sFontNormalLatinGlyphWidths[] = {%s};\n" % ", ".join(["6"] * 256)


class LocalizePortugueseTests(unittest.TestCase):
    def _make_tree(self, root: Path):
        tree = root / "tree"
        (tree / "src" / "data" / "text").mkdir(parents=True)
        (tree / "data" / "text").mkdir(parents=True)
        (tree / "charmap.txt").write_text(TEST_CHARMAP, encoding="utf-8")
        (tree / "src" / "text.c").write_text(TEST_TEXT_C, encoding="utf-8")
        (tree / "data" / "text" / "sample.inc").write_text(
            'gText_Hi::\n\t.string "Hello {PLAYER}!$"\n', encoding="utf-8"
        )
        (tree / "src" / "battle_main.c").write_text(
            'const u8 gTypeNames[][TYPE_NAME_LENGTH + 1] = {\n'
            '    [TYPE_GROUND] = _("GROUND"),\n'
            '};\n',
            encoding="utf-8",
        )
        return tree

    def test_validates_and_stages_clean_catalog(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tree = self._make_tree(root)
            cat = root / "catalog"
            (cat / "data" / "text").mkdir(parents=True)
            (cat / "src").mkdir(parents=True)
            hi_hash = L.text_hash("Hello {PLAYER}!$")
            ground_hash = L.text_hash("GROUND")
            (cat / "data" / "text" / "sample.inc.txt").write_text(
                f"[gText_Hi] {hi_hash}\nOlá {{PLAYER}}!$\n", encoding="utf-8"
            )
            (cat / "src" / "battle_main.c.txt").write_text(
                f"[TYPE_GROUND] {ground_hash}\nTERRESTRE\n", encoding="utf-8"
            )
            charset = L.Charset(tree)
            with patch.object(L, "ROOT", root), patch.object(L, "CATALOG", cat):
                r1 = L.localize(tree, "data/text/sample.inc", charset, write=True)
                r2 = L.localize(tree, "src/battle_main.c", charset, write=True)
            self.assertEqual(r1.problems, [])
            self.assertEqual(r2.problems, [])
            self.assertIn("Olá {PLAYER}!$", (tree / "data/text/sample.inc").read_text(encoding="utf-8"))
            self.assertIn('_("TERRESTRE")', (tree / "src/battle_main.c").read_text(encoding="utf-8"))

    def test_rejects_bad_hash_placeholder_and_byte_overflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tree = self._make_tree(root)
            cat = root / "catalog"
            (cat / "data" / "text").mkdir(parents=True)
            (cat / "src").mkdir(parents=True)
            (cat / "data" / "text" / "sample.inc.txt").write_text(
                f"[gText_Hi] {L.text_hash('Hello {PLAYER}!$')}\nOi mundo$\n", encoding="utf-8"
            )
            (cat / "src" / "battle_main.c.txt").write_text(
                f"[TYPE_GROUND] {L.text_hash('GROUND')}\nMUITOGRANDE\n", encoding="utf-8"
            )
            charset = L.Charset(tree)
            with patch.object(L, "ROOT", root), patch.object(L, "CATALOG", cat):
                r1 = L.localize(tree, "data/text/sample.inc", charset, write=False)
                r2 = L.localize(tree, "src/battle_main.c", charset, write=False)
            self.assertTrue(any("placeholders" in p for p in r1.problems))
            self.assertTrue(any("at most 9" in p for p in r2.problems))

    def test_supports_firered_items_conditionals_comments_and_braille(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tree = self._make_tree(root)
            cat = root / "cat"
            (tree / "src" / "data").mkdir(parents=True, exist_ok=True)
            items_src = (
                'const u8 gItemDescription_ITEM_POTION[] = _("Restores HP.");\n'
                'const struct Item gItems[] = {\n'
                '    {\n'
                '        .name = _("POTION"),\n'
                '        .itemId = ITEM_POTION,\n'
                '    },\n'
                '};\n'
            )
            (tree / "src" / "data" / "items.h").write_text(items_src, encoding="utf-8")
            (tree / "data" / "text" / "fame.inc").write_text(
                'Fame_Label:: @ 0x81AD106\n'
                '\t.if REVISION < 1\n'
                '\t.string "Old revision"\n'
                '\t.else\n'
                '\t.string "Select NEXT DATA."\n'
                '\t.endif\n'
                '#ifdef BUGFIX @ comment\n'
                '\t.string "Bugfix branch"\n'
                '#else @ original\n'
                '\t.string "Normal branch"\n'
                '#endif\n',
                encoding="utf-8",
            )
            (tree / "data" / "text" / "braille.inc").write_text(
                'Braille_Text_Up::\n\t.braille "UP$"\n',
                encoding="utf-8",
            )

            items_txt = (
                f"[gItemDescription_ITEM_POTION] {L.text_hash('Restores HP.')}\n"
                "Restaura PS de um\\nPOKéMON.\n\n"
                f"[ITEM_POTION] {L.text_hash('POTION')}\n"
                "POÇÃO\n"
            )
            fame_txt = (
                f"[Fame_Label] {L.text_hash('Select NEXT DATA.Normal branch')}\n"
                "Selecione DADOS.$"
            )
            braille_bad = f"[Braille_Text_Up] {L.text_hash('UP$')}\nCIMAÇÃO$\n"
            braille_ok = f"[Braille_Text_Up] {L.text_hash('UP$')}\nCIMA$\n"

            (cat / "src" / "data").mkdir(parents=True, exist_ok=True)
            (cat / "data" / "text").mkdir(parents=True, exist_ok=True)
            (cat / "src" / "data" / "items.h.txt").write_text(items_txt, encoding="utf-8")
            (cat / "data" / "text" / "fame.inc.txt").write_text(fame_txt, encoding="utf-8")
            (cat / "data" / "text" / "braille.inc.txt").write_text(braille_bad, encoding="utf-8")

            charset = L.Charset(tree)
            with patch.object(L, "ROOT", root), patch.object(L, "CATALOG", cat):
                res_items = L.localize(tree, "src/data/items.h", charset, write=True)
                res_fame = L.localize(tree, "data/text/fame.inc", charset, write=True)
                res_bad_braille = L.localize(tree, "data/text/braille.inc", charset, write=False)
                (cat / "data" / "text" / "braille.inc.txt").write_text(braille_ok, encoding="utf-8")
                res_ok_braille = L.localize(tree, "data/text/braille.inc", charset, write=True)

            self.assertEqual(res_items.problems, [])
            self.assertEqual(res_fame.problems, [])
            self.assertTrue(res_bad_braille.problems)
            self.assertEqual(res_ok_braille.problems, [])
            self.assertIn('.name = _("POÇÃO")', (tree / "src" / "data" / "items.h").read_text(encoding="utf-8"))
            self.assertNotIn("#endif", (tree / "data" / "text" / "fame.inc").read_text(encoding="utf-8"))
            self.assertIn('.braille "CIMA$"', (tree / "data" / "text" / "braille.inc").read_text(encoding="utf-8"))

    def test_starter_catalog_matches_bootstrapped_tree_if_present(self):
        tree = ROOT / "build" / "upstream"
        if not (tree / "charmap.txt").exists():
            self.skipTest("bootstrapped build/upstream tree not present")
        target = tree
        tmp_ctx = None
        if (tree / ".firered3ds-locale").exists() and (tree / ".git").exists():
            # After a PT-BR build, files in build/upstream are already localized in-place;
            # validate against the committed patched English HEAD inside build/upstream.
            tmp_ctx = tempfile.TemporaryDirectory()
            target = Path(tmp_ctx.name)
            for rel in ["charmap.txt", "src/text.c", *L.present(tree)]:
                dest = target / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                data = subprocess.check_output(["git", "-C", str(tree), "show", f"HEAD:{rel}"])
                dest.write_bytes(data)
        try:
            charset = L.Charset(target)
            self.assertIn("ã", charset.codes)
            results = [L.localize(target, rel, charset, write=False) for rel in L.present(target)]
            problems = [p for r in results for p in r.problems]
            self.assertEqual(problems, [])
            self.assertGreaterEqual(sum(r.applied for r in results), 160)
        finally:
            if tmp_ctx is not None:
                tmp_ctx.cleanup()


@unittest.skipUnless(CC, "requires a host C compiler")
class FireRedMetricPatchTests(unittest.TestCase):
    def test_0035_pokedex_metric_patch_formats_ptbr_height_and_weight(self):
        patch_text = (ROOT / "patches/pokefirered/0035-portuguese-pokedex-metric-units.patch").read_text(
            encoding="utf-8"
        )
        added = "\n".join(line[1:] for line in patch_text.splitlines() if line.startswith("+") and not line.startswith("+++"))
        height_match = re.search(
            r"#if CTR_LANG_PT_BR\n(.*?)#else\n(.*?)#endif",
            added,
            re.S,
        )
        self.assertIsNotNone(height_match)
        bodies = re.findall(r"#if CTR_LANG_PT_BR\n(.*?)#else", added, re.S)
        self.assertEqual(len(bodies), 2)

        c_src = """
#include <stdio.h>
#include <stdint.h>
#include <string.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint8_t bool8;
#define TRUE 1
#define FALSE 0
#define CTR_LANG_PT_BR 1
#define FLAG_GET_CAUGHT 1
#define STR_CONV_MODE_LEFT_ALIGN 0
#define EXT_CTRL_CODE_BEGIN 0xFC
#define EXT_CTRL_CODE_MIN_LETTER_SPACING 0x06
#define CHAR_SPACE ' '
#define CHAR_0 '0'
#define CHAR_COMMA ','
#define CHAR_QUESTION_MARK '?'
#define CHAR_m 'm'
#define CHAR_k 'k'
#define CHAR_g 'g'
#define EOS 0
static int sCaught = 1;
static int DexScreen_GetSetPokedexFlag(u16 s, int f, bool8 b) { (void)s; (void)f; (void)b; return sCaught; }
static u8 *ConvertIntToDecimalStringN(u8 *dest, u32 val, int mode, int digits) {
    (void)mode; (void)digits;
    return dest + sprintf((char *)dest, "%u", (unsigned)val);
}
static void strip_ctrl(const u8 *src, char *out) {
    while (*src != EOS) {
        if (*src == EXT_CTRL_CODE_BEGIN) { src += 3; continue; }
        *out++ = (char)*src++;
    }
    *out = 0;
}
static char out_text[32];
static void format_height(u16 height) {
    u16 species = 1; u8 buffer[32]; u8 i = 0;
    buffer[i++] = EXT_CTRL_CODE_BEGIN; buffer[i++] = EXT_CTRL_CODE_MIN_LETTER_SPACING; buffer[i++] = 5;
    buffer[i++] = CHAR_SPACE;
""" + bodies[0] + """
    buffer[i++] = EOS;
    strip_ctrl(buffer, out_text);
}
static void format_weight(u16 weight) {
    u16 species = 1; u8 buffer[32]; u8 i = 0;
    buffer[i++] = EXT_CTRL_CODE_BEGIN; buffer[i++] = EXT_CTRL_CODE_MIN_LETTER_SPACING; buffer[i++] = 5;
""" + bodies[1] + """
    strip_ctrl(buffer, out_text);
}
int main(void) {
    sCaught = 1;
    format_height(7);   if (strcmp(out_text, "  0,7 m")) return 1;
    format_height(145); if (strcmp(out_text, " 14,5 m")) return 2;
    format_weight(69);  if (strcmp(out_text, "   6,9 kg")) return 3;
    format_weight(9500);if (strcmp(out_text, " 950,0 kg")) return 4;
    sCaught = 0;
    format_height(7);   if (strcmp(out_text, "  ?,? m")) return 5;
    format_weight(69);  if (strcmp(out_text, "????,? kg")) return 6;
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "metric.c").write_text(c_src, encoding="utf-8")
            exe = root / "metric.exe"
            subprocess.run([CC, "-std=c99", "-Wall", "-Wextra", "-Werror", str(root / "metric.c"), "-o", str(exe)], check=True)
            subprocess.run([str(exe)], check=True)


if __name__ == "__main__":
    unittest.main()
