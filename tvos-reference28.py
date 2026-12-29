#!/usr/bin/env python3
from pathlib import Path
import sys, shutil, plistlib
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("source")
repo=Path(__file__).resolve().parent
def edit(path,old,new):
    p=root/path
    s=p.read_text(encoding="utf-8")
    assert s.count(old)==1,(path,old,s.count(old))
    p.write_text(s.replace(old,new),encoding="utf-8")
a="src/aerilink.rs"
u="src/ui/aerilink.rs"
b="src/ui/native_browse.rs"
n="src/ui/tv_navigation.rs"
m="src/ui/mod.rs"
p=root/"src/aerilink/tv_remote_policy.rs"
p.parent.mkdir(exist_ok=True)
assert not p.exists()
shutil.copyfile(repo/"tv-remote-policy28.rs",p)
# Compile only in tvOS. Preserve original capabilities on other targets.
p=root/a
p.write_text(p.read_text(encoding="utf-8")+'\n#[cfg(target_os="tvos")]\n#[path="aerilink/tv_remote_policy.rs"] pub(crate) mod tv_remote_policy;\n',encoding="utf-8")
edit(a,'''    let mut caps = vec!["remote", "play", "speed", "come", "control"];
    caps.extend(Kind::ALL.into_iter().filter(|k| *k != Kind::Sources || known.1).map(Kind::key));''','''    #[cfg(target_os="tvos")]
    let caps = vec!["remote", "speed"];
    #[cfg(not(target_os="tvos"))]
    let caps = {
        let mut caps = vec!["remote", "play", "speed", "come", "control"];
        caps.extend(Kind::ALL.into_iter().filter(|k| *k != Kind::Sources || known.1).map(Kind::key));
        caps
    };''')
edit(a,'''    let t = said.remove("t")?;
    let n = said.get("n").and_then(Value::as_u64);
    match t.as_str()? {''','''    let t = said.remove("t")?;
    let n = said.get("n").and_then(Value::as_u64);
    #[cfg(target_os="tvos")]
    if !tv_remote_policy::allows_message(t.as_str()?, said.contains_key("items")) {return None;}
    match t.as_str()? {''')
edit(a,'''        "cmd" if caps.remote => {
            let n = n?;
            Some(cmd''','''        "cmd" if caps.remote => {
            let n = n?;
            #[cfg(target_os="tvos")]
            {
                let kind=said.get("k").and_then(Value::as_str).unwrap_or_default();
                let moved=said.get("moved").is_some_and(|v|v.as_bool()!=Some(false));
                if !tv_remote_policy::allows_command(kind,moved){return Some(Ask::Bad{n});}
            }
            Some(cmd''')
edit(u,'#[cfg(debug_assertions)]\nfn fixed_code()', '#[cfg(all(debug_assertions,not(target_os="tvos")))]\nfn fixed_code()')
edit(u,'#[cfg(not(debug_assertions))]\nfn fixed_code()', '#[cfg(any(not(debug_assertions),target_os="tvos"))]\nfn fixed_code()')
edit(u,'''    pub(super) fn new_code(&self) {
        self.link.new_code();
    }''','''    pub(super) fn new_code(&self) {
        self.link.new_code();
    }
    #[cfg(target_os="tvos")]
    pub(super) fn tv_link_running(&self)->bool {self.link.is_running()}
    #[cfg(target_os="tvos")]
    pub(super) fn tv_link_phones(&self)->Vec<crate::aerilink::PhoneInfo> {self.link.phones()}
    #[cfg(target_os="tvos")]
    pub(super) fn tv_drop_code(&self) {self.link.drop_code()}''')
edit(u,'''    fn forget_phone(&mut self, id: &str) {''','''    #[cfg(target_os="tvos")]
    pub(super) fn tv_forget_phone(&mut self,id:&str){self.forget_phone(id);}
    fn forget_phone(&mut self, id: &str) {''')
edit(u,'''    fn on_phone(&mut self, serial: u64, ask: Ask) {
        let now''','''    fn on_phone(&mut self, serial: u64, ask: Ask) {
        #[cfg(target_os="tvos")]
        if !matches!(&ask, Ask::Cmd{cmd:Cmd::Play|Cmd::Pause{moved:false}|Cmd::Next|Cmd::Prev|Cmd::Seek(_)|Cmd::Jump{..},..}|Ask::Bad{..}|Ask::Queue){return;}
        let now''')
edit(u,'''            Cmd::Next => self.next(),
            Cmd::Prev => {
                self.prev();
                // It went back to the start of the song.
                if !guest && !self.buffering && self.queue.index.is_some() {
                    self.phones.settle(None, Some(Duration::ZERO));
                }
            }''','''            #[cfg(not(target_os="tvos"))]
            Cmd::Next => self.next(),
            #[cfg(not(target_os="tvos"))]
            Cmd::Prev => {
                self.prev();
                // It went back to the start of the song.
                if !guest && !self.buffering && self.queue.index.is_some() {
                    self.phones.settle(None, Some(Duration::ZERO));
                }
            }
            #[cfg(target_os="tvos")]
            Cmd::Next => {
                if guest {return Err("jam");}
                let target=crate::aerilink::tv_remote_policy::next_index(self.queue.index,self.queue.entries.len()).ok_or("empty")?;
                self.apply(Action::QueueJump(target));
            }
            #[cfg(target_os="tvos")]
            Cmd::Prev => {
                if guest {return Err("jam");}
                use crate::aerilink::tv_remote_policy::{previous,Previous};
                let target=previous(self.queue.index,self.queue.entries.len(),self.audio.status.position_smooth().as_millis() as u64).ok_or("empty")?;
                match target{
                    Previous::Restart=>{self.apply(Action::Seek(0.0));self.phones.settle(None,Some(Duration::ZERO));}
                    Previous::Jump(index)=>self.apply(Action::QueueJump(index)),
                }
            }''')
# Expose the existing opt-in account settings in the actual tvOS settings route.
edit(n,'enum SettingAction{Page(u8),Back,Google,','enum SettingAction{Page(u8),Back,LinkToggle,LinkPair,Google,')
edit(n,'fn yes(b:bool)->String', '''pub(super) fn link_settings_open(app:&App,ctx:&egui::Context)->bool{app.settings_open&&settings_cursor(ctx).page==5}
pub(super) fn close_link_settings(ctx:&egui::Context){set_settings(ctx,SettingCursor{page:0,index:4,pending:true});}
fn yes(b:bool)->String''')
edit(n,'  _=>vec![row("Cuenta y biblioteca"','''  5=>vec![row("Volver",String::new(),SettingAction::Back),row("Control desde iPhone",yes(app.link_enabled),SettingAction::LinkToggle),row("Vincular iPhone","Código de seis dígitos".into(),SettingAction::LinkPair)],
  _=>vec![row("Cuenta y biblioteca"''')
edit(n,'row("Cerrar ajustes",String::new(),SettingAction::Close)','row("Control desde iPhone",yes(app.link_enabled),SettingAction::Page(5)),row("Cerrar ajustes",String::new(),SettingAction::Close)')
edit(n,'4=>"Apariencia",_=>"Ajustes"','4=>"Apariencia",5=>"Control desde iPhone",_=>"Ajustes"')
edit(n,'   Close=>app.settings_open=false,','''   Close=>app.settings_open=false,
   LinkToggle=>{app.link_enabled=!app.link_enabled;if !app.link_enabled{app.phones.tv_drop_code();app.dialog=None;}},
   LinkPair=>{if app.link_enabled&&app.phones.tv_link_running(){app.phones.new_code();app.dialog=Some(super::Dialog::PairPhone);}},''')
edit(b,'enum Intent { Menu,','enum Intent { LinkBack, LinkToggle, LinkPair, LinkCloseCode, LinkForgetAsk(String), LinkForgetConfirm(String), LinkForgetCancel, LinkNoop, Menu,')
edit(b,'        Intent::Menu=>super::tv_navigation::show_menu(ctx),','''        i @ (Intent::LinkBack|Intent::LinkToggle|Intent::LinkPair|Intent::LinkCloseCode|Intent::LinkForgetAsk(_)|Intent::LinkForgetConfirm(_)|Intent::LinkForgetCancel|Intent::LinkNoop)=>perform_link(app,ctx,i),
        Intent::Menu=>super::tv_navigation::show_menu(ctx),''')
edit(b,'    let show=supported(&app.page)', '''    let link_screen=link_screen_active(app,ctx);
    let link_was=ctx.data(|d|d.get_temp::<bool>(key.with("link-screen"))).unwrap_or(false);
    if link_was&&!link_screen{
        if matches!(app.dialog,Some(super::Dialog::PairPhone)){app.dialog=None;app.phones.tv_drop_code();}
        ctx.data_mut(|d|{d.remove::<String>(link_pending());});
    }
    ctx.data_mut(|d|d.insert_temp(key.with("link-screen"),link_screen));
    let show=link_screen||supported(&app.page)''')
edit(b,'    super::google_tv::ensure(app.backend.data_dir(),ctx);','    if !link_screen{super::google_tv::ensure(app.backend.data_dir(),ctx);}')
edit(b,'        let(data,intents)=build(app);','        let(data,intents)=if link_screen{link_build(app,ctx)}else{build(app)};')
p=root/b
p.write_text(p.read_text(encoding="utf-8")+"\n"+(repo/"native-link28.rs").read_text(encoding="utf-8").replace("fn link_screen_active(","pub(super) fn link_screen_active("),encoding="utf-8")
edit(m,'        self.draw_dialog(&ctx);','''        #[cfg(not(target_os="tvos"))]
        self.draw_dialog(&ctx);
        #[cfg(target_os="tvos")]
        if !(native_browse::owns_input()&&native_browse::link_screen_active(self,&ctx)&&matches!(self.dialog,Some(Dialog::PairPhone))){self.draw_dialog(&ctx);}''')
edit("tvos/native-media.m",(repo/"native-browse27.m").read_text(encoding="utf-8"),(repo/"native-browse28.m").read_text(encoding="utf-8"))
for p in (root/"tvos").rglob("*.plist"):
    try: data=plistlib.loads(p.read_bytes())
    except Exception: continue
    if str(data.get("CFBundleVersion"))=="27":
        data["CFBundleVersion"]="28";p.write_bytes(plistlib.dumps(data))
print("V28 secure opt-in remote integrated")
