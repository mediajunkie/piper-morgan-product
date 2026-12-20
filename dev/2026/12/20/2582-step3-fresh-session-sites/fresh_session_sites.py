"""Issue 2582 step 3: every session_scope_fresh use in services/ and web/, with a
mechanical first read of whether its block writes. Reads source only."""
import ast, subprocess, sys, collections
files = subprocess.run(["git","grep","-l","session_scope_fresh","--","services","web"],capture_output=True,text=True).stdout.split()
WRITE = ("add","add_all","delete","merge","commit","flush","execute_write","bulk_save_objects")
REPO_WRITE = ("create","update","delete","save","upsert","insert","set_","store","record","revoke","blacklist","mark_","increment","log_")
rows=[]; other=collections.Counter()
for f in sorted(files):
    src=open(f).read(); tree=ast.parse(src); lines=src.splitlines()
    total=sum(1 for l in lines if "session_scope_fresh" in l)
    found=0
    for node in ast.walk(tree):
        if isinstance(node,(ast.AsyncWith,ast.With)):
            for item in node.items:
                seg=ast.get_source_segment(src,item.context_expr) or ""
                if "session_scope_fresh" not in seg: continue
                found+=1
                name=item.optional_vars.id if isinstance(item.optional_vars,ast.Name) else "?"
                direct=set(); calls=set(); sqlw=False
                for n in ast.walk(node):
                    if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute):
                        a=n.func.attr
                        if isinstance(n.func.value,ast.Name) and n.func.value.id==name and a in WRITE: direct.add(a)
                        elif a.startswith(REPO_WRITE): calls.add(a)
                    if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ("insert","update","delete"): sqlw=True
                    if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.strip().upper().startswith(("INSERT","UPDATE","DELETE")): sqlw=True
                kind = "writes" if (direct or sqlw) else ("calls a write-named method" if calls else "read only by this read")
                rows.append((f,node.lineno,kind,",".join(sorted(direct))+(" sql" if sqlw else ""),",".join(sorted(calls))[:60]))
    other[f]=total-found
def fam(f):
    if f.endswith("dependencies.py"): return "dependencies.py"
    if "/auth" in f or "token" in f or "blacklist" in f or "jwt" in f: return "auth and token blacklist"
    if "slack" in f.lower(): return "Slack"
    if f.startswith("web/api/routes") or f.startswith("web/"): return "web routes"
    return "the rest (services)"
by=collections.defaultdict(lambda: collections.Counter())
for f,ln,kind,d,c in rows: by[fam(f)][kind]+=1
print("files:",len(files)); print("with-blocks found:",len(rows)); print("other lines naming it (imports, definitions, comments, non-with uses):",sum(other.values()))
for k,v in by.items(): print(f"FAMILY {k}: {sum(v.values())} | "+"; ".join(f"{a}={b}" for a,b in v.items()))
print("---")
for r in rows: print("\t".join(map(str,r)))
