from pathlib import Path
import plistlib
root=Path("source")
def edit(rel, changes):
 p=root/rel
 s=p.read_text(encoding="utf-8")
 for old,new in changes:
  count=s.count(old)
  assert count==1,(rel,old[:80],count)
  s=s.replace(old,new,1)
 p.write_text(s,encoding="utf-8",newline="\n")
nav="src/ui/tv_navigation.rs"
# Native menu follows the observed top-left, compact, adaptive material.
edit("tvos/native-media.m",[
 ('[panel.centerYAnchor constraintEqualToAnchor:self.view.centerYAnchor],','[panel.topAnchor constraintEqualToAnchor:self.view.safeAreaLayoutGuide.topAnchor constant:16],'),
 ('[panel.widthAnchor constraintEqualToConstant:330],','[panel.widthAnchor constraintEqualToConstant:360],'),
 ('config.baseForegroundColor=UIColor.whiteColor;','config.baseForegroundColor=UIColor.labelColor;'),
 ('NSArray *names=@[@"Buscar",@"Inicio",@"Novedades",@"Biblioteca",@"En reproducción",@"Ajustes"];','NSArray *names=@[@"Buscar",@"Inicio",@"Novedades",@"A cantar",@"Vídeos musicales",@"Radio",@"Biblioteca",@"En reproducción",@"Ajustes"];'),
 ('NSArray *symbols=@[@"magnifyingglass",@"house",@"sparkles",@"music.note.list",@"play.circle",@"gearshape"];','NSArray *symbols=@[@"magnifyingglass",@"house",@"sparkles",@"mic",@"play.tv",@"radio",@"music.note.list",@"play.circle",@"gearshape"];'),
 ('stack.axis=UILayoutConstraintAxisVertical; stack.spacing=8;stack.translatesAutoresizingMaskIntoConstraints=NO;','stack.axis=UILayoutConstraintAxisVertical; stack.spacing=5;stack.translatesAutoresizingMaskIntoConstraints=NO;'),
 ('NSMutableArray *buttons=[NSMutableArray array];','NSMutableArray *buttons=[NSMutableArray array];\n    UILabel *brand=[UILabel new];brand.text=@"Daiki Music";brand.textColor=UIColor.labelColor;brand.font=[UIFont preferredFontForTextStyle:UIFontTextStyleHeadline];brand.textAlignment=NSTextAlignmentCenter;[stack addArrangedSubview:brand];')
])
# The three extra sections intentionally use genuine original-source searches:
# no simulated Apple Music catalog, fake radio stations or chart data.
edit(nav,[
 ('let idx=if app.np_open{4}else if app.settings_open{5}else{match &app.page{Page::Search(_)=>0,Page::Home=>1,Page::Explore=>2,Page::Library(_)=>3,_=>1}};',
  'let idx=if app.np_open{7}else if app.settings_open{8}else{match &app.page{Page::Search(q) if q=="karaoke canciones"=>3,Page::Search(q) if q=="vídeos musicales"=>4,Page::Search(q) if q=="radio música"=>5,Page::Search(_)=>0,Page::Home=>1,Page::Explore=>2,Page::Library(_)=>6,_=>1}};'),
 ('let choice=match result{1=>Some(Choice::Search),2=>Some(Choice::Page(Page::Home)),3=>Some(Choice::Page(Page::Explore)),4=>Some(Choice::Page(Page::Library(LibTab::Playlists))),5=>Some(Choice::Playing),6=>Some(Choice::Page(Page::Settings)),_=>None};',
  'let choice=match result{1=>Some(Choice::Search),2=>Some(Choice::Page(Page::Home)),3=>Some(Choice::Page(Page::Explore)),4=>Some(Choice::Page(Page::Search("karaoke canciones".into()))),5=>Some(Choice::Page(Page::Search("vídeos musicales".into()))),6=>Some(Choice::Page(Page::Search("radio música".into()))),7=>Some(Choice::Page(Page::Library(LibTab::Playlists))),8=>Some(Choice::Playing),9=>Some(Choice::Page(Page::Settings)),_=>None};\n       if let Some(Choice::Page(Page::Search(q)))=&choice{app.search_text=q.clone();}'),
 ('Page::Library(_)=>"Biblioteca",Page::Search(_)=>"Buscar",','Page::Library(_)=>"Biblioteca",Page::Search(q) if q=="karaoke canciones"=>"A cantar",Page::Search(q) if q=="vídeos musicales"=>"Vídeos musicales",Page::Search(q) if q=="radio música"=>"Radio",Page::Search(_)=>"Buscar",'),
 ('if resp.clicked(){if t==tab{app.refresh();}else{app.page=Page::Library(t);app.page_loaded();}}','if (resp.gained_focus()||resp.clicked())&&t!=tab{app.page=Page::Library(t);app.page_loaded();}'),
 # Keep Now Playing body, wallpaper, cover, lyrics and audio untouched.
 ('let panel=Rect::from_min_max(pos2(r.left(),r.bottom()-168.),pos2(r.right(),r.bottom()-12.));','let panel=Rect::from_min_max(pos2(r.left(),area.bottom()-area.height()*0.24),pos2(r.right(),area.bottom()-area.height()*0.03));'),
 ('let center=|x:f32,y:f32|pos2(panel.left()+panel.width()*x,panel.top()+y);','let center=|x:f32,y:f32|pos2(panel.left()+panel.width()*x,panel.top()+panel.height()*(y/156.));'),
 ('let bar=Rect::from_min_max(pos2(panel.left()+52.,panel.top()+64.),pos2(panel.right()-52.,panel.top()+72.));','let bsel=lyric_zone(ui.ctx())==LyricZone::Controls(7);\n    let (xl,xr,y,h)=crate::tvos_layout::reference_timeline_v21(area.width(),area.height(),bsel);\n    let bar=Rect::from_min_max(pos2(area.left()+xl,area.top()+y-h/2.),pos2(area.left()+xr,area.top()+y+h/2.));'),
 ('let bsel=lyric_zone(ui.ctx())==LyricZone::Controls(7);\n    let br=','let br='),
 ('if bsel{ui.painter().circle_filled(pos2(bar.left()+bar.width()*frac,bar.center().y),7.,Color32::WHITE);}','let marker=bar.left()+bar.width()*frac;\n    if bsel{ui.painter().line_segment([pos2(marker,bar.top()-1.),pos2(marker,bar.bottom()+1.)],egui::Stroke::new(2.,Color32::WHITE));}'),
 ('format!("{:02}:{:02}",v.max(0.) as u32/60,v.max(0.) as u32%60)','format!("{}:{:02}",v.max(0.) as u32/60,v.max(0.) as u32%60)'),
 ('ui.painter().text(pos2(bar.left(),bar.bottom()+6.),Align2::LEFT_TOP,time(shown),theme::regular(13.),theme::text_dim());','let elapsed_x=marker.clamp(bar.left()+18.,bar.right()-52.);\n    ui.painter().text(pos2(elapsed_x,bar.bottom()+5.),Align2::CENTER_TOP,time(shown),theme::regular(13.),Color32::from_white_alpha(if bsel{255}else{200}));'),
])
# Pure geometry test: measured timeline spans ~92% and sits at 84% of the visible height.
p=root/"src/tvos_layout.rs"
s=p.read_text(encoding="utf-8")
assert "reference_timeline_v21" not in s
s+='''\n/// tvOS reference: elapsed follows playhead; focus increases line height.\npub fn reference_timeline_v21(w:f32,h:f32,focused:bool)->(f32,f32,f32,f32){\n (w*0.042,w*0.958,h*0.84,h*if focused{0.014}else{0.007})\n}\n#[cfg(test)] mod reference21_tests {use super::*;#[test]fn timeline_geometry(){for(w,h)in[(960.,540.),(1280.,720.),(1920.,1080.),(3840.,2160.)]{let(l,r,y,t)=reference_timeline_v21(w,h,false);let(_,_,_,active)=reference_timeline_v21(w,h,true);assert!(((r-l)/w-0.916).abs()<0.001);assert!((y/h-0.84).abs()<0.001);assert!(active>t&&l>0.&&r<w);}}}\n'''
p.write_text(s,encoding="utf-8",newline="\n")
# More complete category grid (queries use existing search engine).
p=root/"src/ui/pages.rs"
s=p.read_text(encoding="utf-8")
start=s.index('      let categories=[("Pop","pop music"')
end=s.index('];',start)+2
old=s[start:end]
assert 'let width=' not in old
items=[("DJ Mixes","dj mixes",(36,145,93)),("Éxitos","éxitos música",(220,163,20)),("Charts","charts música",(140,151,25)),("Hip-hop/rap","hip hop music",(55,83,168)),("Latinoamérica","música latinoamericana",(230,66,92)),("Pop latino","pop latino",(185,61,129)),("Urbano latino","urbano latino",(174,32,83)),("Pop","pop music",(100,53,130)),("Rock","rock music",(127,56,46)),("Electrónica","electronic music",(42,105,102)),("Jazz","jazz music",(22,132,146)),("Indie","indie music",(43,139,102)),("Metal","metal music",(153,55,54)),("Rock clásico","classic rock",(169,69,40)),("Concentración","focus music",(97,72,33)),("Motivación","motivational music",(121,32,65)),("R&B","rhythm and blues",(110,57,93)),("Décadas","music decades",(183,150,55)),("K-pop","k pop music",(183,40,141)),("Clásica","música clásica",(109,90,52)),("Cine, TV y teatro","film soundtrack",(106,65,177)),("Radio","radio música",(208,36,65)),("Música cristiana","música cristiana",(22,139,141)),("Relajación","relaxing music",(43,82,109))]
new='      let categories=['+','.join('("'+name+'","'+q+'",Color32::from_rgb('+','.join(map(str,rgb))+'))' for name,q,rgb in items)+'];'
s=s[:start]+new+s[end:]
anchor="let (r,response)=ui.allocate_exact_size(vec2(width,108.),Sense::click());"
assert s.count(anchor)==1
s=s.replace(anchor,"let (r,response)=ui.allocate_exact_size(vec2(width,width*0.56),Sense::click());",1)
p.write_text(s,encoding="utf-8",newline="\n")
edit("src/ui/pages.rs",[
 ('    let rows=Rows::new(app,now);\n    if library{','''    let reference_section=match q{"karaoke canciones"=>Some("A cantar"),"vídeos musicales"=>Some("Vídeos musicales"),"radio música"=>Some("Radio"),_=>None};
    if let Some(title)=reference_section{
      ui.label(RichText::new(title).font(theme::bold(30.)));ui.add_space(12.);
      let options=match title{
       "A cantar"=>[("Éxitos para cantar","karaoke éxitos"),("Por género","karaoke pop latino"),("Clásicos","karaoke clásicos"),("Por artista","karaoke artistas")],
       "Vídeos musicales"=>[("Novedades","nuevos vídeos musicales"),("Pop","vídeos musicales pop"),("Latinoamérica","vídeos musicales latinos"),("En vivo","actuaciones musicales en vivo")],
       _=>[("Mezclas","radio mix música"),("Pop","radio pop"),("Latina","radio latina"),("Relajación","radio relajante")],
      };
      ui.horizontal_wrapped(|ui|{for(label,query)in options{if pill(ui,label,None,false).clicked(){app.search_text=query.into();app.actions.push(Action::Go(Page::Search(query.into())));}}});
      ui.add_space(18.);
    }
    let rows=Rows::new(app,now);
    if library{'''),
 ('      ui.horizontal_wrapped(|ui|{for c in cards.iter().take(10){widgets::tv_home_card(ui,c,width,false,false,false,false,&mut app.actions);}});','''      if reference_section.is_some(){
        egui::ScrollArea::horizontal().id_salt(("reference21-section",title)).show(ui,|ui|{ui.horizontal(|ui|{for c in cards.iter(){widgets::tv_home_card(ui,c,width,false,false,false,false,&mut app.actions);}});});
      }else{
        ui.horizontal_wrapped(|ui|{for c in cards.iter().take(10){widgets::tv_home_card(ui,c,width,false,false,false,false,&mut app.actions);}});
      }''')
])

for p in (root/"tvos").rglob("*.plist"):
 try:d=plistlib.loads(p.read_bytes())
 except Exception:continue
 if d.get("CFBundleVersion")=="20":
  d["CFBundleVersion"]="21";p.write_bytes(plistlib.dumps(d))
print("V21 reference geometry, native menu and source-backed category routes applied.")
