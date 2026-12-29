# V27 native browse migration

Use user-recorded Apple Music tvOS screenshots to measure the light full-bleed gradient, focused cards, compact header, editorial rails, two-column library hierarchy and search. The Rivulet source is noncommercial; no code was copied. Native UIKit implementation is independent. Original Aeri GL layer remains the detailed Now Playing/lyrics/camera screen, with V26 native transport gestures; legacy advanced pages remain available. The native browser contains no audio network resolver; it sends only existing Rust actions and plays authorized local indexed files. Data comes from original in-memory shelves and Google account metadata, never an invented feed.

## Validation
- Reject stale native action events across snapshots.
- Validate source bridge and native compilation against Apple tvOS SDK.
- Compare focus, menus, scrolling, data loading and playback on the physical TV before declaring parity.
- No camera or microphone without user initiation.
