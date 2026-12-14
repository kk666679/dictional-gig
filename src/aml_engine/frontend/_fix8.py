p='src/components/ai-elements/agent.tsx'
s=open(p,encoding='utf-8').read()
old = """        return (
      <AccordionItem
        className={cn("border-b last:border-b-0", className)}
        value={value}
        {...props}
      >
        <AccordionTrigger className="px-3 py-2 text-sm hover:no-underline">
          {tool.description ?? "No description"}
        </AccordionTrigger>"""
new = """        const desc = typeof tool.description === 'string' ? tool.description : 'Tool';
    return (
      <AccordionItem
        className={cn("border-b last:border-b-0", className)}
        value={value}
        {...props}
      >
        <AccordionTrigger className="px-3 py-2 text-sm hover:no-underline">
          {desc}
        </AccordionTrigger>"""
if old not in s:
    print('NOT FOUND')
else:
    open(p,'w',encoding='utf-8').write(s.replace(old, new))
    print('ok')
