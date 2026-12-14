p='src/components/ai-elements/prompt-input.tsx'
s=open(p,encoding='utf-8').read()
s=s.replace('? "sm" : "icon"', '? "sm" : "icon-sm"')
# also fix any remaining size="icon" literal that violates the narrower type
# line 1219: size="icon" passed to PromptInputButton? need to see
open(p,'w',encoding='utf-8').write(s)
p='src/components/ai-elements/snippet.tsx'
s=open(p,encoding='utf-8').read()
s=s.replace('size = "icon"', 'size = "icon-sm"')
s=s.replace('size="icon"', 'size="icon-sm"')
open(p,'w',encoding='utf-8').write(s)
print('ok')
