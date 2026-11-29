#ifndef CTR_LOCALE_H
#define CTR_LOCALE_H

/* The platform sources (3ds_data.c) build without the game's include
 * directories: there, pull constants/global.h by path. */
#if defined(__has_include) && !__has_include("constants/global.h")
#include "../../include/constants/global.h"
#else
#include "constants/global.h"
#endif

/* Native UI literals are converted from UTF-8 into the game font encoding.
 * The port's own interface follows the game's language, or Brazilian
 * Portuguese over the English game when built with PORT_LANG=pt_br
 * (CTR_LANG_PT_BR); the game's own texts stay those of its ROM unless
 * localized by tools/localize_portuguese.py. */
#if CTR_LANG_PT_BR
#define CTR_TEXT(english, spanish) (english)
#define CTR_TEXT_PT(english, portuguese) (portuguese)
#define CTR_TEXT3(english, spanish, portuguese) (portuguese)
#elif GAME_LANGUAGE == LANGUAGE_SPANISH
#define CTR_TEXT(english, spanish) (spanish)
#define CTR_TEXT_PT(english, portuguese) (english)
#define CTR_TEXT3(english, spanish, portuguese) (spanish)
#else
#define CTR_TEXT(english, spanish) (english)
#define CTR_TEXT_PT(english, portuguese) (english)
#define CTR_TEXT3(english, spanish, portuguese) (english)
#endif

#endif
