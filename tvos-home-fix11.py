from pathlib import Path
import plistlib,sys
root=Path("source")
def edit(name,old,new):
 p=root/name;s=p.read_text(encoding="utf-8")
 assert s.count(old)==1,(name,old[:90],s.count(old))
 p.write_text(s.replace(old,new,1),encoding="utf-8",newline="\n")
p=root/"src/ui/pages.rs"
s=p.read_text(encoding="utf-8")
a=s.index("fn tv_home(app:")
s=s[:a]+'''fn tv_home_rank(title:&str)->u8{
 let t=title.to_lowercase();
 if ["quick picks","top picks","recomendaciones","selecciones","para ti","for you"].iter().any(|k|t.contains(k)){0}
 else if ["listen again","speed dial","recently played","recientemente","vuelve a escuchar","volver a escuchar"].iter().any(|k|t.contains(k)){1}
 else if ["your mixes","made for you","tus mixes","mixes para ti"].iter().any(|k|t.contains(k)){2}
 else if ["station","radio","emisora"].iter().any(|k|t.contains(k)){3}
 else{4}
}
'''+s[a:]
a=s.index("fn tv_home(app:")
b=s.index("fn home(app:",a)
c=s[a:b]
c=c.replace('    let card_px = ((ui.available_width()-72.0)/4.5).clamp(150.0,260.0);','    // A single oversized discovery shelf followed by more compact square browsing rails.')
c=c.replace('    for (i,s) in h.shelves.iter().enumerate() {','    let mut shelves:Vec<_>=h.shelves.iter().enumerate().collect();\n    shelves.sort_by_key(|(_,s)|tv_home_rank(&s.title));\n    for (i,s) in shelves {')
c=c.replace('        let row=counts.len();counts.push(cards.len());','        let row=counts.len();counts.push(cards.len());\n        let hero=row==0 && tv_home_rank(&s.title)<=2;\n        let card_px=if hero{((ui.available_width()-66.)/4.2).clamp(175.,330.)}else{((ui.available_width()-90.)/6.1).clamp(120.,218.)};')
c=c.replace('        ui.add_space(22.0);','        ui.add_space(if row==0{12.0}else{25.0});')
c=c.replace('ui.label(RichText::new(home_label(&s.title)).font(theme::bold(24.0)).color(theme::text()));','ui.label(RichText::new(home_label(&s.title)).font(theme::bold(24.0)).color(theme::text_dim()));')
c=c.replace('widgets::tv_home_card(ui,c,card_px,selected&&col==cursor.col,selected&&cursor.pending&&col==cursor.col,&mut app.actions);','widgets::tv_home_card(ui,c,card_px,hero,selected&&col==cursor.col,selected&&cursor.pending&&col==cursor.col,&mut app.actions);')
s=s[:a]+c+s[b:]
p.write_text(s,encoding="utf-8",newline="\n")
p=root/"src/ui/widgets.rs"
s=p.read_text(encoding="utf-8")
a=s.index("pub(super) fn tv_home_card(");b=s.index("pub fn card_sized",a)
s=s[:a]+'''pub(super) fn tv_home_card(ui:&mut Ui,c:&Card,width:f32,hero:bool,selected:bool,jump:bool,acts:&mut Vec<Action>){
    let height=width+if hero{100.}else{58.};
    let (rect,resp)=ui.allocate_exact_size(vec2(width,height),Sense::click());
    if jump{resp.request_focus();resp.scroll_to_me(None);}
    let activate=|acts:&mut Vec<Action>|{acts.push(Action::Open(c.target.clone()));if matches!(&c.target,Target::Song(_)){acts.push(Action::OpenNowPlaying(true));}};
    if selected&&super::tv_navigation::take_home_activate(ui.ctx()){activate(acts);}
    if !ui.is_rect_visible(rect){return;}
    let resp=named(resp,&c.title);
    let img=if hero {Rect::from_min_size(rect.min+vec2(12.,12.),Vec2::splat(width-24.))}else{Rect::from_min_size(rect.min,Vec2::splat(width))};
    let radius=if c.round {img.width()*0.5}else{theme::card_radius().min(18.0)};
    if hero{
      let hash=c.title.bytes().fold(0u32,|h,x|h.wrapping_mul(31).wrapping_add(x as u32));
      let fill=[Color32::from_rgb(31,54,70),Color32::from_rgb(62,45,83),Color32::from_rgb(45,67,58),Color32::from_rgb(83,53,47),Color32::from_rgb(49,52,89)][hash as usize%5];
      ui.painter().rect_filled(rect,18.,fill);
    }
    match &c.target{
        Target::Album(id)|Target::Playlist(id)=>paint_list_cover(ui,img,&c.thumbs,id,radius,1.0),
        Target::Song(t)=>paint_song_cover_zoomed(ui,img,t,radius,1.0,(width*ui.ctx().pixels_per_point()) as u32),
        Target::Artist(_)=>paint_cover(ui,img,&c.thumbs,radius,1.0),
    }
    let target=if hero{rect}else{img};
    if selected{
        ui.painter().rect_stroke(target.shrink(1.0),if hero{18.}else{radius},egui::Stroke::new(2.0,Color32::WHITE),egui::StrokeKind::Inside);
        ui.ctx().data_mut(|d|d.insert_temp(egui::Id::new("tvos-painted-focus"),resp.id));
    }
    focus_ring(ui,&resp,target,if hero{18.}else{radius});
    let fg=if hero{Color32::WHITE}else{theme::text()};
    let tx=rect.left()+if hero{12.}else{0.};
    let w=width-if hero{24.}else{0.};
    let title=galley_wrapped(ui,&c.title,theme::semibold(if hero{20.}else{17.}),fg,w,if hero{2}else{1});
    let th=title.size().y;
    let y=img.bottom()+10.;
    galley_tipped(ui,pos2(tx,y),title,fg,&c.title);
    let dim=if hero{Color32::from_white_alpha(190)}else{theme::text_dim()};
    let subtitle=galley_wrapped(ui,&c.subtitle,theme::regular(if hero{15.}else{13.}),dim,w,if hero{2}else{1});
    galley_tipped(ui,pos2(tx,y+th+5.),subtitle,dim,&c.subtitle);
    if resp.clicked(){activate(acts);}
    right_click_menu(&resp).show(|ui|card_menu_contents(ui,c,false,None,acts));
}
'''+s[b:]
p.write_text(s,encoding="utf-8",newline="\n")
p=root/"src/ui/tv_navigation.rs"
s=p.read_text(encoding="utf-8")
s=s.replace('pub(super) fn header_button(_app:&mut App,ui:&mut Ui)->egui::Response{\n let (r,resp)=ui.allocate_exact_size(vec2(64.0,44.0),Sense::click());','''fn tv_section_title(app:&App)->&'static str{
 match &app.page{
   Page::Home|Page::ListenAgain(_)=>"Inicio",Page::Explore|Page::NewReleases|Page::Mood(_)=>"Novedades",
   Page::Library(_)=>"Biblioteca",Page::Search(_)=>"Buscar",Page::Settings=>"Ajustes",Page::Jam=>"Escuchar juntos",
   Page::Album(_)=>"Álbum",Page::Playlist(_)=>"Playlist",Page::Artist(_)=>"Artista",_=>"Daiki Music"
 }
}
pub(super) fn header_button(app:&mut App,ui:&mut Ui)->egui::Response{
 let label=tv_section_title(app);
 let title_width=label.chars().count() as f32*10.+79.;
 let (r,resp)=ui.allocate_exact_size(vec2(title_width.max(118.),40.),Sense::click());''',1)
s=s.replace('widgets::icon_at(ui,pos2(r.right()-13.0,r.center().y),icon::CHEVRON_DOWN,16.0,theme::text());','widgets::icon_at(ui,pos2(r.right()-14.0,r.center().y),icon::CHEVRON_LEFT,15.0,theme::text());\n ui.painter().text(pos2(r.left()+42.,r.center().y),Align2::LEFT_CENTER,label,theme::semibold(18.),theme::text());',1)
a=s.index('           ui.add_space(14.0);')
b=s.index('       });',a)
s=s[:a]+s[b:]
p.write_text(s,encoding="utf-8",newline="\n")
edit("src/ui/playback.rs","        self.start_current(at, true, start);\n    }","""        self.start_current(at, true, start);
        #[cfg(target_os = "tvos")]
        if !self.np_open && self.current().is_some() {
            self.set_np_open(true);
            self.queue_open=false;
            self.np_tab = super::NpTab::UpNext;
        }
    }""")
edit("src/ui/actions.rs","""            Action::OpenNowPlaying(open) => {
                if self.current().is_some() {
                    self.set_np_open(open);
                }
            }""","""            Action::OpenNowPlaying(open) => {
                if self.current().is_some() {
                    let was_open=self.np_open;
                    self.set_np_open(open);
                    if open && cfg!(target_os = "tvos") && !was_open {
                        self.queue_open=false;
                        self.np_tab=NpTab::UpNext;
                    }
                }
            }""")
p=root/"tvos/Info.plist";v=plistlib.loads(p.read_bytes());assert v["CFBundleVersion"]=="10";v["CFBundleVersion"]="11";p.write_bytes(plistlib.dumps(v,sort_keys=False))
if sys.platform=="darwin":
 p=root/"tvos/DaikiTopShelf.appex/Info.plist";v=plistlib.loads(p.read_bytes());assert v["CFBundleVersion"]=="10";v["CFBundleVersion"]="11";p.write_bytes(plistlib.dumps(v,sort_keys=False))
print("Build11: Apple TV Home hero/compact shelves and playback entry")

