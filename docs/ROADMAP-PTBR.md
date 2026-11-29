# Roadmap: Pokémon FireRed 3DS em português (PT-BR)

Guia de trabalho da tradução PT-BR deste fork, adaptado do padrão consolidado no Pokémon Emerald 3DS PT-BR.

Fluxo de compilação local: `python tools/bootstrap.py --make --port-lang pt_br -j8` (ver [PORTUGUESE.md](PORTUGUESE.md)).

## Princípios

1. **Zero dados de ROM no repositório.** Textos traduzidos vivem em catálogos locais originais (`tools/locales/pt_br/`). Gráficos, sons e fontes saem sempre da ROM do jogador localmente.
2. **Nomenclatura oficial PT-BR.** Segue [`tools/locales/pt_br/GLOSSARIO.md`](../tools/locales/pt_br/GLOSSARIO.md) (mesma base do Emerald: `BOLSA`, `PS`, `POKé BOLA`, `PLANTA`, `AÇO`, `TERRESTRE`, etc.).
3. **Fallback seguro para o inglês.** O projeto precisa compilar e rodar perfeitamente com `--check` e `--make --port-lang pt_br` em qualquer estágio da tradução.
4. **Incluir recursos extras do port.** Traduzir também os textos da Mega Evolução, divisão Físico/Especial, equipes renovadas e encontros visíveis. (Fica planejado como melhoria futura opcional um seletor para ocultar ou desativar esses extras.)
5. **Save compatível.** `GAME_LANGUAGE` permanece `LANGUAGE_ENGLISH`; o idioma vem de `PORT_LANG=pt_br`.

## Fases

- [x] **Fase 0 — Governança e Base:** Fork clonado, `.gitignore` protegido (`/ROMS/`, `/dist_3ds/`), build baseline validado (`firered3ds.3dsx`), Notion estruturado e Glossário inicial definido.
- [x] **Fase 1 — Infraestrutura PT-BR e Fontes (`feat/pt-br-infra`):**
  - [x] Patches `0031`..`0036` (acentos `ÃÕãõ`, batalha, categoria, tipos até 9 bytes, Pokédex métrica, apelido).
  - [x] `3ds_locale.h` e `3ds_locale_text.h` com suporte a UTF-8 -> código Gen 3.
  - [x] `fr_ptbr_assets.c` e hooks em `3ds_assets.c` para desenhar `Ã`, `Õ`, `ã`, `õ` em tempo de carregamento nas fontes `.hwlatfont` e `.fwlatfont`.
  - [x] `PORT_LANG=pt_br` integrado no `3ds_port/Makefile` e `tools/bootstrap.py`.
  - [x] `tools/localize_portuguese.py` adaptado para `pokefirered` (charmap + larguras em `src/text.c`).
- [x] **Fase 2 — Interface Nativa 3DS em PT-BR:**
  - [x] `3ds_data.c` (erros de pacote/ROM em português ASCII).
  - [x] `fr_extras.c` (MELHORIAS e TRAPAÇAS completas, incluindo Mega Kit e extras).
  - [x] `fr_bottom_ui.c` (menus inferiores, Pokédex métrica, resumo com `TERRESTRE`, cartão, PC, batalha e teclado).
- [ ] **Fase 3 — Catálogos Principais de Jogo e Extras:**
  - [x] `src/battle_main.c.txt` (18 tipos), `src/data/text/nature_names.h.txt` (25 naturezas), `src/battle_mega.c.txt` (Mega Evolução) e núcleo de `src/strings.c.txt` / `src/battle_message.c.txt`.
  - [ ] Golpes, habilidades, itens, descrições e entradas da Pokédex (aproveitando base compartilhada do Emerald quando aplicável).
- [ ] **Fase 4 — Diálogos de Kanto/Sevii, Builder/Receita e Validação em 3DS Real:**
  - [ ] Tradução de `data/text/*.inc` e `data/maps/*/scripts.inc`.
  - [ ] Teste do builder (`firered3ds.pak` + ROM Rev 1 USA) e validação completa no Nintendo 3DS.
