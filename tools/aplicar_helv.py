#!/usr/bin/env python3
"""Decodifica helv_16x16.bin, redesenha ë/ö/Ä/Ö como ã/õ/Ã/Õ e gera patch.

Formato helv_16x16.bin (decodificado 2026-12-18):
- Header: u16 nº de tabelas (2) + u16 nº de glifos por tabela (463).
- Entradas de 4 bytes por tabela: (largura, b2, offset u16).
  Indice do glifo = codigo do texto - 32. Colunas uteis = largura-1
  (excecoes: largura 1 = glifo vazio, 0 colunas; '@' codigo 64, b2=0,
  tem 15 colunas = largura).
- Glifo = 16 linhas em duas faixas de 8: primeiro as colunas da faixa
  superior, depois as da inferior. Cada coluna e 1 byte, LSB = linha do
  topo da faixa. Ou seja, 2*(largura-1) bytes por glifo, planar topo/base
  (NAO colunas u16 intercaladas -- era a hipotese errada anterior).
- Tabela 0 aponta para o inicio do glifo (faixa superior);
  tabela 1 aponta para a faixa inferior do MESMO glifo:
  offset_real_t1 = offset_gravado_t1 - 124 + 1852 (= tamanho de uma tabela
  de entradas, 463*4) = offset_real_t0 + nº de colunas.
  Offset gravado da tabela 0 = posicao real no arquivo + 124.
  Os dados de todos os glifos ficam contiguos apos as duas tabelas de
  entradas (cabecalho de 3708 bytes) e preenchem o arquivo exatamente.

Desenho do til (mesmo padrao da fonte):
- ã/õ: til das linhas 0-4 do ñ (codigo 159) + corpo de a/o sem acento.
- Ã/Õ: til das linhas 0-1 do Ñ (codigo 135) + corpo de Ä/Ö (que ja e o
  corpo de A/O deslocado 1 linha para baixo, como nos acentuados
  maiusculos com dierese).

ROM original nunca e alterada; a copia modificada e removida apos o patch.
Patch gerado: fonte principal (gtafont_ptbr.bin) + helv modificada.
"""
import os, sys, struct, glob, hashlib, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ctw_wad import parse_toc, jenkins24, encode, decode

BASE = os.environ.get('CTW_BASE', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WAD_OFF, TOC_OFF, TOC_SIZE = 5952512, 5928448, 23976


def parse_font(data):
    nt, ng = struct.unpack_from('<HH', data, 0)
    tables = [[struct.unpack_from('<BBH', data, 4 + (t * ng + i) * 4)
               for i in range(ng)] for t in range(nt)]
    return nt, ng, tables


def glyph_cols(data, ng, tables, code):
    """Retorna (largura, nº colunas, offset real, bytes do glifo)."""
    idx = code - 32
    w, b2, off = tables[0][idx]
    real = off - 124
    # nº de colunas: faixa inferior (tabela 1) comeca apos a superior
    bottom = tables[1][idx][2] - 124 + ng * 4
    n = bottom - real
    return w, n, real, data[real:real + 2 * n]


def glyph_grid(data, ng, tables, code):
    """Glifo como grade 16 linhas x n colunas (lista de listas 0/1)."""
    w, n, real, raw = glyph_cols(data, ng, tables, code)
    grid = [[0] * n for _ in range(16)]
    for faixa in range(2):
        for cx in range(n):
            byte = raw[faixa * n + cx]
            for r in range(8):
                grid[faixa * 8 + r][cx] = (byte >> r) & 1
    return w, grid


def grid_to_bytes(grid):
    n = len(grid[0]) if grid else 0
    out = bytearray()
    for faixa in range(2):
        for cx in range(n):
            byte = 0
            for r in range(8):
                byte |= grid[faixa * 8 + r][cx] << r
            out.append(byte)
    return bytes(out)


def main():
    rom_path = glob.glob(f'{BASE}/rom/*.nds')[0]
    rom_orig = open(rom_path, 'rb').read()
    entries, _ = parse_toc(rom_orig[TOC_OFF:TOC_OFF + TOC_SIZE])

    def extract(name):
        e = next(x for x in entries if x['hash'] == jenkins24(name))
        start = WAD_OFF + e['offset']
        return e, start, rom_orig[start:start + e['size']]

    e_helv, helv_start, helv_orig = extract('helv_16x16.bin')
    e_gta, gta_start, gta_orig = extract('gtafont.bin')
    print('helv entry', e_helv, 'rom offset', helv_start)
    print('gtafont entry', e_gta, 'rom offset', gta_start)

    nt, ng, tables = parse_font(helv_orig)
    assert (nt, ng) == (2, 463)
    header = 4 + nt * ng * 4
    assert header == 3708

    # --- verificacao estrutural -------------------------------------------
    # larguras/b2 identicos entre tabelas; tabela1 = faixa inferior;
    # glifos contiguos preenchendo o arquivo ate o fim.
    pos = header
    for i in range(ng):
        assert tables[0][i][:2] == tables[1][i][:2]
        w, n, real, raw = glyph_cols(helv_orig, ng, tables, i + 32)
        assert real == pos, (i, real, pos)
        if w == 1:
            assert n == 0
        elif i + 32 == 64:  # '@', b2=0
            assert n == w == 15
        else:
            assert n == w - 1, (i + 32, w, n)
        pos += 2 * n
    assert pos == len(helv_orig), (pos, len(helv_orig))
    print(f'estrutura OK: {ng} glifos contiguos, dados {header}..{pos} '
          f'= fim do arquivo ({len(helv_orig)} bytes)')

    # --- roundtrip: grade -> bytes reproduz todos os glifos ---------------
    rebuilt = bytearray(helv_orig)
    for i in range(ng):
        code = i + 32
        w, grid = glyph_grid(helv_orig, ng, tables, code)
        _, n, real, raw = glyph_cols(helv_orig, ng, tables, code)
        if n:
            rebuilt[real:real + 2 * n] = grid_to_bytes(grid)
    assert bytes(rebuilt) == helv_orig
    print('roundtrip OK: re-codificar as grades reproduz o arquivo byte a byte')

    # --- desenho ã/õ/Ã/Õ ----------------------------------------------------
    def grid(code):
        return glyph_grid(helv_orig, ng, tables, code)[1]

    til_lower = grid(159)   # ñ: til nas linhas 1-3
    til_upper = grid(135)   # Ñ: til nas linhas 0-1
    novos = {}
    # ã = til do ñ (linhas 0-4) + corpo do a (92); õ idem com o (106)
    for code, corpo in [(154, 92), (163, 106)]:
        g = [row[:] for row in grid(corpo)]
        for r in range(5):
            g[r] = til_lower[r][:]
        novos[code] = g
    # Ã = til do Ñ (linhas 0-1) + corpo do Ä (124); Õ idem com Ö (139)
    for code in (124, 139):
        g = [row[:] for row in grid(code)]
        for r in range(2):
            g[r] = til_upper[r][:]
        novos[code] = g

    helv = bytearray(helv_orig)
    rotulos = {154: 'ã (era ë)', 163: 'õ (era ö)', 124: 'Ã (era Ä)', 139: 'Õ (era Ö)'}
    alvo = []
    for code, g in novos.items():
        w, n, real, raw = glyph_cols(helv_orig, ng, tables, code)
        assert len(g[0]) == n
        new = grid_to_bytes(g)
        helv[real:real + 2 * n] = new
        alvo += list(range(real, real + 2 * n))
        print(f'{rotulos[code]} code={code} w={w} pos={real} '
              f'old={raw.hex()} new={new.hex()}')
    diff = [i for i in range(len(helv)) if helv[i] != helv_orig[i]]
    assert all(i in alvo for i in diff)
    print(f'bytes alterados na helv: {len(diff)} em {diff} '
          f'(todos dentro dos 4 glifos alvo)')
    open(f'{BASE}/fonte/helv_ptbr.bin', 'wb').write(helv)

    # --- reinsere gtafont_ptbr + helv_ptbr numa copia da ROM ---------------
    gta_ptbr = open(f'{BASE}/fonte/gtafont_ptbr.bin', 'rb').read()
    assert len(gta_ptbr) == len(gta_orig)
    rom = bytearray(rom_orig)
    rom[gta_start:gta_start + len(gta_ptbr)] = gta_ptbr
    rom[helv_start:helv_start + len(helv)] = helv
    rom_diff = [i for i in range(len(rom)) if rom[i] != rom_orig[i]]
    gta_diff = sum(1 for a, b in zip(gta_ptbr, gta_orig) if a != b)
    assert len(rom_diff) == gta_diff + len(diff)
    assert all(gta_start <= i < gta_start + len(gta_ptbr) or
               helv_start <= i < helv_start + len(helv) for i in rom_diff)
    print(f'diff na ROM: {len(rom_diff)} bytes '
          f'({gta_diff} gtafont + {len(diff)} helv), confinados as duas fontes')

    tmp_mod = f'{BASE}/fonte/rom_fontes_tmp.nds'
    tmp_check = f'{BASE}/fonte/rom_check_tmp.nds'
    patch = f'{BASE}/fonte/ctw-fontes-til.xdelta'
    open(tmp_mod, 'wb').write(rom)
    subprocess.run(['xdelta3', '-f', '-e', '-s', rom_path, tmp_mod, patch], check=True)
    subprocess.run(['xdelta3', '-f', '-d', '-s', rom_path, patch, tmp_check], check=True)
    h_mod = hashlib.sha1(open(tmp_mod, 'rb').read()).hexdigest()
    h_check = hashlib.sha1(open(tmp_check, 'rb').read()).hexdigest()
    assert h_mod == h_check
    print(f'patch {patch} ({os.path.getsize(patch)} bytes) verificado, '
          f'sha1 copia={h_mod}')
    os.remove(tmp_mod); os.remove(tmp_check)
    assert hashlib.sha1(open(rom_path, 'rb').read()).hexdigest() == \
        hashlib.sha1(rom_orig).hexdigest()
    print('ROM original intacta')

    for s in ['Não há missão', 'Coração', 'ÃÕ ãõ']:
        codes = encode(s)
        assert decode(codes) == s
        print(f'roundtrip string OK: {s!r}')
    print('PASSOU')


if __name__ == '__main__':
    main()
