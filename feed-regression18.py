from pathlib import Path
s=Path("source/src/ui/pages.rs").read_text()
a=s.index("// Original Aeri Home: preserve service shelf order and continuation."); b=s.index("let shelves:Vec<(usize,&crate::model::Shelf)>",a)
block=s[a:b+250]
assert "personal_shelves()" not in block
assert "app.home.as_ref().map(|h|h.shelves.iter().enumerate().collect())" in block
assert "&& !app.logged_in" in block
assert "sort_by_key" not in block
print("Original ordered Home feed and account distinction passed")
