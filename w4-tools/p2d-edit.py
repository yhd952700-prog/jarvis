import pathlib
p = pathlib.Path("console-src/src/App.tsx")
s = p.read_text()
old = 'onUnlocked={()=>setLocked(false)}'
new = 'onUnlocked={()=>{setLocked(false);if(location.hash!=="#/p/workbench"){location.hash="#/p/workbench"}setPage("workbench")}}'
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
p.write_text(s)
print("p2d-edit OK")
