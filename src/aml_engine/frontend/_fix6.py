p='src/components/ai-elements/prompt-input.tsx'
s=open(p,encoding='utf-8').read()
# the type allows icon-sm|icon-xs|sm|xs but value "icon" was set; change to "icon-sm"
s=s.replace('size = "icon"', 'size = "icon-sm"')
open(p,'w',encoding='utf-8').write(s)
p='src/components/ai-elements/snippet.tsx'
s=open(p,encoding='utf-8').read()
s=s.replace('size = "icon"', 'size = "icon-sm"')
open(p,'w',encoding='utf-8').write(s)
print('ok')
