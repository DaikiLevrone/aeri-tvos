from pathlib import Path
import plistlib

root=Path("source")

p=root/"src/ui/google_tv.rs"
s=p.read_text(encoding="utf-8")
anchor="fn load(dir:&Path)->Option<Account>{"
assert s.count(anchor)==1
s=s.replace(anchor,'''fn bundled_client()->Option<Account>{
 #[cfg(target_os="tvos")]
 {
  let path=std::env::current_exe().ok()?.parent()?.join("google-tv-client.json");
  let raw=std::fs::read(path).ok()?;
  let mut account:Account=serde_json::from_slice(&raw).ok()?;
  if !valid_client(&account.id,&account.secret){return None}
  account.refresh.clear();
  Some(account)
 }
 #[cfg(not(target_os="tvos"))]
 { None }
}
'''+anchor)
a="if !s.configured { if let Some(a)=load(dir){s.account=a;} s.configured=true; }"
assert s.count(a)==1
s=s.replace(a,"if !s.configured { if let Some(a)=load(dir).or_else(bundled_client){s.account=a;} s.configured=true; }")
a='   ui.label("Configuración inicial: crea un cliente de tipo TV y dispositivos de entrada limitada en console.cloud.google.com/auth/clients y habilita YouTube Data API v3.");'
assert s.count(a)==1
s=s.replace(a,'   if !valid_client(&s.account.id,&s.account.secret) {\n'+a)
a='   ui.add(egui::TextEdit::singleline(&mut s.account.secret).password(true));'
assert s.count(a)==1
s=s.replace(a,a+'\n   } else { ui.label("Inicia sesión con tu cuenta de Google desde el teléfono."); }')
a="s.account=Account::default();s.code=None;"
assert s.count(a)==1
s=s.replace(a,"s.account=bundled_client().unwrap_or_default();s.code=None;")
p.write_text(s,encoding="utf-8",newline="\n")

p=root/"tvos/build-aether.sh"
s=p.read_text(encoding="utf-8")
a='cd "$base/tvos/AetherBridge"\nxcodebuild -resolvePackageDependencies -scheme DaikiAetherBridge -derivedDataPath "$dd" -destination \'generic/platform=tvOS\'\n'
assert s.count(a)==1
x=r'''vendor="${RUNNER_TEMP:-/tmp}/daiki-aether-vendors"
mkdir -p "$vendor"
python3 - "$vendor" "$base/tvos/AetherBridge/Package.swift" <<'LOCALPACKAGES'
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,sys,re,shutil,os
vendor,bridge=map(Path,sys.argv[1:])
deps=[
 ("AetherEngine","superuser404notfound/AetherEngine","7.87.0"),
 ("FFmpegBuild","superuser404notfound/FFmpegBuild","4.4.0"),
 ("LibDovi","superuser404notfound/LibDovi","2.3.0"),
 ("LibTrueHD","superuser404notfound/LibTrueHD","3.3.0"),
 ("SMBClient","kishikawakatsumi/SMBClient","0.3.1"),
]
def fetch(spec):
 name,repo,tag=spec
 dest=vendor/name
 if dest.exists():shutil.rmtree(dest)
 print(f"Downloading pinned snapshot {name} {tag} (shallow)",flush=True)
 env=dict(os.environ,GIT_TERMINAL_PROMPT="0")
 subprocess.run(["git","-c","http.lowSpeedLimit=1000","-c","http.lowSpeedTime=90","clone","--depth","1","--single-branch","--branch",tag,"--progress","https://github.com/"+repo+".git",str(dest)],check=True,timeout=1000,env=env)
 assert (dest/"Package.swift").is_file()
 sha=subprocess.check_output(["git","-C",str(dest),"rev-parse","HEAD"],text=True).strip()
 print(f"Verified released snapshot {name}: {tag} {sha}",flush=True)
with ThreadPoolExecutor(max_workers=3) as pool:
 list(pool.map(fetch,deps))
engine=vendor/"AetherEngine"/"Package.swift"
s=engine.read_text()
for name,repo,tag in deps[1:]:
 pattern=r'\.package\(url:\s*"https://github\.com/'+re.escape(repo)+r'(?:\.git)?",\s*\.upToNextMinor\(from:\s*"'+re.escape(tag)+r'"\)\)'
 s,n=re.subn(pattern,'.package(path: "../'+name+'")',s)
 assert n==1,f"Unexpected {name} dependency"
engine.write_text(s)
s=bridge.read_text()
old='.package(url:"https://github.com/superuser404notfound/AetherEngine.git",exact:"7.87.0")'
assert s.count(old)==1
bridge.write_text(s.replace(old,'.package(path: "'+str(vendor/"AetherEngine")+'")'))
print("All five canonical packages pinned; SwiftPM graph is now local.",flush=True)
LOCALPACKAGES
cd "$base/tvos/AetherBridge"
'''
s=s.replace(a,x)
a='CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO COMPILER_INDEX_STORE_ENABLE=NO build'
assert s.count(a)==1
s=s.replace(a,'CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO COMPILER_INDEX_STORE_ENABLE=NO -showBuildTimingSummary build')
a='license="$(find "$dd/SourcePackages/checkouts" -maxdepth 2 -name LICENSE -ipath \'*AetherEngine*/LICENSE\' -print -quit)"'
assert s.count(a)==1
s=s.replace(a,'license="$vendor/AetherEngine/LICENSE"')
p.write_text(s,encoding="utf-8",newline="\n")

for rel in ["tvos/Info.plist","tvos/DaikiTopShelf.appex/Info.plist"]:
 p=root/rel
 if p.exists():
  v=plistlib.loads(p.read_bytes())
  assert v["CFBundleVersion"]=="12"
  v["CFBundleVersion"]="13"
  p.write_bytes(plistlib.dumps(v,sort_keys=False))
assert "clone" in (root/"tvos/build-aether.sh").read_text()
assert "resolvePackageDependencies" not in (root/"tvos/build-aether.sh").read_text()
print("Build13: private Google client provisioning and bounded shallow Aether dependencies")
