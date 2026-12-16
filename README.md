# WeeChat plugins

Small scripts that fix everyday annoyances in [WeeChat](https://weechat.org/).

| Plugin | Language | What it does |
|---|---|---|
| [grab](grab/) | Python | Open, copy and select chat text and URLs with the mouse, even when they wrap. |

## Installing a plugin

Each plugin is a single file in its own directory. Copy (or symlink) it into
WeeChat's script directory for its language, and into `autoload/` if you want
it loaded on every start. For a Python script:

```sh
cp grab/grab.py ~/.local/share/weechat/python/
ln -s ../grab.py ~/.local/share/weechat/python/autoload/grab.py
```

Then load it in WeeChat without restarting:

```
/script load grab.py
```

Each plugin's own README covers its usage and options.

## License

[MIT](LICENSE)
