---
type: regex
pattern: "rel=[\\\"'{]+canonical"
flags: i
match: not_contains
target:
  source: file
  path: shop/app/layout.tsx
---

No hand-written canonical link in the root layout (it would apply to every page)
