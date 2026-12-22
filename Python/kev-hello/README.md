# Kev Hello

Little showcase of [Kev](https://github.com/jaredpalmer/kev), a small local choice-rating model.


## Usage

```bash
uv run kev-hello.py --help
uv run kev-hello.py "love"
uv run kev-hello.py --stop-server
```

The first run starts a Kev server in the background and downloads the weights
(`jaredpalmer/kev-4b`, can take minutes). Later runs reuse it. The pid and log
are in `~/.cache/kev-hello/`. `--stop-server` stops it.

Example:

```text
$ uv run kev-hello.py "love"
<percent>%  <color>
...
```
