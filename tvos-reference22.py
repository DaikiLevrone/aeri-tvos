from pathlib import Path
import plistlib
root=Path("source")
def edit(rel,changes):
 p=root/rel
 s=p.read_text(encoding="utf-8")
 for old,new in changes:
  n=s.count(old)
  assert n==1,(rel,old[:90],n)
  s=s.replace(old,new,1)
 p.write_text(s,encoding="utf-8",newline="\n")

# Real 2026-12-28 Apple TV reference: the menu begins near 2.8% of
# screen width and 3.3% of height, not below the underlying header.
# The content remains visible under the native system material.
edit("tvos/native-media.m",[
 ('self.view.backgroundColor=[UIColor colorWithWhite:0 alpha:0.11];','self.view.backgroundColor=[UIColor colorWithWhite:0 alpha:0.23];'),
 ('[panel.leadingAnchor constraintEqualToAnchor:self.view.safeAreaLayoutGuide.leadingAnchor constant:16],','[panel.leadingAnchor constraintEqualToAnchor:self.view.leadingAnchor constant:36],'),
 ('[panel.topAnchor constraintEqualToAnchor:self.view.safeAreaLayoutGuide.topAnchor constant:16],','[panel.topAnchor constraintEqualToAnchor:self.view.topAnchor constant:36],'),
 ('panel.layer.cornerRadius=34;','panel.layer.cornerRadius=38;'),
 ('UILabel *brand=[UILabel new];brand.text=@"Daiki Music";brand.textColor=UIColor.labelColor;brand.font=[UIFont preferredFontForTextStyle:UIFontTextStyleHeadline];brand.textAlignment=NSTextAlignmentCenter;[stack addArrangedSubview:brand];','''UIStackView *profile=[[UIStackView alloc] init];profile.axis=UILayoutConstraintAxisHorizontal;profile.alignment=UIStackViewAlignmentCenter;profile.spacing=9;
    UIImageView *mark=[[UIImageView alloc] initWithImage:[UIImage systemImageNamed:@"person.crop.circle.fill"]];mark.tintColor=UIColor.labelColor;[mark.widthAnchor constraintEqualToConstant:30].active=YES;[mark.heightAnchor constraintEqualToConstant:30].active=YES;
    UILabel *brand=[UILabel new];brand.text=@"Daiki Music";brand.textColor=UIColor.labelColor;brand.font=[UIFont systemFontOfSize:22 weight:UIFontWeightSemibold];brand.numberOfLines=1;[brand setContentCompressionResistancePriority:UILayoutPriorityDefaultLow forAxis:UILayoutConstraintAxisHorizontal];
    UILabel *clock=[UILabel new];NSDateFormatter *clockFormat=[NSDateFormatter new];clockFormat.dateStyle=NSDateFormatterNoStyle;clockFormat.timeStyle=NSDateFormatterShortStyle;clock.text=[clockFormat stringFromDate:NSDate.date];clock.font=[UIFont systemFontOfSize:20];clock.textColor=UIColor.secondaryLabelColor;
    [profile addArrangedSubview:mark];[profile addArrangedSubview:brand];[profile addArrangedSubview:[UIView new]];[profile addArrangedSubview:clock];[profile.heightAnchor constraintEqualToConstant:48].active=YES;[stack addArrangedSubview:profile];'''),
 ('config.title=names[i];config.image=[UIImage systemImageNamed:symbols[i]];','''config.attributedTitle=[[NSAttributedString alloc] initWithString:names[i] attributes:@{NSFontAttributeName:[UIFont systemFontOfSize:24 weight:UIFontWeightMedium]}];config.image=[UIImage systemImageNamed:symbols[i] withConfiguration:[UIImageSymbolConfiguration configurationWithPointSize:25 weight:UIImageSymbolWeightRegular]];'''),
 ('config.imagePadding=16;config.contentInsets=NSDirectionalEdgeInsetsMake(12,18,12,18);','config.imagePadding=11;config.contentInsets=NSDirectionalEdgeInsetsMake(9,12,9,12);'),
 ('button.configuration=config;button.contentHorizontalAlignment=UIControlContentHorizontalAlignmentLeading;','button.configuration=config;button.titleLabel.numberOfLines=1;button.titleLabel.adjustsFontSizeToFitWidth=YES;button.titleLabel.minimumScaleFactor=0.78;button.contentHorizontalAlignment=UIControlContentHorizontalAlignmentLeading;'),
 ('[stack.topAnchor constraintEqualToAnchor:panel.contentView.topAnchor constant:22],','[stack.topAnchor constraintEqualToAnchor:panel.contentView.topAnchor constant:15],'),
 ('[stack.bottomAnchor constraintEqualToAnchor:panel.contentView.bottomAnchor constant:-22]','[stack.bottomAnchor constraintEqualToAnchor:panel.contentView.bottomAnchor constant:-15]')
])
nav="src/ui/tv_navigation.rs"
# While the native drawer is open, do not paint a second active pill behind it.
edit(nav,[(' let pill=r.with_min_x(r.left()+h*0.66);',' let menu_visible=ui.ctx().data(|d|d.get_temp::<bool>(menu_id()).unwrap_or(false));\n if menu_visible{return resp;}\n let pill=r.with_min_x(r.left()+h*0.66);')])
# In-line Siri Remote focused keyboard, rather than automatically presenting
# an alert plus the system full-screen keyboard. The explicit iPhone/voice
# button keeps the original UIKit text field as an accessibility alternative.
p=root/nav
s=p.read_text(encoding="utf-8")
a=s.index("fn search_header(app:&mut App,ui:&mut Ui){")
b=s.index("enum Choice{Page(Page),Playing,Search}",a)
s=s[:a]+r'''fn search_header(app:&mut App,ui:&mut Ui){
 let mut bytes=[0u8;1024];let n=unsafe{daiki_search_take(bytes.as_mut_ptr(),bytes.len())};
 let pending=Id::new("daiki-search22-debounce");
 if n!=0{ui.ctx().data_mut(|d|d.remove::<bool>(Id::new("daiki-search-pending")));}
 if n>0&&n as usize<=bytes.len(){if let Ok(q)=std::str::from_utf8(&bytes[..n as usize]){
   app.search_text=q.trim().to_owned(); app.actions.push(Action::Go(Page::Search(app.search_text.clone())));
 }}
 let section=matches!(&app.page,Page::Search(q) if q=="karaoke canciones"||q=="vídeos musicales"||q=="radio música");
 if section{header_button(app,ui);return;}
 let initial=std::mem::take(&mut app.search_refocus);
 let mut changed=false;let mut native=false;
 ui.horizontal(|ui|{
   header_button(app,ui);ui.add_space(12.);
   let (r,resp)=ui.allocate_exact_size(vec2((ui.available_width()-205.).max(160.),48.),Sense::click());
   let fg=if resp.has_focus(){Color32::from_gray(22)}else{theme::text()};
   ui.painter().rect_filled(r,24.,if resp.has_focus(){Color32::from_gray(238)}else{theme::glass(0.11)});
   if resp.has_focus(){ui.ctx().data_mut(|d|d.insert_temp(Id::new("tvos-painted-focus"),resp.id));}
   widgets::icon_at(ui,pos2(r.left()+22.,r.center().y),icon::SEARCH,19.,fg);
   let label=if app.search_text.trim().is_empty(){"Artistas, canciones, letras y más"}else{&app.search_text};
   let g=widgets::galley_wrapped(ui,label,theme::semibold(21.),fg,r.width()-60.,1);
   ui.painter().galley(pos2(r.left()+42.,r.center().y-g.size().y/2.),g,fg);
   if resp.clicked(){native=true;}
   if widgets::pill(ui,"Teclado del iPhone",None,false).clicked(){native=true;}
 });
 ui.add_space(11.);
 let keys:Vec<char>=" abcdefghijklmnñopqrstuvwxyz⌫".chars().collect();
 ui.horizontal_wrapped(|ui|{
   ui.spacing_mut().item_spacing.x=3.;
   let w=((ui.available_width()-3.*(keys.len() as f32-1.))/keys.len() as f32).clamp(17.,58.);
   for c in keys {
      let (r,resp)=ui.allocate_exact_size(vec2(w,41.),Sense::click());
      if initial&&c=='a'{resp.request_focus();}
      let focused=resp.has_focus();
      if focused{ui.painter().rect_filled(r,13.,Color32::from_gray(238));ui.ctx().data_mut(|d|d.insert_temp(Id::new("tvos-painted-focus"),resp.id));}
      let label=if c==' '{"␣".to_owned()}else{c.to_string()};
      ui.painter().text(r.center(),Align2::CENTER_CENTER,label,theme::semibold(22.),if focused{Color32::from_gray(25)}else{theme::text()});
      if resp.clicked(){if c=='⌫'{app.search_text.pop();}else if app.search_text.chars().count()<240{app.search_text.push(c);}changed=true;}
   }
 });
 if changed{let now=ui.input(|i|i.time);ui.ctx().data_mut(|d|d.insert_temp(pending,now+0.38));}
 let due=ui.ctx().data(|d|d.get_temp::<f64>(pending));
 if let Some(due)=due{let now=ui.input(|i|i.time);if now>=due{ui.ctx().data_mut(|d|d.remove::<f64>(pending));app.actions.push(Action::Go(Page::Search(app.search_text.trim().to_owned())));}else{ui.ctx().request_repaint_after(std::time::Duration::from_millis(((due-now)*1000.) as u64+1));}}
 if native{
  if let Ok(q)=std::ffi::CString::new(app.search_text.as_str()){ui.ctx().data_mut(|d|d.insert_temp(Id::new("daiki-search-pending"),true));unsafe{daiki_search_open(q.as_ptr());}}
 }
 if ui.ctx().data(|d|d.get_temp::<bool>(Id::new("daiki-search-pending")).unwrap_or(false)){ui.ctx().request_repaint_after(std::time::Duration::from_millis(120));}
 ui.add_space(9.);
}

'''+s[b:]
p.write_text(s,encoding="utf-8",newline="\n")

# Category rails keep the original search actions; the visual tiles use real
# matching artwork when available in the current authenticated source, with
# neutral original genre illustrations when no matching cover is available.
edit("src/ui/pages.rs",[
 ('    let mut library=ui.ctx().data(|d|d.get_temp::<bool>(library_id)).unwrap_or(false)&&super::google_tv::connected();','    let section=matches!(q,"karaoke canciones"|"vídeos musicales"|"radio música");\n    let mut library=!section&&ui.ctx().data(|d|d.get_temp::<bool>(library_id)).unwrap_or(false)&&super::google_tv::connected();'),
 ('    ui.horizontal(|ui|{\n      if pill(ui,"Catálogo",None,!library).clicked(){library=false;}','    if !section {ui.horizontal(|ui|{\n      if pill(ui,"Catálogo",None,!library).clicked(){library=false;}'),
 ('      if super::google_tv::connected()&&pill(ui,"Tu biblioteca",None,library).clicked(){library=true;}\n    });','      if super::google_tv::connected()&&pill(ui,"Tu biblioteca",None,library).clicked(){library=true;}\n    });}'),
 ('      let width=((ui.available_width()-45.)/4.).clamp(130.,360.);','      let category_shelves=if app.logged_in{app.home.as_ref().map(|h|h.shelves.clone()).unwrap_or_default()}else{super::google_tv::account_shelves()};\n      let width=((ui.available_width()-45.)/4.).clamp(130.,360.);'),
 ('        ui.painter().rect_filled(r,14.,color);','''        ui.painter().rect_filled(r,14.,color);
        let terms:Vec<String>=title.to_lowercase().split_whitespace().filter(|x|x.chars().count()>3).map(str::to_owned).collect();
        let found=category_shelves.iter().find_map(|s|{
           let shelf=s.title.to_lowercase();
           if let ShelfKind::Cards(cards)=&s.kind {
              cards.iter().find(|c|!c.thumbs.is_empty()&&terms.iter().any(|t|shelf.contains(t)||c.title.to_lowercase().contains(t)))
           }else{None}
        });
        if let Some(card)=found{
          widgets::paint_cover(ui,r,&card.thumbs,14.,1.0);
          ui.painter().rect_filled(r,14.,Color32::from_rgba_unmultiplied(color.r(),color.g(),color.b(),118));
        }else{
          let draw=ui.painter().with_clip_rect(r.shrink(3.));
          draw.circle_filled(r.right_center()-vec2(r.width()*0.23,0.),r.height()*0.41,Color32::from_white_alpha(35));
          draw.circle_stroke(r.right_center()-vec2(r.width()*0.23,0.),r.height()*0.29,egui::Stroke::new(5.,Color32::from_white_alpha(65)));
          widgets::icon_at(ui,r.right_center()-vec2(r.width()*0.23,0.),icon::MUSIC,r.height()*0.44,Color32::from_white_alpha(185));
        }
        let label_scrim=Rect::from_min_max(pos2(r.left(),r.bottom()-r.height()*0.34),r.right_bottom());
        ui.painter().rect_filled(label_scrim,egui::CornerRadius{nw:0,ne:0,sw:14,se:14},Color32::from_black_alpha(96));'''),
])
# Keep source-authenticated discovery exactly as-is. The Google-only fallback
# is library content, never claimed as the original YouTube Music FYP.
edit("src/ui/pages.rs",[
 ('        ui.label(RichText::new("Tu biblioteca · Google").font(theme::semibold(24.)).color(theme::text()));\n        ui.label(RichText::new("El feed original de YouTube Music necesita su sesión original; estas son tus playlists y favoritos reales.").color(theme::text_dim()));',
  '        ui.horizontal(|ui|{ui.label(RichText::new("Tu biblioteca").font(theme::semibold(24.)).color(theme::text()));ui.label(RichText::new("Google conectado · sin feed original").font(theme::regular(14.)).color(theme::text_dim()));});')
])
for p in (root/"tvos").rglob("*.plist"):
 try:d=plistlib.loads(p.read_bytes())
 except Exception:continue
 if d.get("CFBundleVersion")=="21":
  d["CFBundleVersion"]="22";p.write_bytes(plistlib.dumps(d))
print("V22: corrected physical-reference menu, inline keyboard, category artwork and source-labelled home.")
