# Deny Everything: The Cat on the Keyboard

One procedural still image for the make.fun bounty of the same name.

## The scene

A large orange tabby fills the frame, sitting squarely on a dark keyboard
in the foreground, caught in the act. It stares straight at the camera
with wide green eyes, raised brows, and a small flat mouth pressed shut —
the universal feline expression for "it wasn't me." One front paw is
planted on the keys with the **J** keycap visibly sunk and tilted under
it; the other paw is held up, pink pad to the camera, waving the
accusation away. A single sweat drop flies off its temple.

Behind the cat, a glowing monitor displays the evidence: three big,
readable lines of keyboard-mash gibberish (`asdfghjkl;`, `qwertyuiop`,
`zxcvbnm,./`) with a block cursor, in an untitled document. The keyboard
in the foreground is a perspective grid of lettered keycaps with a space
bar, so the gag reads at thumbnail size: cat, keyboard, gibberish, denial.

Details include layered fur shading with tabby stripes and fur strokes,
cheek fluff, fanned whiskers, pink nose and paw pads, screen rim light on
the head and shoulders, soft shadows, and a dark room with a desk surface
so the cat and screen carry the contrast.

## How to run

```sh
python3 main.py
```

The program writes a single 1200x900 PNG to the path in the `ENTRY_OUT`
environment variable, or to `/output/entry.png` when `ENTRY_OUT` is not
set.

## Implementation

- Python standard library only (`math`, `os`, `struct`, `zlib`) — no
  Pillow or any other external import.
- The image is rendered procedurally into an RGB framebuffer with
  scanline shapes (ellipses, polygons, rounded rectangles), thick
  quadratic curves for stripes/whiskers/brows, alpha-blended shading, and
  a built-in 5x7 bitmap font for the monitor gibberish and keycap letters.
- The PNG is encoded by hand (IHDR/IDAT/IEND chunks, zlib compression).
- Fully deterministic: no randomness, no network, no shell, no eval.
