"""Test the port's UTF-8 adapter and locale macros without the SDK or cartridge data."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CC = shutil.which("cc") or shutil.which("gcc")


@unittest.skipUnless(CC, "requires a host C compiler")
class LocaleTextTests(unittest.TestCase):
    def test_encoding_bounds_and_language_selection(self):
        code = r'''
#include <assert.h>
#include <string.h>
#include "3ds_locale.h"
#include "3ds_locale_text.h"

static void expect(const char *text, const uint8_t *want, size_t size)
{
    uint8_t out[64];
    memset(out, 0x77, sizeof(out));
    assert(CtrLocale_ToGame(out, sizeof(out), text) == size);
    assert(memcmp(out, want, size) == 0);
    assert(out[size] == 0xff);
    assert(out[size + 1] == 0x77);
}

int main(void)
{
    const uint8_t ascii[] = {0xBB, 0xBC, 0xD5, 0xD6, 0xA1, 0xAA, 0x00,
                             0xBA, 0xAE, 0xAD, 0xF0, 0xAB, 0xAC, 0xB4, 0x1B};
    const uint8_t pt_accents[] = {
        0x01, 0x02, 0x03, 0x2F, 0x04, 0x06, 0x07, 0x5A,
        0x0E, 0x0F, 0x30, 0x12,
        0x16, 0x17, 0x68, 0x31, 0x19, 0x1B, 0x1C, 0x6F,
        0x23, 0x24, 0x32, 0x27,
    };
    const uint8_t extra_punct[] = {0x2E, 0x5C, 0x5D, 0x2A, 0x2B, 0xB8, 0x5B, 0x2D, 0xB0, 0xB5, 0xB6};
    const uint8_t spanish[] = {0x6F, 0x23, 0x27, 0x5A, 0x0E, 0x12, 0x52, 0x51, 0x29, 0x14};
    const uint8_t fallback[] = {0xAC};
    uint8_t tiny[4] = {0x77, 0x77, 0x77, 0x77};

    expect("ABab09 /-.:!?'*", ascii, sizeof(ascii));
    expect("ÀÁÂÃÇÉÊÍÓÔÕÚàáâãçéêíóôõú", pt_accents, sizeof(pt_accents));
    expect("+()ºª,%&…♂♀", extra_punct, sizeof(extra_punct));
    expect("íóúÍÓÚ¡¿ñÑ", spanish, sizeof(spanish));
    expect("\xC3", fallback, 1);             /* incomplete code point */
    expect("\xE0\x80\xAF", fallback, 1);     /* overlong slash */
    expect("\xED\xA0\x80", fallback, 1);     /* surrogate */
    expect("\xF4\x90\x80\x80", fallback, 1); /* outside Unicode */
    expect("\xF0\x9F\x98\x80", fallback, 1); /* unsupported full character */
    expect("", fallback, 0);

    assert(CtrLocale_ToGame(NULL, 0, "é") == 0);
    assert(CtrLocale_ToGame(tiny, 1, "é") == 0);
    assert(tiny[0] == 0xff && tiny[1] == 0x77);
    assert(CtrLocale_ToGame(tiny, 3, "Não") == 2);
    assert(tiny[0] == 0xDC - ('h' - 'N') /* N = 0xC8 */ || tiny[0] == 0xC8);
    assert(tiny[1] == 0x31 && tiny[2] == 0xff && tiny[3] == 0x77);
    assert(CtrLocale_ToGame(tiny, 2, "éé") == 1);
    assert(tiny[0] == 0x1B && tiny[1] == 0xff);
    /* Japanese kana mapping preserved */
    assert(CtrLocale_ToGame(tiny, 4, "あン") == 2);
    assert(tiny[0] == 0x01 && tiny[1] == 0x7E && tiny[2] == 0xff);

#if CTR_LANG_PT_BR
    assert(strcmp(CTR_TEXT("EN", "ES"), "EN") == 0);
    assert(strcmp(CTR_TEXT_PT("EN", "PT"), "PT") == 0);
    assert(strcmp(CTR_TEXT3("EN", "ES", "PT"), "PT") == 0);
#elif GAME_LANGUAGE == LANGUAGE_SPANISH
    assert(strcmp(CTR_TEXT("EN", "ES"), "ES") == 0);
    assert(strcmp(CTR_TEXT_PT("EN", "PT"), "EN") == 0);
    assert(strcmp(CTR_TEXT3("EN", "ES", "PT"), "ES") == 0);
#else
    assert(strcmp(CTR_TEXT("EN", "ES"), "EN") == 0);
    assert(strcmp(CTR_TEXT_PT("EN", "PT"), "EN") == 0);
    assert(strcmp(CTR_TEXT3("EN", "ES", "PT"), "EN") == 0);
#endif
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "constants").mkdir()
            (root / "constants" / "global.h").write_text(
                "#define LANGUAGE_JAPANESE 1\n"
                "#define LANGUAGE_ENGLISH 2\n"
                "#define LANGUAGE_SPANISH 7\n",
                encoding="utf-8",
            )
            (root / "test.c").write_text(code, encoding="utf-8")
            exe = root / "locale_test.exe"
            for flags in (
                ["-DGAME_LANGUAGE=LANGUAGE_ENGLISH", "-DCTR_LANG_PT_BR=0"],
                ["-DGAME_LANGUAGE=LANGUAGE_SPANISH", "-DCTR_LANG_PT_BR=0"],
                ["-DGAME_LANGUAGE=LANGUAGE_ENGLISH", "-DCTR_LANG_PT_BR=1"],
            ):
                with self.subTest(flags=flags):
                    subprocess.run(
                        [
                            CC,
                            "-std=c99",
                            "-O2",
                            "-Wall",
                            "-Wextra",
                            "-Werror",
                            "-I" + str(root),
                            "-I" + str(ROOT / "3ds_port" / "include"),
                            *flags,
                            str(root / "test.c"),
                            "-o",
                            str(exe),
                        ],
                        check=True,
                    )
                    subprocess.run([str(exe)], check=True)


if __name__ == "__main__":
    unittest.main()
