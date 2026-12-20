#!/usr/bin/env python3
"""Redesenha ë/ö/Ä/Ö como ã/õ/Ã/Õ na gtafont.bin e gera patch xdelta fonte-only.

Formato gtafont.bin (decodificado 2026-12-18): header u16 tabelas + u16 glifos;
entradas de 4 bytes (largura, b2, offset); glifo = (largura-1) colunas de 1 byte,
LSB = linha do topo, 8 linhas; indice do glifo = codigo do texto - 32;
offset gravado = posicao real no arquivo + 124.

Desenho: corpo da letra acentuada correspondente (à/ó/Ä/Ö) sem os bits do
acento (linhas 0-1) + til no mesmo traco do ñ (linhas 0-1: #.#. / .#.#,
estendido para 5 colunas nas maiusculas: #.#.# / .#.#.).
ROM original nunca e alterada; a copia modificada e removida apos o patch.
"""
import os, sys, struct, glob, hashlib, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ctw_wad import parse_toc, jenkins24, encode, decode

BASE = os.environ.get('CTW_BASE', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WAD_OFF, TOC_OFF, TOC_SIZE, WAD_SIZE = 5952512, 5928448, 23976, 79792640

# codigo alvo -> (rotulo, colunas novas)
NOVOS = {
    154: ('ã (era ë)', [0x39, 0x46, 0x25, 0x7e]),
    163: ('õ (era ö)', [0x39, 0x46, 0x45, 0x3a]),
    124: ('Ã (era Ä)', [0x71, 0x1e, 0x13, 0x1e, 0x71]),
    139: ('Õ (era Ö)', [0x39, 0x46, 0x45, 0x46, 0x39]),
}

def glyph_entry(font, code):
    w, b2, off = struct.unpack_from('<BBH', font, 4 + (code - 32) * 4)
    return w, off - 124

def main():
    rom_path = glob.glob(f'{BASE}/rom/*.nds')[0]
    rom = bytearray(open(rom_path, 'rb').read())
    toc = bytes(rom[TOC_OFF:TOC_OFF + TOC_SIZE])
    entries, _ = parse_toc(toc)
    e = next(x for x in entries if x['hash'] == jenkins24('gtafont.bin'))
    start = WAD_OFF + e['offset']
    font_orig = bytes(rom[start:start + e['size']])
    font = bytearray(font_orig)
    print('gtafont entry', e, 'rom offset', start)

    changed = []
    for code, (label, cols) in NOVOS.items():
        w, real = glyph_entry(font_orig, code)
        assert len(cols) == w - 1, (code, w, cols)
        old = list(font_orig[real:real + w - 1])
        font[real:real + w - 1] = bytes(cols)
        print(f'{label} code={code} w={w} pos={real} old={[hex(c) for c in old]} new={[hex(c) for c in cols]}')
        for j in range(w - 1):
            if old[j] != cols[j]:
                changed.append(real + j)

    # verificacao: so bytes dos glifos alvo mudaram
    diff = [i for i in range(len(font)) if font[i] != font_orig[i]]
    assert sorted(changed) == diff, (changed, diff)
    print(f'bytes alterados na fonte: {len(diff)} em {diff}')

    open(f'{BASE}/fonte/gtafont_ptbr.bin', 'wb').write(font)

    # reinsere na copia da ROM e confere diff confinado a regiao da fonte
    rom[start:start + e['size']] = font
    orig = open(rom_path, 'rb').read()
    rom_diff = [i for i in range(len(rom)) if rom[i] != orig[i]]
    assert all(start <= i < start + e['size'] for i in rom_diff)
    assert len(rom_diff) == len(diff)
    print(f'diff na ROM: {len(rom_diff)} bytes, todos em [{start}, {start + e["size"]})')

    tmp_mod = f'{BASE}/fonte/rom_fonte_tmp.nds'
    tmp_check = f'{BASE}/fonte/rom_check_tmp.nds'
    patch = f'{BASE}/fonte/ctw-fonte-til.xdelta'
    open(tmp_mod, 'wb').write(rom)
    subprocess.run(['xdelta3', '-f', '-e', '-s', rom_path, tmp_mod, patch], check=True)
    subprocess.run(['xdelta3', '-f', '-d', '-s', rom_path, patch, tmp_check], check=True)
    h_mod = hashlib.sha1(open(tmp_mod, 'rb').read()).hexdigest()
    h_check = hashlib.sha1(open(tmp_check, 'rb').read()).hexdigest()
    assert h_mod == h_check
    print(f'patch {patch} ({os.path.getsize(patch)} bytes) verificado, sha1 copia={h_mod}')
    os.remove(tmp_mod); os.remove(tmp_check)

    # roundtrip de string pelo pipeline atualizado
    for s in ['Não há missão', 'Coração', 'ÃÕ ãõ']:
        codes = encode(s)
        back = decode(codes)
        assert back == s, (s, codes, back)
        print(f'roundtrip OK: {s!r} -> {[hex(c) for c in codes]} -> {back!r}')
    print('PASSOU')

if __name__ == '__main__':
    main()
