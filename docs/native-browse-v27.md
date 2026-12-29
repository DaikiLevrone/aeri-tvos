# V27 native browse migration

Use user-recorded Apple Music tvOS screenshots to measure pale full-bleed gradient, focused cards, compact header, editorial rails, two-column library hierarchy and search. Rivulet is noncommercial; no code was copied. Native UIKit implementation is independent. UIKit's actual glassButtonConfiguration is availability-guarded for tvOS 26+; standard controls remain on earlier supported versions. Original Aeri GL layer remains the detailed Now Playing/lyrics/camera screen, with V26 native gestures and corrected bounded paused scrub/tap scanning. Advanced pages remain available. Audio resolver untouched; native browse routes authorized local indexed files to existing player and does not fetch protected audio. Data comes from original in-memory shelves and Google-account metadata, including full playlist listing and selected playlist items, not a fabricated feed.

## Validation
- Reject stale native action events across snapshots.
- Native UIKit simulator smoke (runtime permitting): real view attach, focusable item, menu/search actions, cell/category selection, overlay hide; native glass availability.
- Validate native compilation and Rust tvOS target against Apple's SDK.
- Compare focus, menus, scrolling, data loading and playback on physical TV before declaring parity.
- No camera or microphone without user initiation.
