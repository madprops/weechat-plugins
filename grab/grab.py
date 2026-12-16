# grab.py - make chat text and URLs easy to open, copy and select.
#
#   left click on a URL   open it (works on wrapped URLs of any length)
#   middle click          copy the URL under the pointer, else the whole message
#   right click           show the message alone, full terminal width, in bare
#                         display: native selection and native URL clicks work,
#                         each URL sits on its own line. Any key goes back.
#
# Commands: /grab view | copy | open [n]   act on the last message with a URL
#           (or the last message) of the current buffer, for keyboard use.
#
# Options (plugins.var.python.grab.*): open_cmd, copy_cmd, bare

import re
import subprocess

import weechat

NAME = "grab"
URL_RE = re.compile(r"(?:https?|ftp)://[^\s<>\"\x00-\x1f]+", re.I)
DEFAULTS = {
    "open_cmd": ("xdg-open", "command used to open a URL"),
    "copy_cmd": ("wl-copy", "command that reads the clipboard text on stdin"),
    "bare": ("on", "enter bare display automatically when viewing a message"),
}
KEYS = {
    "@chat:button2": "hsignal:grab_view",  # right click
    "@chat:button3": "hsignal:grab_copy",  # middle click
}

state = {"origin": "", "hook": ""}


def opt(name):
    return weechat.config_get_plugin(name)


def clean_url(url):
    """Strip trailing punctuation that is almost never part of the URL."""
    while url:
        last = url[-1]
        if last in ".,;:!?'\"*>":
            url = url[:-1]
        elif last in ")]}" and url.count(last) > url.count("([{"[")]}".index(last)]):
            url = url[:-1]
        else:
            break
    return url


def find_urls(text):
    return [u for u in (clean_url(m.group(0)) for m in URL_RE.finditer(text or "")) if u]


def plain(text):
    return weechat.string_remove_color(text or "", "")


def notify(text):
    weechat.prnt_date_tags("", 0, "no_log,notify_none", "%s%s: %s" % (weechat.prefix("network"), NAME, text))


def open_url(url):
    weechat.hook_process_hashtable(opt("open_cmd"), {"arg1": url}, 0, "noop_cb", "")
    notify("opening %s" % url)


def copy_text(text):
    try:
        proc = subprocess.Popen(
            opt("copy_cmd").split(), stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True)
        proc.communicate(text.encode("utf-8"), timeout=3)
    except Exception as exc:  # missing tool, timeout...
        notify("copy failed: %s" % exc)
        return
    short = text if len(text) <= 60 else text[:57] + "..."
    notify("copied: %s" % short.replace("\n", " "))


def noop_cb(data, command, rc, out, err):
    return weechat.WEECHAT_RC_OK


# ---------------------------------------------------------------- viewer

def viewer_buffer():
    buf = weechat.buffer_search("python", NAME)
    if not buf:
        buf = weechat.buffer_new(NAME, "viewer_input_cb", "", "", "")
        weechat.buffer_set(buf, "title", "grab: select or click freely, any key goes back")
        weechat.buffer_set(buf, "localvar_set_no_log", "1")
        weechat.buffer_set(buf, "notify", "0")
        weechat.buffer_set(buf, "hidden", "1")
        weechat.buffer_set(buf, "time_for_each_line", "0")
    return buf


def viewer_input_cb(data, buf, text):
    go_back()
    return weechat.WEECHAT_RC_OK


def layout(message):
    """Message as lines, every URL alone on its own line."""
    out = []
    for line in message.split("\n"):
        pos = 0
        for m in URL_RE.finditer(line):
            url = clean_url(m.group(0))
            if not url:
                continue
            before = line[pos:m.start()].strip()
            if before:
                out.append(before)
            out.append(url)
            pos = m.start() + len(url)
        rest = line[pos:].strip()
        if rest or pos == 0:
            out.append(rest)
    return out


def view(origin, message, header):
    buf = viewer_buffer()
    weechat.buffer_clear(buf)
    if header:
        weechat.prnt(buf, "\t\t%s%s" % (weechat.color("darkgray"), header))
        weechat.prnt(buf, "\t\t")
    for line in layout(message):
        weechat.prnt(buf, "\t\t" + line)
    if origin and origin != buf:
        state["origin"] = origin
    weechat.buffer_set(buf, "display", "1")
    if opt("bare") == "on":
        weechat.command(buf, "/window bare")
        # Armed a moment later: the tail of the click itself arrives as keys.
        weechat.hook_timer(300, 0, 1, "arm_cb", "")


def arm_cb(data, remaining):
    if not state["hook"] and weechat.current_buffer() == weechat.buffer_search("python", NAME):
        state["hook"] = weechat.hook_signal("key_pressed", "key_cb", "")
    return weechat.WEECHAT_RC_OK


def key_cb(data, signal, signal_data):
    # First key after entering bare display: it leaves bare display, follow it.
    if state["hook"]:
        weechat.unhook(state["hook"])
        state["hook"] = ""
        weechat.hook_timer(1, 0, 1, "back_timer_cb", "")
    return weechat.WEECHAT_RC_OK


def back_timer_cb(data, remaining):
    go_back()
    return weechat.WEECHAT_RC_OK


def go_back():
    if state["hook"]:
        weechat.unhook(state["hook"])
        state["hook"] = ""
    buf = weechat.buffer_search("python", NAME)
    if not buf or weechat.current_buffer() != buf:
        return
    weechat.buffer_set(buf, "input", "")
    origin = state["origin"]
    if origin and weechat.buffer_search("==", origin_name(origin)):
        weechat.buffer_set(origin, "display", "1")


def origin_name(pointer):
    # Guard against a buffer closed meanwhile: resolve the pointer via hdata.
    hdata = weechat.hdata_get("buffer")
    if weechat.hdata_check_pointer(hdata, weechat.hdata_get_list(hdata, "gui_buffers"), pointer):
        return weechat.buffer_get_string(pointer, "full_name")
    return "\x01none"


# ---------------------------------------------------------------- mouse

def focus_message(info):
    return plain(info.get("_chat_line_message", ""))


def focus_header(info):
    parts = [plain(info.get("_chat_line_nick", "")) or plain(info.get("_chat_line_prefix", "")).strip(),
             info.get("_chat_line_time", ""), info.get("_buffer_name", "")]
    return "  ".join(p for p in parts if p)


def open_cb(data, signal, info):
    urls = find_urls(plain(info.get("_chat_word", "")))
    if urls:
        open_url(urls[0])
    return weechat.WEECHAT_RC_OK


def copy_cb(data, signal, info):
    urls = find_urls(plain(info.get("_chat_word", "")))
    text = urls[0] if urls else focus_message(info)
    if text:
        copy_text(text)
    return weechat.WEECHAT_RC_OK


def view_cb(data, signal, info):
    message = focus_message(info)
    if message and info.get("_buffer_full_name") != "python." + NAME:
        view(info.get("_buffer", ""), message, focus_header(info))
    return weechat.WEECHAT_RC_OK


# ---------------------------------------------------------------- command

def last_message(buf, want_url):
    """Newest displayed message of buf (with a URL if want_url)."""
    hbuf, hlines = weechat.hdata_get("buffer"), weechat.hdata_get("lines")
    hline, hdata = weechat.hdata_get("line"), weechat.hdata_get("line_data")
    lines = weechat.hdata_pointer(hbuf, buf, "own_lines")
    line = weechat.hdata_pointer(hlines, lines, "last_line") if lines else ""
    seen = 0
    while line and seen < 500:
        data = weechat.hdata_pointer(hline, line, "data")
        if data and weechat.hdata_char(hdata, data, "displayed"):
            seen += 1
            message = plain(weechat.hdata_string(hdata, data, "message"))
            if message.strip() and (not want_url or find_urls(message)):
                prefix = plain(weechat.hdata_string(hdata, data, "prefix")).strip()
                return message, prefix
        line = weechat.hdata_move(hline, line, -1)
    return "", ""


def command_cb(data, buf, args):
    argv = args.split()
    action = argv[0] if argv else "view"
    if action == "back":
        go_back()
        return weechat.WEECHAT_RC_OK
    message, prefix = last_message(buf, True)
    if not message and action != "open":
        message, prefix = last_message(buf, False)
    if not message:
        notify("nothing to grab here")
        return weechat.WEECHAT_RC_OK
    urls = find_urls(message)
    if action == "open":
        index = int(argv[1]) - 1 if len(argv) > 1 and argv[1].isdigit() else 0
        if 0 <= index < len(urls):
            open_url(urls[index])
    elif action == "copy":
        copy_text(urls[0] if urls else message)
    else:
        view(buf, message, "  ".join(p for p in (prefix, weechat.buffer_get_string(buf, "name")) if p))
    return weechat.WEECHAT_RC_OK


if weechat.register(NAME, "Auric Vente", "1.0", "MIT", "Open, copy and select chat text and URLs easily", "", ""):
    for key, (value, desc) in DEFAULTS.items():
        if not weechat.config_is_set_plugin(key):
            weechat.config_set_plugin(key, value)
        weechat.config_set_desc_plugin(key, "%s (default: %s)" % (desc, value))
    weechat.key_bind("mouse", KEYS)
    weechat.hook_hsignal("chat_open_url", "open_cb", "")
    weechat.hook_hsignal("grab_open", "open_cb", "")
    weechat.hook_hsignal("grab_copy", "copy_cb", "")
    weechat.hook_hsignal("grab_view", "view_cb", "")
    weechat.hook_command(
        NAME, "open, copy or view the last message with a URL in this buffer",
        "view || copy || open [<n>] || back",
        "view: show it full width in bare display\n"
        "copy: copy its first URL (or the message) to the clipboard\n"
        "open: open its n-th URL (default 1)\n"
        "back: leave the viewer",
        "view || copy || open || back", "command_cb", "")
