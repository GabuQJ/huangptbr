import os,re,struct,json,sys,csv
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from ctw_wad import *
base=os.environ.get('CTW_BASE', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
wad=open(f'{base}/extraido/ROM.WAD','rb').read()
toc=open(f'{base}/extraido/ROM.TOC','rb').read()
entries,sizes=parse_toc(toc)
byoff={e['offset']:e for e in entries}
offs=sorted(m.start() for m in re.finditer(rb'DS_GXT',wad))
langs=['E','F','G','I']
os.makedirs(f'{base}/textos',exist_ok=True)
total=0
for b,lang in enumerate(langs):
    tables=[]
    for ti,o in enumerate(offs[b*214:(b+1)*214]):
        e=byoff[o];data=wad[o:o+e['size']]
        strs=parse_gxt(data)
        assert build_gxt(strs)==data, (lang,ti)  # roundtrip byte-identico
        tables.append(dict(table=ti,offset=o,size=e['size'],hash=f"{e['hash']:06x}",
                           strings=[decode(s) for s in strs]))
        total+=len(strs)
    json.dump(tables,open(f'{base}/textos/GXT_{lang}.json','w'),ensure_ascii=False,indent=1)
    print(lang,len(tables),'tabelas',sum(len(t['strings']) for t in tables),'strings')
print('total strings (4 idiomas)',total,'roundtrip OK')
# TSV ingles para traducao
with open(f'{base}/textos/E_todas.tsv','w',newline='') as f:
    w=csv.writer(f,delimiter='\t');w.writerow(['table','index','english','ptbr'])
    tables=json.load(open(f'{base}/textos/GXT_E.json'))
    for t in tables:
        for i,s in enumerate(t['strings']):w.writerow([t['table'],i,s,''])
# catalogo de entradas
with open(f'{base}/extraido/catalogo.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['index','hash','offset','size','size_index'])
    for e in entries:w.writerow([e['index'],f"{e['hash']:06x}",e['offset'],e['size'],e['size_index']])
# teste de codificacao PT-BR (sem a-til/o-til)
sample='Colete à prova de balas: você, ônibus, açúcar'
codes=encode(sample);print(sample,'->',codes,'->',decode(codes))
for ch in 'ãõÃÕ':
    try:encode(ch);print(ch,'OK')
    except ValueError as ex:print(ch,'SEM CODIGO:',ex)
