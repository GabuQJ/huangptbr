#!/usr/bin/env python3
"""Monta patch PT-BR completo: QA global (7.257), rebuild de todas as
tabelas, realocacao via TOC p/ slot frances quando nao cabe no slot ingles,
fontes gtafont+helv com til, xdelta verificado.

Estrategia de tamanhos no TOC (sizes[] tem indices compartilhados):
- PT <= tamanho original do slot: mantem size_index, padding de zeros ate o
  tamanho reportado (parser DS_GXT e guiado pela contagem de strings).
- PT entre tamanho original e capacidade do slot: reaponta size_index para
  um valor ja existente em sizes[] dentro de [PT, capacidade], com padding;
  se nao houver, usa um slot de sizes[] mutavel (cujos referentes sao so
  entradas E reapontadas e/ou F sacrificadas) com tamanho exato.
- PT > capacidade E: realoca p/ slot F da mesma tabela (sacrifica o frances
  daquela tabela; entrada F passa a apontar p/ mesmo tamanho, le PT).
"""
import os, sys, json, re, struct, glob, hashlib, collections, subprocess, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ctw_wad import parse_toc, parse_gxt, build_gxt, decode, encode, jenkins24

base = os.environ.get('CTW_BASE', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOC_OFF, TOC_SIZE = 5928448, 23976
WAD_OFF, WAD_SIZE = 5952512, 79792640
MAIN_TABLE = 142

E = json.load(open(f'{base}/textos/GXT_E.json'))
F = json.load(open(f'{base}/textos/GXT_F.json'))
G = json.load(open(f'{base}/textos/GXT_G.json'))
I = json.load(open(f'{base}/textos/GXT_I.json'))
main_pt = {int(k): v['pt'] for k, v in json.load(open(f'{base}/main/main_ptbr.json')).items()}

# ---- carrega lotes restantes ----
pt = {}  # (table,index) -> pt
for n in range(17):
    d = json.load(open(f'{base}/restante/lotes/lote{n:02d}_pt.json'))
    for k, v in d.items():
        t, i = k.split(':'); pt[(int(t), int(i))] = v
for i, v in main_pt.items():
    pt[(MAIN_TABLE, i)] = v

expected = {(t['table'], i) for t in E for i in range(len(t['strings']))}
assert set(pt) == expected, (len(pt), len(expected), sorted(expected - set(pt))[:10], sorted(set(pt) - expected)[:10])
en = {(t['table'], i): s for t in E for i, s in enumerate(t['strings'])}

# ---- unificacao de duplicatas (MAIN manda; senao maioria) ----
main_map = {}
for i, v in main_pt.items():
    main_map.setdefault(en[(MAIN_TABLE, i)], v)
by_en = collections.defaultdict(list)
for k in expected:
    by_en[en[k]].append(k)
unif_changes = []
for s, keys in by_en.items():
    if len(keys) < 2:
        continue
    if s in main_map:
        canon = main_map[s]
    else:
        cnt = collections.Counter(pt[k] for k in keys)
        canon = cnt.most_common(1)[0][0]
    for k in keys:
        if pt[k] != canon:
            unif_changes.append({'table': k[0], 'index': k[1], 'en': s, 'antes': pt[k], 'depois': canon})
            pt[k] = canon

# ---- creditos da traducao dentro do jogo (pedido de GabuQJ) ----
# Tabela 57 = creditos de abertura (pares cargo/nomes, caixa alta);
# tabela 58 = creditos finais (rolagem completa, Title Case).
# Estrutura: pares cargo (<ff0c>...) / nomes; a ultima string termina em
# <END>. TESTADO EM EMULADOR (2026-12-20): acrescentar um par novo ao fim
# da tabela 57 NAO e exibido -- a sequencia para no par original
# (PRODUTOR EXECUTIVO / Sam Houser). Por isso a mencao vai EMBUTIDA na
# ultima string existente de cada tabela, que e exibida com certeza.
# Excecoes documentadas ao QA de paridade (placeholders/quebras):
# (57,43) e (58,171), que ganham a mencao; o <END> e preservado.
CREDITOS_EMBUTIDOS = {
    # 57 no limite: GXT resultante = 2560 = capacidade exata do slot.
    (57, 43): 'Sam Houser \\nTRADUÇÃO PT-BR: GabuQJ<END>',
    (58, 171): 'Nick McVey \\n\\n<ff0c>Tradução PT-BR (fã)<ff00> \\nGabuQJ<END>',
}
CREDITOS_QA_EXCECOES = {(57, 43), (58, 171)}
# Ajuste para caber o credito na tabela 57 (capacidade 2560 em todos os
# idiomas; sem slack suficiente no WAD p/ realocar): encurta um cargo
# longo dos creditos de abertura, sem perda de sentido.
# Antes: '<ff0c>DESIGNER DE FASES MULTIJOGADOR SÊNIOR'
CREDITOS_AJUSTES = {(57, 32): '<ff0c>DESIGNER MULTIJOGADOR SÊNIOR'}
for k, v in {**CREDITOS_AJUSTES, **CREDITOS_EMBUTIDOS}.items():
    pt[k] = v
print('creditos embutidos:', CREDITOS_EMBUTIDOS)

# ---- QA global ----
ph = lambda s: re.findall(r'<[0-9a-fA-F]{4}>|<END>', s)
qa = {}
qa['total_strings'] = len(expected)
qa['restante_strings'] = sum(len(t['strings']) for t in E if t['table'] != MAIN_TABLE)
qa['placeholder_mismatch'] = [list(k) for k in expected
                              if k not in CREDITOS_QA_EXCECOES and ph(en[k]) != ph(pt[k])]
qa['newline_mismatch'] = [list(k) for k in expected
                          if k not in CREDITOS_QA_EXCECOES and en[k].count('\\n') != pt[k].count('\\n')]
errs = []
for k in expected:
    try:
        if decode(encode(pt[k])) != pt[k]:
            errs.append(list(k))
    except Exception as ex:
        errs.append([k[0], k[1], str(ex)])
qa['encode_errors'] = errs
m = collections.defaultdict(set)
for k in expected:
    m[en[k]].add(pt[k])
qa['dup_inconsistente'] = {k: sorted(v) for k, v in m.items() if len(v) > 1}
qa['unificacao_duplicatas'] = unif_changes
qa['identicas_en'] = sum(1 for k in expected if pt[k] == en[k])
qa['identicas_en_restante'] = sum(1 for k in expected if k[0] != MAIN_TABLE and pt[k] == en[k])
qa['chars_en'] = sum(len(en[k]) for k in expected)
qa['chars_pt'] = sum(len(pt[k]) for k in expected)
qa['razao_maior_1_5'] = [{'table': k[0], 'index': k[1], 'en': en[k], 'pt': pt[k]}
                         for k in sorted(expected) if len(en[k]) >= 10 and len(pt[k]) > 1.5 * len(en[k])]
assert not qa['placeholder_mismatch'] and not qa['newline_mismatch'] and not qa['encode_errors'], qa
assert not qa['dup_inconsistente']
print('QA ok', qa['total_strings'], 'identicas', qa['identicas_en'], 'chars', qa['chars_en'], '->', qa['chars_pt'],
      'unif', len(unif_changes), 'razao>1.5', len(qa['razao_maior_1_5']))

# ---- salva traducao restante por tabela + consolidado ----
os.makedirs(f'{base}/restante/tabelas', exist_ok=True)
with open(f'{base}/restante/restante_ptbr.tsv', 'w', newline='') as fh:
    w = csv.writer(fh, delimiter='\t'); w.writerow(['table', 'index', 'english', 'ptbr'])
    for t in E:
        if t['table'] == MAIN_TABLE:
            continue
        rows = [{'index': i, 'en': en[(t['table'], i)], 'pt': pt[(t['table'], i)]}
                for i in range(len(t['strings']))]
        json.dump(rows, open(f"{base}/restante/tabelas/tabela{t['table']:03d}.json", 'w'),
                  ensure_ascii=False, indent=1)
        for r in rows:
            w.writerow([t['table'], r['index'], r['en'], r['pt']])

# ---- build GXTs ----
gxt_pt = {}
for t in E:
    strings = [pt[(t['table'], i)] for i in range(len(t['strings']))]
    gxt_pt[t['table']] = build_gxt(strings)

# ---- TOC / capacidades ----
rom_path = glob.glob(f'{base}/rom/*.nds')[0]
orig = open(rom_path, 'rb').read()
orig_sha = hashlib.sha1(orig).hexdigest()
toc = bytes(orig[TOC_OFF:TOC_OFF + TOC_SIZE])
entries, sizes = parse_toc(toc)
byoff = {e['offset']: e for e in entries}
all_offs = sorted({e['offset'] for e in entries})
def capacity(off):
    nxt = min([o for o in all_offs if o > off], default=off)
    return nxt - off
ent = {}   # (lang,table) -> entry
cap = {}
for lang, T in [('E', E), ('F', F), ('G', G), ('I', I)]:
    for t in T:
        ent[(lang, t['table'])] = byoff[t['offset']]
        cap[(lang, t['table'])] = capacity(t['offset'])

# ---- posicionamento ----
placement = {}  # table -> dict(lang, offset, cap, orig_size, pt_size, relocated)
problems = []
for t in E:
    tb = t['table']; psz = len(gxt_pt[tb])
    if not t['strings']:
        placement[tb] = dict(lang='E', offset=t['offset'], cap=cap[('E', tb)],
                             orig_size=t['size'], pt_size=psz, relocated=False, empty=True)
        continue
    if psz <= cap[('E', tb)]:
        placement[tb] = dict(lang='E', offset=t['offset'], cap=cap[('E', tb)],
                             orig_size=t['size'], pt_size=psz, relocated=False)
    elif psz <= cap[('F', tb)]:
        placement[tb] = dict(lang='F', offset=F[tb]['offset'], cap=cap[('F', tb)],
                             orig_size=F[tb]['size'], pt_size=psz, relocated=True)
    elif psz <= cap[('G', tb)]:
        placement[tb] = dict(lang='G', offset=G[tb]['offset'], cap=cap[('G', tb)],
                             orig_size=G[tb]['size'], pt_size=psz, relocated=True)
    elif psz <= cap[('I', tb)]:
        placement[tb] = dict(lang='I', offset=I[tb]['offset'], cap=cap[('I', tb)],
                             orig_size=I[tb]['size'], pt_size=psz, relocated=True)
    else:
        problems.append((tb, psz, cap[('E', tb)], cap[('F', tb)], cap[('G', tb)], cap[('I', tb)]))
assert not problems, f'tabelas sem slot: {problems}'
relocated = [tb for tb, p in placement.items() if p['relocated']]
print('realocadas', len(relocated), collections.Counter(placement[tb]['lang'] for tb in relocated))

# ---- atribuicao de size_index ----
size_value_to_index = {v: i for i, v in enumerate(sizes)}
refs = collections.defaultdict(list)
for e in entries:
    refs[e['size_index']].append(e['index'])
e_entry_idx = {ent[('E', t['table'])]['index'] for t in E}
sacrificed_entry_idx = {ent[(placement[tb]['lang'], tb)]['index'] for tb in relocated}

assign = {}       # table -> (size_index, reported_size, mode)
reserved = set()  # size indices que nao podem ser mutados
needy = []
for t in E:
    tb = t['table']; p = placement[tb]
    if p.get('empty'):
        assign[tb] = (ent[('E', tb)]['size_index'], p['orig_size'], 'vazia-inalterada')
        reserved.add(ent[('E', tb)]['size_index'])
        continue
    slot_entry = ent[(p['lang'], tb)]
    if p['pt_size'] <= p['orig_size']:
        assign[tb] = (slot_entry['size_index'], p['orig_size'], 'padding-tamanho-original')
        reserved.add(slot_entry['size_index'])
        continue
    # procura valor existente em [pt, cap]
    cands = [v for v in sizes if p['pt_size'] <= v <= p['cap']]
    if cands:
        v = min(cands)
        assign[tb] = (size_value_to_index[v], v, 'valor-existente-padding')
        reserved.add(size_value_to_index[v])
        continue
    needy.append(tb)

# pool mutavel: referentes apenas entradas E (todas reapontadas, exceto as que
# mantem o indice original = reservadas) ou entradas sacrificadas reapontadas
keeping = {ent[('E', tb)]['index'] for tb, a in assign.items()
           if a[2] in ('vazia-inalterada',) or (placement[tb]['lang'] == 'E' and a[2] == 'padding-tamanho-original')}
pool = []
for idx, r in refs.items():
    if idx in reserved:
        continue
    if all((j in e_entry_idx and j not in keeping) or j in sacrificed_entry_idx for j in r):
        pool.append(idx)
print('needy (tamanho exato via pool)', len(needy), 'pool mutavel', len(pool))
assert len(pool) >= len(needy), 'pool de sizes insuficiente'
mutated = {}
for tb, idx in zip(needy, pool):
    assign[tb] = (idx, placement[tb]['pt_size'], 'pool-mutavel-exato')
    mutated[idx] = placement[tb]['pt_size']

# ---- monta ROM copia ----
rom = bytearray(orig)
regions = []
n_entries_bytes = struct.unpack_from('<I', toc, 0)[0]
def entry_pos(e):
    return TOC_OFF + 4 + e['index'] * 8
for t in E:
    tb = t['table']; p = placement[tb]
    if p.get('empty'):
        continue
    data = gxt_pt[tb]
    reported = assign[tb][1]
    start = WAD_OFF + p['offset']
    rom[start:start + len(data)] = data
    if reported > len(data):
        rom[start + len(data):start + reported] = b'\0' * (reported - len(data))
    regions.append((start, start + max(reported, p['orig_size']), f"tabela {tb} slot {p['lang']}"))
    # TOC entrada E: offset + size_index
    ee = ent[('E', tb)]; ep = entry_pos(ee)
    rom[ep + 3:ep + 6] = (p['offset'] >> 8).to_bytes(3, 'little')
    struct.pack_into('<H', rom, ep + 6, assign[tb][0])
    regions.append((ep + 3, ep + 8, f'TOC E tabela {tb}'))
    if p['relocated']:
        se = ent[(p['lang'], tb)]; sp = entry_pos(se)
        struct.pack_into('<H', rom, sp + 6, assign[tb][0])
        regions.append((sp + 6, sp + 8, f'TOC {p["lang"]} tabela {tb} (sacrificada)'))
for idx, val in mutated.items():
    sp = TOC_OFF + 8 + n_entries_bytes + idx * 4
    struct.pack_into('<I', rom, sp, val)
    regions.append((sp, sp + 4, f'TOC sizes[{idx}]'))
# fontes
for name, fn in [('gtafont.bin', 'gtafont_ptbr.bin'), ('helv_16x16.bin', 'helv_ptbr.bin')]:
    fe = next(x for x in entries if x['hash'] == jenkins24(name))
    data = open(f'{base}/fonte/{fn}', 'rb').read()
    assert len(data) == fe['size']
    s = WAD_OFF + fe['offset']
    rom[s:s + len(data)] = data
    regions.append((s, s + len(data), name))
# pricedown (titulos): arquivo cresce dentro da capacidade do slot;
# size_index exclusivo dela, entao sizes[] pode ser mutado p/ tamanho exato
fe = next(x for x in entries if x['hash'] == jenkins24('pricedown16x16.bin'))
data = open(f'{base}/fonte/pricedown_ptbr.bin', 'rb').read()
assert fe['size'] < len(data) <= capacity(fe['offset']), (len(data), capacity(fe['offset']))
assert sum(1 for x in entries if x['size_index'] == fe['size_index']) == 1
s = WAD_OFF + fe['offset']
rom[s:s + len(data)] = data
regions.append((s, s + len(data), 'pricedown16x16.bin'))
sp = TOC_OFF + 8 + n_entries_bytes + fe['size_index'] * 4
struct.pack_into('<I', rom, sp, len(data))
regions.append((sp, sp + 4, f"TOC sizes[{fe['size_index']}] pricedown"))
print('pricedown', fe['size'], '->', len(data), 'cap', capacity(fe['offset']))

# ---- verificacao ----
toc2 = bytes(rom[TOC_OFF:TOC_OFF + TOC_SIZE]); wad2 = bytes(rom[WAD_OFF:WAD_OFF + WAD_SIZE])
entries2, sizes2 = parse_toc(toc2)
byoff2 = {}
for e in entries2:
    byoff2.setdefault(e['offset'], []).append(e)
for t in E:
    tb = t['table']; p = placement[tb]
    ee = entries2[ent[('E', tb)]['index']]
    assert ee['offset'] == p['offset'], (tb, ee, p)
    assert ee['size'] == assign[tb][1], (tb, ee['size'], assign[tb])
    raw = wad2[ee['offset']:ee['offset'] + ee['size']]
    assert raw[:p['pt_size']] == gxt_pt[tb], tb
    assert set(raw[p['pt_size']:]) <= {0}, (tb, 'padding nao-zero')
    back = [decode(c) for c in parse_gxt(raw[:p['pt_size']])]
    assert back == [pt[(tb, i)] for i in range(len(t['strings']))], tb
pe = entries2[fe['index']]
assert pe['offset'] == fe['offset'] and pe['size'] == len(data), pe
assert wad2[pe['offset']:pe['offset'] + pe['size']] == data
print('pricedown re-extraida via TOC identica, tamanho', pe['size'])
diff = [i for i in range(len(orig)) if orig[i] != rom[i]]
outside = [i for i in diff if not any(a <= i < b for a, b, _ in regions)]
assert not outside, f'diff fora das regioes: {outside[:10]}'
assert hashlib.sha1(orig).hexdigest() == orig_sha
print('diff bytes', len(diff), 'regioes', len(regions))
print('sha1 orig', orig_sha, 'nova', hashlib.sha1(rom).hexdigest())

out_rom = f'{base}/restante/rom_ptbr_completo.nds'
open(out_rom, 'wb').write(rom)
patch = f'{base}/restante/ctw-ptbr-completo.xdelta'
subprocess.run(['xdelta3', '-f', '-s', rom_path, out_rom, patch], check=True)
chk = f'{base}/restante/rom_check.nds'
subprocess.run(['xdelta3', '-f', '-d', '-s', rom_path, patch, chk], check=True)
assert hashlib.sha1(open(chk, 'rb').read()).hexdigest() == hashlib.sha1(rom).hexdigest()
os.remove(out_rom); os.remove(chk)
print('patch ok', patch, os.path.getsize(patch))

info = {
    'qa': {k: v for k, v in qa.items() if k not in ('razao_maior_1_5', 'unificacao_duplicatas')},
    'razao_maior_1_5_count': len(qa['razao_maior_1_5']),
    'razao_maior_1_5': qa['razao_maior_1_5'],
    'unificacao_duplicatas': unif_changes,
    'creditos_embutidos': {f'{k[0]}:{k[1]}': v for k, v in CREDITOS_EMBUTIDOS.items()},
    'tabelas_total': len(E),
    'tabelas_vazias': [t['table'] for t in E if not t['strings']],
    'realocadas': [{'table': tb, 'slot': placement[tb]['lang'], 'pt_size': placement[tb]['pt_size'],
                    'e_size': E[tb]['size'], 'e_cap': cap[('E', tb)],
                    'slot_size': placement[tb]['orig_size'], 'slot_cap': placement[tb]['cap'],
                    'reported': assign[tb][1], 'mode': assign[tb][2]} for tb in sorted(relocated)],
    'modos_tamanho': collections.Counter(a[2] for a in assign.values()),
    'pool_mutavel_usado': len(mutated), 'pool_mutavel_total': len(pool),
    'diff_bytes': len(diff), 'patch_bytes': os.path.getsize(patch),
    'sha1_orig': orig_sha, 'sha1_nova': hashlib.sha1(rom).hexdigest(),
    'cobertura_por_tabela': [{'table': t['table'], 'strings': len(t['strings']),
                              'pt_size': placement[t['table']]['pt_size'],
                              'e_size': t['size'], 'slot': placement[t['table']]['lang']}
                             for t in E],
}
json.dump(info, open(f'{base}/restante/montagem.json', 'w'), ensure_ascii=False, indent=1, default=str)
print(json.dumps({k: info[k] for k in ('modos_tamanho', 'pool_mutavel_usado', 'pool_mutavel_total',
                                        'diff_bytes', 'patch_bytes')}, ensure_ascii=False, default=str))
