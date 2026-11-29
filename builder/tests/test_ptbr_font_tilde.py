"""Exercise runtime PT-BR tilde glyph synthesis (fr_ptbr_assets.c) on hwlatfont & fwlatfont."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CC = shutil.which("cc") or shutil.which("gcc")


@unittest.skipUnless(CC, "requires a host C compiler")
class PtbrFontTildeTests(unittest.TestCase):
    def test_synthesizes_hwlatfont_and_fwlatfont_tildes(self):
        harness = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include "3ds_assets.h"

static void set_hw(uint8_t *font, uint8_t code, int x, int y, uint8_t val)
{
    uint8_t *g = font + (size_t)code * 0x20u;
    uint8_t *b = &g[(y / 8) * 16 + (y % 8) * 2 + (x < 4)];
    int shift = 6 - 2 * (x % 4);
    *b = (uint8_t)((*b & ~(3u << shift)) | ((val & 3u) << shift));
}

static uint8_t get_hw(const uint8_t *font, uint8_t code, int x, int y)
{
    const uint8_t *g = font + (size_t)code * 0x20u;
    uint8_t b = g[(y / 8) * 16 + (y % 8) * 2 + (x < 4)];
    return (uint8_t)((b >> (6 - 2 * (x % 4))) & 3u);
}

static void set_fw(uint8_t *font, uint8_t code, int x, int y, uint8_t val)
{
    uint8_t *g = font + (size_t)code * 0x40u;
    uint8_t *b = &g[((y / 8) * 2 + x / 8) * 16 + (y % 8) * 2 + ((x % 8) < 4)];
    int shift = 6 - 2 * (x % 4);
    *b = (uint8_t)((*b & ~(3u << shift)) | ((val & 3u) << shift));
}

static uint8_t get_fw(const uint8_t *font, uint8_t code, int x, int y)
{
    const uint8_t *g = font + (size_t)code * 0x40u;
    uint8_t b = g[((y / 8) * 2 + x / 8) * 16 + (y % 8) * 2 + ((x % 8) < 4)];
    return (uint8_t)((b >> (6 - 2 * (x % 4))) & 3u);
}

static void fill_white_hw(uint8_t *font, uint8_t code)
{
    for (int y = 0; y < 16; y++)
        for (int x = 0; x < 8; x++)
            set_hw(font, code, x, y, 3);
}

static void fill_white_fw(uint8_t *font, uint8_t code)
{
    for (int y = 0; y < 16; y++)
        for (int x = 0; x < 16; x++)
            set_fw(font, code, x, y, 3);
}

int main(void)
{
    static uint8_t hw[512 * 0x20];
    static uint8_t fw[512 * 0x40];
    static uint8_t non_font[512 * 0x20];

    memset(hw, 0, sizeof(hw));
    memset(fw, 0, sizeof(fw));
    memset(non_font, 0xAA, sizeof(non_font));

    /* Half-width small font setup */
    const uint8_t codes_hw[] = {0xBB, 0xC9, 0xC8, 0x14, 0xD5, 0xE3, 0xE2, 0x29};
    for (size_t i = 0; i < sizeof(codes_hw); i++)
        fill_white_hw(hw, codes_hw[i]);
    /* Uppercase body rows 4..11, Ñ tilde at rows 1..2 */
    for (int y = 4; y <= 11; y++) {
        set_hw(hw, 0xBB, 2, y, 1); set_hw(hw, 0xBB, 3, y, 2);
        set_hw(hw, 0xC9, 1, y, 1);
        set_hw(hw, 0xC8, 1, y, 1);
        set_hw(hw, 0x14, 1, y, 1);
    }
    set_hw(hw, 0x14, 1, 1, 1); set_hw(hw, 0x14, 2, 1, 2);
    /* Lowercase body rows 6..11, ñ tilde at rows 3..4 */
    for (int y = 6; y <= 11; y++) {
        set_hw(hw, 0xD5, 2, y, 1);
        set_hw(hw, 0xE3, 3, y, 1);
        set_hw(hw, 0xE2, 1, y, 1);
        set_hw(hw, 0x29, 1, y, 1);
    }
    set_hw(hw, 0x29, 2, 3, 1); set_hw(hw, 0x29, 3, 4, 2);

    Port_TransformAsset("graphics/fonts/latin_small.hwlatfont", hw, sizeof(hw));
    /* Ã (0x2F) gets A's body + Ñ's tilde without overwriting white background */
    assert(get_hw(hw, 0x2F, 2, 4) == 1 && get_hw(hw, 0x2F, 3, 4) == 2);
    assert(get_hw(hw, 0x2F, 1, 1) == 1 && get_hw(hw, 0x2F, 2, 1) == 2);
    assert(get_hw(hw, 0x2F, 4, 1) == 3);
    /* Õ (0x30) gets O's body + Ñ's tilde */
    assert(get_hw(hw, 0x30, 1, 5) == 1 && get_hw(hw, 0x30, 1, 1) == 1);
    /* ã (0x31) & õ (0x32) get a/o bodies + ñ's tilde */
    assert(get_hw(hw, 0x31, 2, 6) == 1 && get_hw(hw, 0x31, 2, 3) == 1 && get_hw(hw, 0x31, 3, 4) == 2);
    assert(get_hw(hw, 0x32, 3, 7) == 1 && get_hw(hw, 0x32, 2, 3) == 1);

    /* Full-width normal/male/female font setup */
    for (size_t i = 0; i < sizeof(codes_hw); i++)
        fill_white_fw(fw, codes_hw[i]);
    for (int y = 3; y <= 11; y++) {
        set_fw(fw, 0xBB, 4, y, 1);
        set_fw(fw, 0xC9, 5, y, 1);
        set_fw(fw, 0xC8, 2, y, 1);
        set_fw(fw, 0x14, 2, y, 1);
    }
    set_fw(fw, 0x14, 1, 0, 1); set_fw(fw, 0x14, 2, 1, 2);
    for (int y = 6; y <= 11; y++) {
        set_fw(fw, 0xD5, 4, y, 1);
        set_fw(fw, 0xE3, 5, y, 1);
        set_fw(fw, 0xE2, 2, y, 1);
        set_fw(fw, 0x29, 2, y, 1);
    }
    set_fw(fw, 0x29, 3, 3, 1); set_fw(fw, 0x29, 4, 4, 2);

    Port_TransformAsset("graphics/fonts/latin_normal.fwlatfont", fw, sizeof(fw));
    assert(get_fw(fw, 0x2F, 4, 4) == 1 && get_fw(fw, 0x2F, 1, 0) == 1 && get_fw(fw, 0x2F, 2, 1) == 2);
    assert(get_fw(fw, 0x30, 5, 5) == 1 && get_fw(fw, 0x30, 1, 0) == 1);
    assert(get_fw(fw, 0x31, 4, 6) == 1 && get_fw(fw, 0x31, 3, 3) == 1 && get_fw(fw, 0x31, 4, 4) == 2);
    assert(get_fw(fw, 0x32, 5, 7) == 1 && get_fw(fw, 0x32, 3, 3) == 1);

    /* Short buffer and non-font asset are ignored safely without OOB writes */
    Port_TransformAsset("graphics/fonts/latin_normal.fwlatfont", fw, 100);
    Port_TransformAsset("graphics/pokemon/bulbasaur/front.4bpp", non_font, sizeof(non_font));
    for (size_t i = 0; i < sizeof(non_font); i++)
        assert(non_font[i] == 0xAA);
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "harness.c").write_text(harness, encoding="utf-8")
            exe = root / "tilde_test.exe"
            subprocess.run(
                [
                    CC,
                    "-std=c99",
                    "-O2",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    "-I" + str(ROOT / "3ds_port" / "include"),
                    str(ROOT / "3ds_port" / "src" / "fr_ptbr_assets.c"),
                    str(root / "harness.c"),
                    "-o",
                    str(exe),
                ],
                check=True,
            )
            subprocess.run([str(exe)], check=True)


if __name__ == "__main__":
    unittest.main()
