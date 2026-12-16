# grab

Open, copy and select chat text and URLs in WeeChat without fighting line
wraps, the buffer list or the nick column.

WeeChat grabs the mouse, so the terminal's own link clicking and selection stop
working, and anything you do select is cut up by wrapping and bars. `grab`
handles the click inside WeeChat instead, where the full message and the full
word under the pointer are known regardless of how they are drawn.

## What it does

| Action | Result |
|---|---|
| Left click on a URL | Opens it. Works on wrapped URLs of any length. |
| Middle click on a URL | Copies the URL to the clipboard. |
| Middle click elsewhere on a message | Copies the whole message to the clipboard. |
| Right click on a message | Shows that message alone, full terminal width, with each URL on its own line. Select or click with your terminal as usual. Any key goes back. |

Every open or copy prints a `grab: ...` confirmation line in the core buffer.

The full-width view uses WeeChat's bare display, so the mouse belongs to the
terminal while it is shown. A URL wider than the terminal still wraps there and
your terminal may not treat it as one link; use left click or middle click in
the normal view for those.

## Keyboard

The same actions on the most recent message containing a URL in the current
buffer (or the most recent message, if none has a URL):

```
/grab view        show it full width
/grab copy        copy its first URL, or the message if it has none
/grab open [n]    open its n-th URL (default 1)
/grab back        leave the viewer
```

## Requirements

- WeeChat with the Python plugin (developed on 4.10)
- `weechat.look.mouse` on (`/mouse enable`)
- A URL opener and a clipboard command; the defaults are `xdg-open` and
  `wl-copy` (Wayland)

## Install

```sh
cp grab.py ~/.local/share/weechat/python/
ln -s ../grab.py ~/.local/share/weechat/python/autoload/grab.py
```

```
/script load grab.py
```

## Mouse bindings

On load the script adds these bindings if they are not already set:

```
@chat:button2 = hsignal:grab_view     (right click)
@chat:button3 = hsignal:grab_copy     (middle click)
```

Left click is not bound automatically, because WeeChat has no free default for
it. Add it once:

```
/key bindctxt mouse @chat:button1 /window ${_window_number};hsignal:grab_open
```

If you already have a left-click binding that sends `hsignal:chat_open_url`,
it works as is: the script listens for that signal too. Disable any trigger
attached to the same signal, or URLs will open twice.

Middle click in the chat area replaces WeeChat's default there (start cursor
mode). The default still applies everywhere else.

## Options

Set with `/set plugins.var.python.grab.<name> <value>`.

| Option | Default | Meaning |
|---|---|---|
| `open_cmd` | `xdg-open` | Command run with the URL as its argument. |
| `copy_cmd` | `wl-copy` | Command that receives the text to copy on stdin. On X11 use `xclip -selection clipboard`. |
| `bare` | `on` | Enter bare display automatically when viewing a message. With `off`, the message is shown in a normal buffer; `/grab back` returns. |

## License

[MIT](../LICENSE)
