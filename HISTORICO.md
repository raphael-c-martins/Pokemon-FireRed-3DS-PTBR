# Histórico Técnico — Pokémon FireRed 3DS (PT-BR)

> [!CAUTION]
> **DIRETRIZ DE PRESERVAÇÃO DE DADOS:** Em qualquer manutenção, atualização ou teste neste repositório, **NUNCA apague logs persistentes em `/logs/` nem apague ou sobrescreva arquivos de save (`*.sav`) do jogador**. Testes automatizados devem utilizar apenas diretórios e bancos temporários, e jamais redistribuir a pasta local `/ROMS/` ou dados extraídos da ROM original.

## Linha do Tempo

### [29/11/2026] — Infraestrutura PT-BR, Sincronização Upstream v0.6.0 e Interface Inferior (Fases 1 e 2)
- **Integração com `upstream/main` (`v0.6.0` — `257e799`):** Merge limpo mantendo todo o suporte multilíngue recém-introduzido no port oficial (`port_lang_table.h`, `port_rom.h`, `LANG_OVERLAY` e correções de áudio em `3ds_audio.c`), preservando a compatibilidade com builds em inglês e espanhol.
- **Patches do núcleo `pokefirered` (`patches/pokefirered/` `0031`..`0036`):**
  - `0031`: Mapeamento das letras com til (`Ã=0x2F`, `Õ=0x30`, `ã=0x31`, `õ=0x32`) no charmap e cabeçalho `characters.h`.
  - `0032`: Ordem de palavras em PT-BR para mensagens de batalha (selvagem/inimigo e variação intensa de atributos).
  - `0033`: Ordem da categoria na Pokédex (`"Pokémon ..."`).
  - `0034`: Aumento de `TYPE_NAME_LENGTH` para `9` bytes em PT-BR (suportando `TERRESTRE`, `LUTADOR`, `PSÍQUICO`, `FANTASMA`) com cópia segura no buffer de batalha.
  - `0035`: Conversão da Pokédex para o sistema métrico (`m` e `kg` com vírgula decimal).
  - `0036`: Ordem do título na tela de apelidos (`"Apelido de <espécie>?"`).
- **Motor 3DS e Fontes (`3ds_port/`):**
  - Criação de `3ds_locale.h` (`CTR_TEXT_PT`, `CTR_TEXT3`), `3ds_locale_text.h` (`CtrLocale_ToGame` convertendo UTF-8 para código Gen 3) e `fr_ptbr_assets.c` (síntese em tempo de carregamento de `Ã`, `Õ`, `ã`, `õ` diretamente nas fontes `.hwlatfont` e `.fwlatfont` da ROM do jogador via `Port_TransformAsset`).
  - Adaptação completa da tela inferior (`fr_bottom_ui.c`), menu de extras/trapaças (`fr_extras.c`) — incluindo Mega Evolução, divisão Físico/Especial, encontros visíveis e equipes renovadas — e mensagens de diagnóstico em `3ds_data.c`.
- **Pipeline de Localização, Testes e CI:**
  - Criação do script `tools/localize_portuguese.py` adaptado ao charmap e larguras em pixel do `pokefirered` (`src/text.c`), integrado ao `tools/bootstrap.py --port-lang pt_br`.
  - Primeiros catálogos validados em `tools/locales/pt_br/` (tipos, naturezas, núcleo de menus/sistema, núcleo de batalha e Mega Evolução — 166 textos validados sem violação de largura ou hash).
  - Suíte unitária adicionada em `builder/tests/` (`test_locale_text.py`, `test_ptbr_font_tilde.py`, `test_localize_portuguese.py`) e workflow `.github/workflows/ci.yml` com execução de testes e varredura de segredos (`gitleaks`).

### [16/11/2026] — Fase 0: Inicialização do Fork PT-BR e Governança
- Fork `raphael-c-martins/Pokemon-FireRed-3DS-PTBR` criado a partir de `NachoGonzalez2001/Pokemon-FireRed-3DS`.
- Reforço no `.gitignore` para isolar `/ROMS/`, `/dist_3ds/`, `/logs/`, `/TEMPORARIO/`, saves (`*.sav`) e ROMs (`*.gba`).
- Levantamento arquitetural e definição do glossário inicial PT-BR alinhado ao projeto Pokémon Emerald 3DS PT-BR.
