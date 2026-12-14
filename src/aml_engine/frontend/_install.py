import json, os, urllib.request, time, re

ROOT = "C:/Users/kurni/Desktop/dictional-gig/src/aml_engine/frontend"

def fetch_json(url, retries=5):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            print("retry", i, url, e)
            time.sleep(2)
    raise RuntimeError("failed " + url)

fetched = set()
all_files = {}
npm_deps = set()

def fetch_primitive(name):
    if "prim:"+name in fetched:
        return
    fetched.add("prim:"+name)
    url = "https://ui.shadcn.com/r/styles/new-york/" + name + ".json"
    print("Fetching primitive:", name)
    item = fetch_json(url)
    for d in (item.get("dependencies") or []):
        npm_deps.add(d)
    for rd in (item.get("registryDependencies") or []):
        fetch_primitive(rd)
    for f in (item.get("files") or []):
        target = f.get("target") or ("components/" + f.get("path"))
        rel = re.sub(r"^components/", "", target)
        all_files["src/components/" + rel] = f.get("content")

primitives = ['accordion','badge','button','tooltip','hover-card','button-group','collapsible','separator','select','avatar','alert','progress','switch','carousel','command','popover','dialog','card','dropdown-menu','input-group','spinner','textarea','scroll-area','tabs','input']
for p in primitives:
    try:
        fetch_primitive(p)
    except Exception as e:
        print("FAILED primitive", p, e)

ai = json.load(open(ROOT + "/registry-all.json", encoding="utf-8"))
for d in (ai.get("dependencies") or []):
    npm_deps.add(d)
for f in (ai.get("files") or []):
    target = f.get("target") or ("components/" + f.get("path"))
    rel = re.sub(r"^components/", "", target)
    all_files["src/components/" + rel] = f.get("content")

for rel, content in all_files.items():
    full = ROOT + "/" + rel
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as fh:
        fh.write(content)

print("Files written:", len(all_files))
print("NPM deps:", sorted(npm_deps))
with open(ROOT + "/npm-deps.txt","w",encoding="utf-8") as fh:
    fh.write("\n".join(sorted(npm_deps)))
