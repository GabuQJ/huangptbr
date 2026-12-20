# Charset PT-BR — GTA Chinatown Wars (DS)

Atualizado em 2026-12-18. Implementado em `scripts/ctw_wad.py` (`ACCENTS` /
`REV_ACCENTS`, usados por `encode`/`decode`).

## Mapeamento de códigos (texto DS_GXT)

- ASCII normal: maiúsculas, dígitos, espaço, pontuação.
- Minúsculas `a`–`z`: código ASCII − 5 (92–117).
- Acentuadas minúsculas: à145 á146 â147 ä148 æ149 ç150 è151 é152 ê153
  **ã154** ì155 í156 î157 ï158 ñ159 ò160 ó161 ô162 **õ163** ù164 ú165 û166 ü167,
  ß144.
- Acentuadas maiúsculas: À121 Á122 Â123 **Ã124** Æ125 Ç126 È127 É128 Ê129 Ë130
  Ì131 Í132 Î133 Ï134 Ñ135 Ò136 Ó137 Ô138 **Õ139** Ù140 Ú141 Û142 Ü143.
  (Confirmadas renderizando os glifos da `gtafont.bin`.)
- Controles: `0x000A` quebra de linha, `0xFEFE` placeholder numérico,
  `0xFEFF` placeholder de string, `0xFF00`–`0xFF0C` cores/formatação,
  168–197 e `0x8000+` ícones — preservados como `<xxxx>`.

## Slots reaproveitados para o til

O charset original não tinha ã/õ/Ã/Õ. Os glifos de **ë(154), ö(163), Ä(124)
e Ö(139)** foram redesenhados como **ã, õ, Ã, Õ** na `gtafont.bin`
(mesma largura; corpo da letra + til no traço do ñ). Ver
`RELATORIO-FONTE.md` e `comparacao-antes-depois.png`.

Consequências:

- `encode('ã')=154`, `encode('õ')=163`, `encode('Ã')=124`,
  `encode('Õ')=139`; `decode` volta corretamente (roundtrip testado com
  "Não há missão", "Coração", "ÃÕ ãõ").
- ë/ö/Ä/Ö **não são mais codificáveis** e, nos textos dos outros idiomas do
  cartucho, esses códigos agora decodificam/desenham como ã/õ/Ã/Õ.
  Trade-off aceito para um patch PT-BR; registrar nas notas do patch final.
- O redesenho foi aplicado também na `helv_16x16.bin` (decodificada:
  16 linhas, planar topo/base; ver `RELATORIO-FONTE.md` e
  `helv-prova.png`). Patch gtafont+helv: `ctw-fontes-til.xdelta`.
- `pricedown16x16.bin` (títulos) resolvida em 2026-12-20: formato
  2bpp/1bpp por faixa decodificado, glifos Â Ç Ê Ë Ì Î Ï Ñ Ò Õ Ù Û criados,
  Ã/Í redesenhados, minúsculas apontando para as maiúsculas; arquivo
  3834→4068 bytes dentro da capacidade do slot. Ver
  `RELATORIO-PRICEDOWN.md`. Æ continua sem glifo (não usado no PT-BR).
