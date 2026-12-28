from pathlib import Path
import plistlib
root=Path("source")
p=root/"src/ui/pages.rs"
s=p.read_text(encoding="utf-8")
a=s.index("    let connected=super::google_tv::connected();\n    let personal=super::google_tv::personal_shelves();")
b=s.index("if !connected{shelves.sort_by_key(|(_,s)|tv_home_rank(&s.title));}",a)+len("if !connected{shelves.sort_by_key(|(_,s)|tv_home_rank(&s.title));}")
s=s[:a]+'''    // Original Aeri Home: preserve service shelf order and continuation.
    // Google library authorization is distinct from an authenticated Aeri Home.
    if super::google_tv::connected() && !app.logged_in {
        ui.label(RichText::new("Google: biblioteca conectada. Inicio muestra el feed público de Aeri hasta autorizar su sesión original.").color(theme::text_dim()));
    }
    if app.home.as_ref().is_none_or(|h|app.home_loading&&h.shelves.is_empty()){placeholder(app,ui,now,3,CARD);return;}
    let rows=Rows::new(app,now);
    let cursor=super::tv_navigation::home_cursor(ui.ctx());
    let mut counts=Vec::new();
    let shelves:Vec<(usize,&crate::model::Shelf)>=app.home.as_ref().map(|h|h.shelves.iter().enumerate().collect()).unwrap_or_default();'''+s[b:]
old="if !connected && app.home.as_ref().is_some_and(|h|h.loading_more.is_some())"
assert s.count(old)==1
s=s.replace(old,"if app.home.as_ref().is_some_and(|h|h.loading_more.is_some())")
p.write_text(s,encoding="utf-8")
for p in [root/"tvos/Info.plist",root/"tvos/DaikiTopShelf.appex/Info.plist"]:
 if p.exists():
  d=plistlib.loads(p.read_bytes());assert d["CFBundleVersion"]=="17";d["CFBundleVersion"]="18";p.write_bytes(plistlib.dumps(d))
print("Original Aeri feed restored, public feed labelled when not authenticated.")
