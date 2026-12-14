p='src/components/ai-elements/agent.tsx'
s=open(p,encoding='utf-8').read()
s=s.replace('{tool.description ?? "No description"}', "{(typeof tool.description === 'string' ? tool.description : 'No description')}")
open(p,'w',encoding='utf-8').write(s)
print('ok')
