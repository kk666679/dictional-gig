p = 'src/components/ai-elements/context.tsx'
s = open(p, encoding='utf-8').read()
s = s.replace("usage?.cachedInputTokens ?? 0", "(usage as any)?.cachedInputTokens ?? 0")
s = s.replace("usage?.reasoningTokens ?? 0", "(usage as any)?.reasoningTokens ?? 0")
open(p,'w',encoding='utf-8').write(s)
print('ok')
