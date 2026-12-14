import glob

for p in glob.glob('src/components/ai-elements/*.tsx'):
    s = open(p, encoding='utf-8').read()
    n = s.replace('"icon-sm"', '"icon"')
    if n != s:
        open(p,'w',encoding='utf-8').write(n)
        print('fixed', p)
