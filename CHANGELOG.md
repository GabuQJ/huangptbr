# Changelog — GTA: Chinatown Wars PT-BR

## v1.1.1 — 2026-12-20

- **Créditos da tradução**: o autor passa a ser creditado pelo nick
  **GabuQJ** no README e dentro do jogo — menção "TRADUÇÃO PT-BR / GabuQJ"
  ao fim dos créditos de abertura e "Tradução PT-BR (fã) / GabuQJ" ao fim
  dos créditos finais. Para caber nos créditos de abertura (tabela no
  limite de espaço), o cargo "DESIGNER DE FASES MULTIJOGADOR SÊNIOR" foi
  encurtado para "DESIGNER MULTIJOGADOR SÊNIOR".
- Patch regenerado e reverificado: 241.074 bytes,
  SHA-1 `59050dc3c1697a45f0175609a6e688916fbad8e4`.
  ROM traduzida resultante: SHA-1 `e20e4e521668a7b49da5140cb37775ab3472b51a`.

## v1.1 — 2026-12-20

- **Fonte de títulos (pricedown) corrigida.** O formato foi decodificado por
  completo e os glifos que faltavam foram criados no traço da fonte:
  Â Ç Ê Ë Ì Î Ï Ñ Ò Õ Ù Û novos; Ã e Í redesenhados (antes desenhavam Ä e Ì).
  Títulos grandes agora mostram NÃO, MISSÃO, PERSEGUIÇÃO e VOCÊ FALHOU
  corretamente — antes saíam NÄO, MISSÄO, PERSEGUIÃO e VOCE.
- Minúsculas na fonte de títulos, que eram slots vazios, agora desenham as
  letras correspondentes em caixa alta (ex.: "Yu Jian" → "YU JIAN").
- Patch regenerado e reverificado: 240.947 bytes,
  SHA-1 `85e9dc802273bba9ca43998a1787ea84f536735e`.
  ROM traduzida resultante: SHA-1 `94968e568727967b7113ef67af23c575487648be`.

## v1.0 — 2026-12-19

- **Tradução completa lançada**: 7.257/7.257 strings do jogo em português
  brasileiro (menus, HUD, tutorial, PDA, e-mails, objetivos e todos os
  diálogos de missão), com QA de placeholders, quebras de linha e charset.
- **Fontes principal e de menus ganharam ã/õ** (o charset original não tinha
  esses caracteres): glifos desenhados reaproveitando slots não usados pelo
  português (ë→ã, ö→õ, Ä→Ã, Ö→Õ), mantendo largura e traço originais.
- 55 tabelas de texto realocadas internamente para caber a tradução
  (52 para o espaço do francês, 3 para o do alemão).
- Validado em emulador (boot, cutscene inicial, tutorial, gameplay, PDA —
  sem estouros de caixa nem travamentos) e no aparelho do autor.
