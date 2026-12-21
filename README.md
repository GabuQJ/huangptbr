# HuangPTBR — GTA: Chinatown Wars (Nintendo DS) em português brasileiro

Tradução de fã, completa, de **Grand Theft Auto: Chinatown Wars** (Nintendo DS)
para o português brasileiro, distribuída como patch xdelta.

**Transparência:** este projeto foi feito com assistência de inteligência
artificial — na engenharia reversa dos formatos, na tradução dos textos e na
validação em emulador — conduzido e revisado por **GabuQJ** em cada etapa.
Detalhes na seção [Créditos](#créditos).

> ⚠️ **Este repositório NÃO contém o jogo.** Ele contém apenas o patch de
> tradução, os textos traduzidos e as ferramentas usadas. Você precisa da sua
> própria ROM do jogo para aplicar. Este é um projeto de fã, sem qualquer
> afiliação com a Rockstar Games, a Take-Two Interactive ou a Nintendo.
> Grand Theft Auto é marca de seus respectivos donos.

![Diálogo da cutscene inicial em português](screenshots/01-dialogo-cutscene.png)

| Gameplay / HUD | PDA |
|---|---|
| ![HUD em português](screenshots/02-hud-gameplay.png) | ![PDA em português](screenshots/03-pda-resumo.png) |

## O que foi traduzido

- **7.257 strings — 100% dos textos do jogo**: menus, HUD, tutorial, PDA,
  e-mails, objetivos e todos os diálogos de missão.
- **Fontes corrigidas para o português**: as três fontes do jogo ganharam os
  caracteres que faltavam. O charset original não tinha **ã** nem **õ**;
  os glifos foram desenhados no traço de cada fonte (incluindo a fonte grande
  de títulos, onde NÃO/MISSÃO/PERSEGUIÇÃO agora desenham corretamente).

  ![Fonte de títulos: antes e depois](screenshots/04-fonte-titulos-antes-depois.png)

- Tom fiel ao original: humor seco e palavrões mantidos, sem censura.
  Nomes de pessoas, lugares, veículos, rádios e gangues foram mantidos
  como no original.
- Créditos da tradução dentro do jogo: menção a **GabuQJ** ao fim dos
  créditos de abertura e dos créditos finais.

  ![Créditos de abertura com a menção à tradução](screenshots/05-creditos-abertura.png)

## Download

Baixe o patch em [`patch/ctw-ptbr-completo.xdelta`](patch/ctw-ptbr-completo.xdelta)
ou o pacote pronto na aba **Releases** deste repositório.

## ROM necessária

O patch foi feito para esta ROM exata:

| | |
|---|---|
| Jogo | Grand Theft Auto: Chinatown Wars |
| Região / código | USA — `YGXE`, revisão 0 |
| Tamanho | 134.217.728 bytes (128 MB) |
| SHA-1 | `c490e1e9aabd09aad89f1eb836f4327dd74f9fd2` |
| CRC32 | `cc50cf7e` |

Se o SHA-1 da sua ROM for diferente, o patch pode recusar a aplicação —
confira se é a versão americana, revisão 0, sem modificações.

Após aplicar, a ROM traduzida tem SHA-1
`e20e4e521668a7b49da5140cb37775ab3472b51a` e o mesmo tamanho da original.
O patch (v1.1.1) tem 241.074 bytes e SHA-1
`59050dc3c1697a45f0175609a6e688916fbad8e4`.

## Como aplicar

### Android (UniPatcher)

1. Instale o **UniPatcher** na Play Store.
2. Abra o app, selecione o patch `ctw-ptbr-completo.xdelta` e depois a sua
   ROM original.
3. Salve o resultado com outro nome (ex.: `CTW-PTBR.nds`), sem sobrescrever
   a ROM original.

### Computador ou Termux (xdelta3)

```
xdelta3 -d -s rom-original.nds ctw-ptbr-completo.xdelta CTW-PTBR.nds
```

### Navegador

Aplicadores online de xdelta (ex.: Rom Patcher JS) também funcionam —
selecione a ROM e o patch; o processamento acontece no seu aparelho.

## Como jogar

- Emuladores recomendados: **melonDS** (gratuito, mais fiel) ou **DraStic**
  (pago, mais rápido no Android).
- **Deixe o idioma do emulador/firmware em English.** A tradução ocupa o slot
  do inglês: é esse idioma que lê o português. No melonDS:
  Settings → System → Internal firmware settings → Language: English.
  Não é preciso nenhuma BIOS externa — deixe "Use custom BIOS and firmware"
  desligado.

## O que esperar

- O jogo inteiro em português brasileiro, incluindo títulos grandes de missão
  com ã/õ/ç desenhados corretamente.
- Como algumas tabelas traduzidas cresceram, elas ocupam o espaço das tabelas
  em francês (e três, o do alemão). Na prática: selecionar francês ou alemão
  mostra português nessas partes. Alemão e italiano restantes seguem intactos.
- O botão **EXIT** do PDA e a tela legal inicial continuam em inglês
  (são gráficos, não texto).

## Problemas conhecidos

- Algumas strings curtas de HUD ficaram bem mais longas que o inglês e podem,
  em telas específicas ainda não alcançadas em teste, apertar a caixa de texto.
  Se encontrar alguma, um print ajuda a corrigir numa próxima versão.
- A validação em tela cobriu boot, cutscene inicial, tutorial, gameplay,
  PDA e direção livre, sem estouros de caixa nem travamentos; o título de
  missão com ã/õ foi provado pelo desenho real da fonte, mas ainda não foi
  capturado em gameplay.
- Salvar/recarregar completo (concluir missão → salvar → recarregar) ainda
  não foi validado de ponta a ponta; o autosave funciona e nenhum sinal de
  corrupção foi observado.
- Pequenas ambiguidades de tradução podem existir em fragmentos que o jogo
  monta dinamicamente (gênero/ordem presumidos).

## Estrutura do repositório

```
├── patch/          Patch xdelta pronto para aplicar
├── screenshots/    Capturas do jogo traduzido
├── traducao/       Textos traduzidos (TSV), glossário e charset PT-BR
│   ├── main_ptbr.tsv       Tabela principal (1.215 strings)
│   ├── restante_ptbr.tsv   Demais tabelas (6.042 strings)
│   ├── GLOSSARIO.md        Decisões de tom e terminologia
│   └── CHARSET-PTBR.md     Mapa de caracteres com ã/õ
├── tools/          Scripts de extração, fontes e montagem do patch
├── CHANGELOG.md    Histórico de versões
└── LICENSE         Licença dos textos/scripts + aviso sobre o jogo
```

Os TSVs têm colunas `table`/`index`, `english` (original, para referência)
e `ptbr` (tradução). Códigos de controle do jogo aparecem como `<xxxx>` e
quebras de linha como `\n` — preserve-os ao editar.

Os scripts em `tools/` são os usados na produção do patch, publicados como
referência: eles esperam um diretório de trabalho com os arquivos extraídos
da **sua** ROM (defina a variável de ambiente `CTW_BASE` apontando para ele)
e não funcionam sem isso. Nenhum arquivo do jogo original está incluído.

## Como contribuir / reportar erro

Achou um erro de tradução, texto estourando a caixa ou algo estranho?

1. Abra uma **issue** neste repositório.
2. Inclua um print da tela, onde no jogo acontece (missão/tela) e, se souber,
   o texto original em inglês.
3. Sugestões de melhoria de tradução também são bem-vindas — confira antes o
   [glossário](traducao/GLOSSARIO.md) para manter a consistência.

## Créditos

Projeto de **GabuQJ**, que retomou e conduziu cada etapa da tradução —
extração dos textos, decisões de tom e glossário, fontes e testes — com
assistência de inteligência artificial na engenharia reversa dos formatos,
na tradução dos textos e na validação em emulador.

## Histórico

Veja o [CHANGELOG.md](CHANGELOG.md).

## Licença

Os textos traduzidos e os scripts deste repositório estão sob a licença MIT
(veja [LICENSE](LICENSE)). Isso **não** se aplica ao jogo: Grand Theft Auto:
Chinatown Wars e todos os seus arquivos originais pertencem à Rockstar Games /
Take-Two Interactive, e nenhum deles está incluído aqui.
