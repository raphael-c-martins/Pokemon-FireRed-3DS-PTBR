# Pokémon FireRed em português do Brasil

A compilação em português (`--port-lang pt_br`) tem duas camadas, seguindo a arquitetura do Pokémon Emerald 3DS PT-BR:

- **A interface do port**, em português via `CTR_TEXT` / `CTR_TEXT_PT`:
  - tela de baixo (`fr_bottom_ui.c`): abas `OPÇÕES`, `MELHORIAS` e `TRAPAÇAS`, configurações de jogo/3D, mapa (KANTO / ILHAS SEVII), equipe, bolsa, resumo, cartão de treinador, Pokédex (em metros e quilogramas), batalha, Mega Evolução, sistema de armazenamento do PC e teclado de nomes;
  - opções extras e trapaças (`fr_extras.c`), incluindo os recursos exclusivos deste port (Mega Evolução, divisão físico/especial, equipes renovadas de treinadores e selvagens visíveis);
  - mensagens de erro de pacote/ROM no console libctru (`3ds_data.c`).
- **O texto do jogo**, aplicado a partir dos catálogos em `tools/locales/pt_br/` por `tools/localize_portuguese.py`. Use `python tools/localize_portuguese.py --tree build/upstream --status` para acompanhar a cobertura.

O plano de trabalho está em [ROADMAP-PTBR.md](ROADMAP-PTBR.md); os termos oficiais e escolhas estão em [tools/locales/pt_br/GLOSSARIO.md](../tools/locales/pt_br/GLOSSARIO.md).

Os dados gráficos e sonoros continuam sendo gerados localmente a partir da ROM **Pokémon FireRed (USA, Rev 1)** do próprio jogador. Nenhuma ROM ou dado protegido é distribuído no repositório.

## Compilar

Com devkitPro (devkitARM + libctru + citro2d/citro3d), `make`, compilador host e Python configurados:

```sh
python tools/bootstrap.py --make --port-lang pt_br -j8
```

Ou em uma árvore já preparada:

```sh
make -C build/upstream/3ds_port PORT_LANG=pt_br -j8
```

Ao trocar entre `en` e `pt_br`, `tools/bootstrap.py` reinicia a árvore e limpa `3ds_port/build` e `3ds_port/romfs` automaticamente para evitar mistura de objetos compilados.

## Como funciona

- `3ds_port/include/3ds_locale.h` seleciona textos em `CTR_LANG_PT_BR` usando `CTR_TEXT(english, spanish)` e `CTR_TEXT_PT(english, portuguese)`.
- `3ds_port/include/3ds_locale_text.h` converte strings UTF-8 da tela de baixo para o mapa de caracteres da Gen 3 (incluindo acentos portugueses e os códigos `0x2F..0x32` para `Ã`, `Õ`, `ã`, `õ`).
- As fontes de FireRed não possuem `Ã`, `Õ`, `ã`, `õ` originalmente:
  - O patch `0031-portuguese-tilde-letters.patch` reserva `0x2F..0x32` no `charmap.txt` e em `include/characters.h` (as tabelas de largura em `src/text.c` já trazem `5 px` na fonte pequena e `6 px` nas fontes normais nesses índices).
  - Em tempo de execução, ao carregar qualquer fonte latina (`latin_small.hwlatfont` e `latin_normal/male/female.fwlatfont`), `3ds_port/src/fr_ptbr_assets.c` (`Port_TransformAsset`, chamado por `3ds_assets.c`) compõe os quatro glifos diretamente no buffer da fonte usando as linhas de til do `ñ`/`Ñ` sobre `A`, `O`, `a`, `o`.
- Os patches `0032` a `0036` ajustam a ordem gramatical de batalha (`wild`/`foe` após o nome, `subiu muito!` / `caiu muito!`), categoria da Pokédex (`POKéMON` antes), tamanho dos tipos (`TYPE_NAME_LENGTH = 9` para `TERRESTRE` e trava segura em `gBattleTextBuff2`), unidades métricas na Pokédex (`m` e `kg` com vírgula) e título de apelido (`Apelido de <ESPÉCIE>?`).

## Limites de texto

- Células de opções e extras na tela de baixo: idealmente até 17 caracteres nos rótulos e opções.
- Mensagens de erro no console libctru (`3ds_data.c`): ASCII sem acentos, até 40 caracteres por linha.
- Textos do jogo em `tools/locales/pt_br/`: medidos em pixels pela tabela `sFontNormalLatinGlyphWidths` de `src/text.c` (máximo `208 px` por linha em `.inc`/`.s`, ou largura do texto inglês / `width=N` em strings C).
