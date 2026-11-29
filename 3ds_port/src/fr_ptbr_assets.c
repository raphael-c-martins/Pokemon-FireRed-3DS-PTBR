/*
 * Runtime PT-BR glyph synthesizer for FireRed Latin fonts.
 *
 * The cartridge Latin fonts lack Ã, Õ, ã and õ (assigned to 0x2F..0x32 by
 * patch 0031). Whenever 3ds_assets.c loads latin_small.hwlatfont (8x16,
 * 0x20 bytes/glyph) or latin_normal/male/female.fwlatfont (16x16,
 * 0x40 bytes/glyph), Port_TransformAsset composes each missing glyph in memory
 * by copying the base vowel (A, O, a, o) and overlaying the tilde rows of
 * Ñ / ñ (rows inked in Ñ/ñ and blank in N/n), keeping both game and
 * bottom-screen text crisp with zero redistributed font bytes.
 */
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

#include "3ds_assets.h"

#ifdef PORT_BRIDGE
#include "constants/global.h"
#include "characters.h"
_Static_assert(CHAR_A_TILDE == 0x2F && CHAR_O_TILDE == 0x30
            && CHAR_a_TILDE == 0x31 && CHAR_o_TILDE == 0x32,
               "PT-BR tilde codes must match patch 0031");
_Static_assert(CHAR_N_TILDE == 0x14 && CHAR_n_TILDE == 0x29
            && CHAR_A == 0xBB && CHAR_N == 0xC8 && CHAR_O == 0xC9
            && CHAR_a == 0xD5 && CHAR_n == 0xE2 && CHAR_o == 0xE3
            && CHAR_z == 0xEE,
               "Latin character codes changed");
#else
#define CHAR_N_TILDE 0x14
#define CHAR_n_TILDE 0x29
#define CHAR_A_TILDE 0x2F
#define CHAR_O_TILDE 0x30
#define CHAR_a_TILDE 0x31
#define CHAR_o_TILDE 0x32
#define CHAR_A       0xBB
#define CHAR_N       0xC8
#define CHAR_O       0xC9
#define CHAR_a       0xD5
#define CHAR_n       0xE2
#define CHAR_o       0xE3
#define CHAR_z       0xEE
#endif

static unsigned char *GlyphByte(unsigned char *glyph, int gw, int x, int y)
{
    if (gw == 8)
        return glyph + (y / 8) * 16 + (y % 8) * 2 + (x < 4);
    return glyph + ((y / 8) * 2 + x / 8) * 16 + (y % 8) * 2 + ((x % 8) < 4);
}

static uint8_t GlyphPixel(const unsigned char *glyph, int gw, int x, int y)
{
    return (uint8_t)((*GlyphByte((unsigned char *)glyph, gw, x, y) >> (6 - 2 * (x % 4))) & 3u);
}

static void SetGlyphPixel(unsigned char *glyph, int gw, int x, int y, uint8_t value)
{
    unsigned char *byte = GlyphByte(glyph, gw, x, y);
    int shift = 6 - 2 * (x % 4);

    *byte = (unsigned char)((*byte & ~(3u << shift)) | ((value & 3u) << shift));
}

static bool GlyphRowInked(const unsigned char *glyph, int gw, int y)
{
    for (int x = 0; x < gw; x++)
    {
        uint8_t value = GlyphPixel(glyph, gw, x, y);

        if (value == 1 || value == 2)
            return true;
    }
    return false;
}

static void ComposeTildeLetters(unsigned char *font, unsigned size, int gw, int glyphBytes, int shiftUpper, int shiftLower)
{
    static const struct {
        uint8_t slot, letter, tilde, plain;
        bool upper;
    } sLetters[] = {
        { CHAR_A_TILDE, CHAR_A, CHAR_N_TILDE, CHAR_N, true },
        { CHAR_O_TILDE, CHAR_O, CHAR_N_TILDE, CHAR_N, true },
        { CHAR_a_TILDE, CHAR_a, CHAR_n_TILDE, CHAR_n, false },
        { CHAR_o_TILDE, CHAR_o, CHAR_n_TILDE, CHAR_n, false },
    };

    if (size < (unsigned)(CHAR_z + 1) * (unsigned)glyphBytes)
        return;

    for (unsigned i = 0; i < sizeof(sLetters) / sizeof(sLetters[0]); i++)
    {
        unsigned char *glyph = font + sLetters[i].slot * glyphBytes;
        const unsigned char *tilde = font + sLetters[i].tilde * glyphBytes;
        const unsigned char *plain = font + sLetters[i].plain * glyphBytes;
        int shift = sLetters[i].upper ? shiftUpper : shiftLower;

        memcpy(glyph, font + sLetters[i].letter * glyphBytes, (size_t)glyphBytes);
        for (int y = 0; y < 16; y++)
        {
            if (GlyphRowInked(plain, gw, y) || !GlyphRowInked(tilde, gw, y))
                continue;
            for (int x = 0; x < gw; x++)
            {
                uint8_t value = GlyphPixel(tilde, gw, x, y);

                if ((value == 1 || value == 2) && x + shift >= 0 && x + shift < gw)
                    SetGlyphPixel(glyph, gw, x + shift, y, value);
            }
        }
    }
}

void Port_TransformAsset(const char *path, unsigned char *data, unsigned size)
{
#if !defined(GAME_LANGUAGE) || GAME_LANGUAGE != LANGUAGE_JAPANESE
    if (path == NULL || data == NULL)
        return;
    if (strcmp(path, "graphics/fonts/latin_small.hwlatfont") == 0)
    {
        /* A/O/a/o and Ñ/ñ are all width 5 in latin_small. */
        ComposeTildeLetters(data, size, 8, 0x20, 0, 0);
    }
    else if (strcmp(path, "graphics/fonts/latin_normal.fwlatfont") == 0
          || strcmp(path, "graphics/fonts/latin_male.fwlatfont") == 0
          || strcmp(path, "graphics/fonts/latin_female.fwlatfont") == 0)
    {
        /* A/O/a/o and Ñ/ñ are all width 6 in latin_normal/male/female. */
        ComposeTildeLetters(data, size, 16, 0x40, 0, 0);
    }
#else
    (void)path;
    (void)data;
    (void)size;
#endif
}
