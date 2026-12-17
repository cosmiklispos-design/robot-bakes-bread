[![make.fun](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)](https://make.fun/c/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef) [![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/cosmiklispos-design/robot-bakes-bread/rank.svg)](https://make.fun/c/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef) [![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/cosmiklispos-design/robot-bakes-bread/reward.svg)](https://make.fun/c/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)

# One Image: A Friendly Robot Trying to Bake Bread

`main.py` is a pure-stdlib Python program (no dependencies, no network) that
paints one picture into a 2x supersampled buffer with hand-rolled flat-shape
primitives - ellipses, polygons, capsules, arcs and stroke letters - then
downsamples and encodes a 1024x1024 PNG by hand with `zlib`.

The scene: a tiny, earnest kitchen robot in a tilted chef hat and red
neckerchief, dusted head to toe in flour, proudly presenting a hilariously
lopsided sourdough loaf on a tray - mountain on one side, overbaked droop on
the other, a victory flag planted in the summit. A tipped flour sack, floury
footprints, a runaway egg, a glowing oven and one speech bubble carry the
whole review: TA-DA!

## Run

```sh
python3 -P -s main.py
```

Writes `/output/entry.png` (1024x1024, well under the 1 MiB gate), falling
back to `./output/entry.png` when `/output` is not writable.
