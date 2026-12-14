import fs from 'fs';
const schemaMod = await import('file:///C:/Users/kurni/AppData/Local/npm-cache/_npx/d66c5096c7023bfb/node_modules/@shadcn/registry/dist/chunk-G4XCG644.js');
for (const style of ['new-york','nova','default']) {
  const cfg = { "$schema": "https://ui.shadcn.com/schema.json", "style": style, "rsc": false, "tsx": true, "tailwind": { "config": "tailwind.config.js", "css": "src/index.css", "baseColor": "neutral", "cssVariables": true, "prefix": "" }, "aliases": { "components": "@/components", "utils": "@/lib/utils", "ui": "@/components/ui", "lib": "@/lib", "hooks": "@/hooks" }, "iconLibrary": "lucide" };
  try { schemaMod.c.parse(cfg); console.log(style, '-> OK'); }
  catch(e){ console.log(style, '-> FAIL:', e.message, JSON.stringify(e.issues)); }
}
