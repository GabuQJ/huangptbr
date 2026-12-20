#!/usr/bin/env python3
"""GTA Chinatown Wars (DS) ROM.TOC/ROM.WAD + DS_GXT tool.

Formato decodificado por engenharia reversa (2026-12-18):
- ROM.TOC: u32 tamanho_da_tabela_de_entradas; entradas de 8 bytes;
  u32 qtd_tamanhos; tabela de tamanhos u32[qtd].
  Entrada: hash24 (Jenkins one-at-a-time do nome em maiusculas, & 0xffffff),
           offset_no_WAD >> 8 (24 bits, offsets multiplos de 256),
           u16 indice na tabela de tamanhos.
- DS_GXT: magic "DS_GXT", u16 qtd_strings, depois por string:
  u16 comprimento + u16[comprimento] codigos.
  Codigos: ASCII normal, exceto minusculas a-z gravadas como (codigo-5),
  ou seja 92..117. Acentuadas minusculas em 145..167 (ver ACCENTS).
  Controles: 0x000a quebra de linha, 0xfefe numero, 0xfeff string,
  0xff00..0xff0c cores/formatacao, 0x8000+ icones/botoes especiais.
"""
import struct, sys, os, json, glob

# Charset PT-BR (2026-12-18): os slots ë(154)/ö(163)/Ä(124)/Ö(139) foram
# redesenhados como ã/õ/Ã/Õ na gtafont.bin (ver fonte/RELATORIO-FONTE.md e
# fonte/CHARSET-PTBR.md). Logo, decode/encode abaixo ja e o do patch PT-BR:
# textos dos outros idiomas com ë/ö/Ä/Ö decodificam como ã/õ/Ã/Õ.
# Maiusculas acentuadas 121-143 confirmadas renderizando a fonte.
ACCENTS = {145:'à',146:'á',147:'â',148:'ä',149:'æ',150:'ç',151:'è',152:'é',
           153:'ê',154:'ã',155:'ì',156:'í',157:'î',158:'ï',159:'ñ',160:'ò',
           161:'ó',162:'ô',163:'õ',164:'ù',165:'ú',166:'û',167:'ü',
           121:'À',122:'Á',123:'Â',124:'Ã',125:'Æ',126:'Ç',127:'È',128:'É',
           129:'Ê',130:'Ë',131:'Ì',132:'Í',133:'Î',134:'Ï',135:'Ñ',136:'Ò',
           137:'Ó',138:'Ô',139:'Õ',140:'Ù',141:'Ú',142:'Û',143:'Ü',
           144:'ß',197:'\u00a0'}
REV_ACCENTS = {}
for k,v in ACCENTS.items():
    REV_ACCENTS.setdefault(v,k)

def jenkins24(name):
    h=0
    for c in name.upper().encode():
        h=(h+c)&0xffffffff; h=(h+(h<<10))&0xffffffff; h^=h>>6
    h=(h+(h<<3))&0xffffffff; h^=h>>11; h=(h+(h<<15))&0xffffffff
    return h&0xffffff

def parse_toc(toc):
    n=struct.unpack_from('<I',toc,0)[0]
    m=struct.unpack_from('<I',toc,4+n)[0]
    sizes=[struct.unpack_from('<I',toc,8+n+i*4)[0] for i in range(m)]
    entries=[]
    for i in range(n//8):
        b=toc[4+i*8:12+i*8]
        entries.append(dict(index=i,hash=int.from_bytes(b[:3],'little'),
            offset=int.from_bytes(b[3:6],'little')<<8,
            size_index=struct.unpack_from('<H',b,6)[0],
            size=sizes[struct.unpack_from('<H',b,6)[0]]))
    return entries,sizes

def decode(codes):
    out=[]
    for c in codes:
        if 92<=c<=117: out.append(chr(c+5))
        elif c==10: out.append('\\n')
        elif c in ACCENTS: out.append(ACCENTS[c])
        elif 32<=c<127: out.append(chr(c))
        elif c==0: out.append('<END>')
        else: out.append(f'<{c:04x}>')
    return ''.join(out)

def encode(text):
    codes=[];i=0
    while i<len(text):
        if text.startswith('\\n',i): codes.append(10);i+=2;continue
        if text[i]=='<' and '>' in text[i:i+8]:
            j=text.index('>',i);tok=text[i+1:j]
            if tok=='END': codes.append(0);i=j+1;continue
            try:
                codes.append(int(tok,16));i=j+1;continue
            except ValueError: pass
        ch=text[i]
        if 'a'<=ch<='z': codes.append(ord(ch)-5)
        elif ch in REV_ACCENTS: codes.append(REV_ACCENTS[ch])
        elif ord(ch)<128: codes.append(ord(ch))
        else: raise ValueError(f'sem codigo conhecido para {ch!r} (U+{ord(ch):04X})')
        i+=1
    return codes

def parse_gxt(data):
    assert data[:6]==b'DS_GXT', data[:6]
    cnt=struct.unpack_from('<H',data,6)[0];pos=8;out=[]
    for _ in range(cnt):
        ln=struct.unpack_from('<H',data,pos)[0];pos+=2
        out.append(list(struct.unpack_from(f'<{ln}H',data,pos)));pos+=2*ln
    assert pos==len(data),(pos,len(data))
    return out

def build_gxt(strings):
    """strings: lista de listas de codigos, ou de textos (str)."""
    out=bytearray(b'DS_GXT');out+=struct.pack('<H',len(strings))
    for s in strings:
        codes=encode(s) if isinstance(s,str) else s
        out+=struct.pack('<H',len(codes))
        out+=struct.pack(f'<{len(codes)}H',*codes)
    return bytes(out)

if __name__=='__main__':
    base=os.path.join(os.environ.get('CTW_BASE','.'),'extraido')
    toc=open(f'{base}/ROM.TOC','rb').read();wad=open(f'{base}/ROM.WAD','rb').read()
    entries,sizes=parse_toc(toc)
    print(f'{len(entries)} entradas, {len(sizes)} tamanhos distintos')
    if len(sys.argv)>1:
        name=sys.argv[1];h=jenkins24(name)
        e=next((x for x in entries if x['hash']==h),None)
        print(name,hex(h),e)
        if e and name.lower().endswith('.gxt'):
            for s in parse_gxt(wad[e['offset']:e['offset']+e['size']])[:20]:
                print(decode(s))
