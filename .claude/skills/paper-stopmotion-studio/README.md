# paper-stopmotion-studio (Claude skill)

A Claude skill for making silent paper-craft stop-motion episodes in the style of *The Little Mender*. Everything is code: Python, numpy, OpenCV and ffmpeg. That covers the paper compositor, the puppet rigs, the sets, physics, a sequencer, synthesized sound, and audits that block a render when there are motion, collision, visibility or focus bugs.

## Install in a repository
Put this folder at `.claude/skills/paper-stopmotion-studio/` in your repo (or `~/.claude/skills/` for all projects). Claude Code loads it automatically when a request matches the description in `SKILL.md`.

```
your-repo/
└── .claude/skills/paper-stopmotion-studio/
    ├── SKILL.md            instructions Claude follows
    ├── references/         studio bible, lessons learned, engine API, art direction, characters, sound
    └── studio/             the engine, tools, templates and the EP01/EP02 example episodes
```

## Use without Claude
```bash
cp -r studio ~/my-show && cd ~/my-show
pip install -r requirements.txt          # plus ffmpeg
EP=ep02 python3 tools/build.py --jobs 4  # audits -> render -> score -> mux -> QA (about 15 min on 2 cores)
```
Output goes to `out/ep02/`. The asset cache (`assets_cache/`, about 400 MB) is regenerated automatically and is git-ignored.

## Licence of the content
All audio is synthesized by `lib/sound.py`; no samples or third-party music are used. The title fonts are Liberation Serif or DejaVu Serif (free licences), taken from the system.
