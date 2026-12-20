#!/usr/bin/env python3
"""Cirurgia na pricedown16x16.bin (fonte de titulos) — 2026-12-20.

Formato decodificado:
- Container igual a helv: header u16 tabelas=2 + u16 glifos=166 (codigos
  32..197); entradas de 4 bytes (largura, formato, offset u16) por tabela;
  indice = codigo - 32; colunas uteis = largura - 1 (largura 1 = vazio).
- Glifo 16 linhas em duas faixas de 8 (tabela 0 = superior, tabela 1 =
  inferior do mesmo glifo). O byte 'formato' de cada tabela diz a
  codificacao da faixa: 2 = 1bpp (1 byte/coluna, LSB = topo da faixa),
  3 = 2bpp (1 u16 LE/coluna, 2 bits por linha, linha 0 nos bits baixos;
  valores 0..3 = transparente/franja/nucleo). Faixas vazias (so zeros)
  sao gravadas em 1bpp mesmo em glifos 2bpp (ex.: virgula, aspas).
- Offset gravado tabela 0 = posicao real + 124; tabela 1: posicao real da
  faixa inferior = gravado - 124 + 166*4. Glifos contiguos apos o header
  de 1332 bytes, preenchendo o arquivo (3834 bytes) exatamente.
- A pricedown original so tinha A-Z, digitos, pontuacao e
  A-grave/A-agudo/A-dierese/E-grave/E-agudo/I-grave/O-agudo/O-circ/U-agudo/
  U-dierese. Faltavam A-circ, C-cedilha, E-circ, I-circ, N-til, O-grave,
  O-til, U-grave, U-circ (+ E/I-dierese, I-grave) e todas as minusculas;
  o slot 124 (A-til no charset PT) desenhava A-dierese e o 132 (I-agudo)
  desenhava I-grave.

Cirurgia (sem realocar o arquivo; slot no WAD tem capacidade 4096):
- Glifos novos maiusculos: reaproveita a faixa inferior da letra base
  (tabela 1 aponta para ela) e anexa so uma faixa superior nova com o
  acento desenhado no traco da fonte (nucleo 3, franja 2), no fim do
  arquivo. C-cedilha ganha tambem faixa inferior nova (cedilha).
- A-til (124) e I-agudo (132): faixa superior redesenhada no lugar.
- Minusculas (a-z e acentuadas): entradas apontam para os glifos
  maiusculos correspondentes (fonte de exibicao em caixa alta; melhor
  desenhar a letra certa em caixa alta do que slot vazio).
- Arquivo cresce de 3834 para <=4096; o tamanho no TOC e atualizado via
  sizes[size_index] exclusivo da pricedown (montar_completo.py).

ROM original nunca e alterada; gera pricedown_ptbr.bin + render
antes/depois. O patch completo e regenerado por montar_completo.py.
"""
import os, sys, struct, glob, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ctw_wad import parse_toc, jenkins24, decode, encode

BASE = os.environ.get('CTW_BASE', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WAD_OFF, TOC_OFF, TOC_SIZE = 5952512, 5928448, 23976
FMT_BYTES = {2: 1, 3: 2}


def parse_font(data):
    nt, ng = struct.unpack_from('<HH', data, 0)
    tables = [[list(struct.unpack_from('<BBH', data, 4 + (t * ng + i) * 4))
               for i in range(ng)] for t in range(nt)]
    return nt, ng, tables


def band_pos(ng, tables, code, band):
    off = tables[band][code - 32][2]
    return off - 124 + (ng * 4 if band else 0)


def glyph_grid(data, ng, tables, code):
    """Grade 16 x cols com valores 0..3."""
    w = tables[0][code - 32][0]
    cols = max(w - 1, 0)
    grid = [[0] * cols for _ in range(16)]
    if not cols:
        return w, grid
    for band in range(2):
        fmt = tables[band][code - 32][1]
        start = band_pos(ng, tables, code, band)
        for cx in range(cols):
            if fmt == 3:
                v = struct.unpack_from('<H', data, start + cx * 2)[0]
                for r in range(8):
                    grid[band * 8 + r][cx] = (v >> (r * 2)) & 3
            else:
                v = data[start + cx]
                for r in range(8):
                    grid[band * 8 + r][cx] = 3 if (v >> r) & 1 else 0
    return w, grid


def band_bytes(grid_rows, fmt):
    """grid_rows: 8 linhas x cols valores 0..3 -> bytes da faixa."""
    cols = len(grid_rows[0]) if grid_rows else 0
    out = bytearray()
    for cx in range(cols):
        if fmt == 3:
            v = 0
            for r in range(8):
                v |= (grid_rows[r][cx] & 3) << (r * 2)
            out += struct.pack('<H', v)
        else:
            v = 0
            for r in range(8):
                v |= (1 if grid_rows[r][cx] else 0) << r
            out.append(v)
    return bytes(out)


# --- carimbos de acento (dx, dy, valor), centro = coluna do eixo da letra --
def stamp_acute(c):    # agudo: sobe para a direita (padrao do A-agudo)
    return [(c + 1, 0, 2), (c + 2, 0, 3), (c + 3, 0, 2),
            (c, 1, 2), (c + 1, 1, 3), (c + 2, 1, 2)]


def stamp_grave(c):    # grave: espelho do agudo (padrao do A-grave)
    return [(c - 3, 0, 2), (c - 2, 0, 3), (c - 1, 0, 2),
            (c - 2, 1, 2), (c - 1, 1, 3), (c, 1, 2)]


def stamp_circ(c):     # circunflexo compacto 2 linhas
    return [(c - 1, 0, 2), (c, 0, 3), (c + 1, 0, 3), (c + 2, 0, 2),
            (c - 2, 1, 2), (c - 1, 1, 3), (c + 2, 1, 3), (c + 3, 1, 2)]


def stamp_til(c):      # til: onda S em 2 linhas
    return [(c, 0, 2), (c + 1, 0, 3), (c + 2, 0, 3), (c + 3, 0, 2),
            (c - 3, 1, 2), (c - 2, 1, 3), (c - 1, 1, 3), (c, 1, 2),
            (c + 3, 1, 2)]


def stamp_dierese(c, spread):
    pts = []
    for d in (-spread, spread):
        pts += [(c + d, 0, 3), (c + d + 1, 0, 3),
                (c + d, 1, 3), (c + d + 1, 1, 2)]
    return pts


def apply_stamp(grid, pts):
    g = [row[:] for row in grid]
    for x, y, v in pts:
        if 0 <= y < 16 and 0 <= x < len(g[y]):
            g[y][x] = max(g[y][x], v)
    return g


def main():
    rom_path = glob.glob(f'{BASE}/rom/*.nds')[0]
    rom = open(rom_path, 'rb').read()
    entries, sizes = parse_toc(rom[TOC_OFF:TOC_OFF + TOC_SIZE])
    offs = sorted({e['offset'] for e in entries})
    e = next(x for x in entries if x['hash'] == jenkins24('pricedown16x16.bin'))
    cap = min(o for o in offs if o > e['offset']) - e['offset']
    orig = rom[WAD_OFF + e['offset']:WAD_OFF + e['offset'] + e['size']]
    print('pricedown entry', e, 'capacidade slot', cap)
    nt, ng, tables = parse_font(orig)
    assert (nt, ng) == (2, 166)
    header = 4 + nt * ng * 4

    # --- verificacao estrutural + roundtrip -------------------------------
    pos = header
    for i in range(ng):
        code = i + 32
        w = tables[0][i][0]
        cols = max(w - 1, 0)
        if w > 1:
            assert band_pos(ng, tables, code, 0) == pos, (code, pos)
            top_sz = cols * FMT_BYTES[tables[0][i][1]]
            assert band_pos(ng, tables, code, 1) == pos + top_sz, code
            pos += top_sz + cols * FMT_BYTES[tables[1][i][1]]
    assert pos == len(orig), (pos, len(orig))
    rebuilt = bytearray(orig)
    for i in range(ng):
        code = i + 32
        if tables[0][i][0] <= 1:
            continue
        w, grid = glyph_grid(orig, ng, tables, code)
        for band in range(2):
            fmt = tables[band][i][1]
            start = band_pos(ng, tables, code, band)
            raw = band_bytes(grid[band * 8:band * 8 + 8], fmt)
            rebuilt[start:start + len(raw)] = raw
    assert bytes(rebuilt) == orig
    print(f'estrutura OK: {ng} glifos contiguos, roundtrip byte-identico, '
          f'{len(orig)} bytes, folga no slot {cap - len(orig)}')

    # --- cirurgia -----------------------------------------------------------
    # centro (eixo) de cada letra base, medido nos glifos existentes
    # novos: codigo -> (letra base, carimbo) ; faixa inferior = a da base
    novos = {
        123: (65, stamp_circ(5)),        # Â
        126: (67, None),                 # Ç (cedilha na faixa inferior)
        129: (69, stamp_circ(3)),        # Ê
        130: (69, stamp_dierese(2, 2)),  # Ë
        131: (73, stamp_grave(3)),       # Ì
        133: (73, stamp_circ(1)),        # Î
        134: (73, stamp_dierese(0, 1)),  # Ï
        135: (78, stamp_til(5)),         # Ñ
        136: (79, stamp_grave(6)),       # Ò
        139: (79, stamp_til(5)),         # Õ
        140: (85, stamp_grave(6)),       # Ù
        142: (85, stamp_circ(4)),        # Û
    }
    # redesenho no lugar (faixa superior existente, mesmo tamanho)
    redesenho = {
        124: stamp_til(5),               # Ã (era Ä)
        132: stamp_acute(1),             # Í (era Ì)
    }

    data = bytearray(orig)
    new_tables = [[row[:] for row in t] for t in tables]
    appended = bytearray()
    log = []

    def top_grid(code):
        return glyph_grid(orig, ng, tables, code)[1]

    # 1) redesenho no lugar: limpa acento antigo (linhas 0-1) e carimba
    for code, pts in redesenho.items():
        base_code = {124: 65, 132: 73}[code]
        grid = top_grid(base_code)  # corpo limpo da letra base
        grid = apply_stamp(grid, pts)
        fmt = tables[0][code - 32][1]
        assert fmt == 3
        start = band_pos(ng, tables, code, 0)
        raw = band_bytes(grid[:8], fmt)
        data[start:start + len(raw)] = raw
        log.append(f'{decode([code])}({code}) faixa superior redesenhada no lugar')

    # 2) glifos novos: faixa superior anexada; inferior reaproveitada
    for code, (base_code, pts) in sorted(novos.items()):
        bw, bgrid = glyph_grid(orig, ng, tables, base_code)
        cols = bw - 1
        grid = apply_stamp(bgrid, pts) if pts else [r[:] for r in bgrid]
        if code == 126:  # Ç: cedilha nas linhas 14-15 da faixa inferior
            grid = apply_stamp(grid, [(4, 13, 2), (5, 14, 3), (6, 14, 2),
                                      (5, 15, 3), (4, 15, 2)])
            # faixa inferior nova tambem
            top_raw = band_bytes(grid[:8], 3)
            bot_raw = band_bytes(grid[8:], 3)
            top_pos = len(orig) + len(appended); appended += top_raw
            bot_pos = len(orig) + len(appended); appended += bot_raw
            new_tables[0][code - 32] = [bw, 3, top_pos + 124]
            new_tables[1][code - 32] = [bw, 3, bot_pos + 124 - ng * 4]
        else:
            top_raw = band_bytes(grid[:8], 3)
            top_pos = len(orig) + len(appended); appended += top_raw
            new_tables[0][code - 32] = [bw, 3, top_pos + 124]
            # inferior: mesma entrada da letra base (largura/formato/offset)
            new_tables[1][code - 32] = tables[1][base_code - 32][:]
        log.append(f'{decode([code])}({code}) novo: largura {bw}, '
                   f'+{len(top_raw)} bytes faixa superior'
                   + (' + faixa inferior' if code == 126 else ' (inferior da base)'))

    # 3) minusculas -> maiusculas correspondentes (sem custo de dados)
    for lo in range(92, 118):            # a-z (92-117) -> A-Z (65-90)
        for t in range(2):
            new_tables[t][lo - 32] = new_tables[t][lo - 27 - 32][:]
    for lo in range(145, 168):           # acentuadas minusculas -> maiusculas
        for t in range(2):
            new_tables[t][lo - 32] = new_tables[t][lo - 24 - 32][:]
    log.append('minusculas a-z e acentuadas apontam para as maiusculas')

    # grava tabelas novas no cabecalho e anexa os dados
    for t in range(nt):
        for i in range(ng):
            struct.pack_into('<BBH', data, 4 + (t * ng + i) * 4, *new_tables[t][i])
    data += appended
    assert len(data) <= cap, (len(data), cap)
    print(f'arquivo: {len(orig)} -> {len(data)} bytes (capacidade {cap})')
    for line in log:
        print(' ', line)

    # --- verificacoes -------------------------------------------------------
    nt2, ng2, tables2 = parse_font(bytes(data))
    # glifos antigos nao alvo: grades identicas
    alvo = set(novos) | set(redesenho) | set(range(92, 118)) | set(range(145, 168))
    for i in range(ng):
        code = i + 32
        if code in alvo or tables[0][i][0] <= 1:
            continue
        assert glyph_grid(bytes(data), ng, tables2, code) == \
            glyph_grid(orig, ng, tables, code), code
    # diff confinado: cabecalho (entradas alteradas) + faixas redesenhadas + anexo
    diff = [i for i in range(len(orig)) if data[i] != orig[i]]
    redesenhadas = set()
    for code in redesenho:
        start = band_pos(ng, tables, code, 0)
        redesenhadas |= set(range(start, start + (tables[0][code - 32][0] - 1) * 2))
    assert all(i < header or i in redesenhadas for i in diff), diff[:20]
    print(f'diff no arquivo original: {len(diff)} bytes '
          f'(cabecalho + faixas redesenhadas), anexo {len(appended)} bytes')
    open(f'{BASE}/fonte/pricedown_ptbr.bin', 'wb').write(data)
    print('pricedown_ptbr.bin salvo, sha1', hashlib.sha1(bytes(data)).hexdigest())

    # render antes/depois
    render(orig, tables, bytes(data), tables2, ng)
    print('PASSOU')


def render_word(data, ng, tables, text, scale=4):
    from PIL import Image
    codes = encode(text)
    grids = [glyph_grid(data, ng, tables, c) for c in codes]
    W = sum(w for w, _ in grids) * scale
    img = Image.new('RGB', (max(W, 1), 16 * scale), (20, 20, 30))
    px = img.load()
    shade = {1: (120, 90, 40), 2: (200, 160, 80), 3: (255, 220, 120)}
    x = 0
    for w, g in grids:
        for row in range(16):
            for cx in range(len(g[row])):
                if g[row][cx]:
                    for dy in range(scale):
                        for dx in range(scale):
                            px[(x + cx) * scale + dx, row * scale + dy] = shade[g[row][cx]]
        x += w
    return img


def render(orig, tables, new, tables2, ng):
    from PIL import Image, ImageDraw
    words = ["NÃO", "MISSÃO", "PERSEGUIÇÃO", "SÊNIOR", "VOCÊ FALHOU",
             "CONCLUÍDO", "RASPÃO", "À PROVA DE BALAS",
             "ÀÁÂÃÇÈÉÊËÌÍÎÏÑÒÓÔÕÙÚÛÜ", "àáâãçèéêìíîñòóôõùúûü",
             "Yu Jian", "MISSÃO CONCLUÍDA"]
    rows = []
    for wd in words:
        rows.append((wd + '  [antes]', render_word(orig, ng, tables, wd)))
        rows.append((wd + '  [depois]', render_word(new, ng, tables2, wd)))
    label_h = 18
    W = max(i.width for _, i in rows) + 20
    H = sum(i.height + label_h + 6 for _, i in rows) + 10
    out = Image.new('RGB', (W, H), (10, 10, 16))
    d = ImageDraw.Draw(out)
    y = 6
    for wd, img in rows:
        d.text((10, y), wd, fill=(180, 220, 255)); y += label_h
        out.paste(img, (10, y)); y += img.height + 6
    path = f'{BASE}/fonte/pricedown-antes-depois.png'
    out.save(path)
    print('render', path, out.size)


if __name__ == '__main__':
    main()
