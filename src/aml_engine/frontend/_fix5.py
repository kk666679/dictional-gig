# prompt-input: only allow sm/xs/icon-xs/icon-sm on this component's prop type - revert to sm
p='src/components/ai-elements/prompt-input.tsx'
s=open(p,encoding='utf-8').read()
# revert my over-replacement for this file's button sizes where type is narrower
s=s.replace('size = "icon"', 'size = "icon-sm"', 2)
open(p,'w',encoding='utf-8').write(s)
p='src/components/ai-elements/snippet.tsx'
s=open(p,encoding='utf-8').read()
s=s.replace('size = "icon"', 'size = "icon-sm"')
open(p,'w',encoding='utf-8').write(s)
print('ok')
