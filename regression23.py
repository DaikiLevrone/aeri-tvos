from pathlib import Path
p=Path("source/src/ui/pages.rs").read_text(encoding="utf-8")
w=Path("source/src/ui/widgets.rs").read_text(encoding="utf-8")
n=Path("source/src/ui/tv_navigation.rs").read_text(encoding="utf-8")
g=Path("source/src/ui/google_tv.rs").read_text(encoding="utf-8")
s=Path("source/src/ui/shell.rs").read_text(encoding="utf-8")
assert "tv_explore_page(app,ui,now);return;" in p
assert "tv_editorial_rail(ui,title,cards,false" in p
assert "let hero=cards.len()<=2 && row>0;" in p
assert "let visible_top=[3usize,4,5,6];" in n
assert 'area.height()*0.931' in n and "Información" in n
assert 'tv_home_card(ui,c,size.x,false,false,false,false,acts)' in w
assert "let w=((ui.available_width()-4.*gap)/5.).max(70.);" in g
assert "Color32::from_rgb(218,234,244)" in s
assert "google_only" in p and "account_shelves" in p
print("V23 replacement routes, geometry and account source regressions PASS")
