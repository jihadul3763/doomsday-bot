#!/usr/bin/env python3
"""
Star Cineplex - Avengers: Doomsday ticket alert bot (Telegram)

Checks Star Cineplex's ticket system every few minutes. As soon as any
Doomsday show goes on sale ("Selling"), it sends a Telegram alert to every
chat that has sent /start to the bot. It also alerts when new shows/dates
are added later.

No extra packages needed: only Python 3.8+.

Run:
    BOT_TOKEN=123456:ABC... python3 doomsday_bot.py
(Windows PowerShell:  $env:BOT_TOKEN="123456:ABC..."; python doomsday_bot.py)
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

# ---------------- settings ----------------
BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
MOVIE_SLUG = os.environ.get("MOVIE_SLUG", "avengers-doomsday")
CHECK_EVERY_SEC = int(os.environ.get("CHECK_EVERY_SEC", "120"))  # 2 minutes
STATE_FILE = os.environ.get("STATE_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "bot_state.json"))

API = "https://api.kichole.com"
SITE = "https://starcineplex.com"
BD_TZ = timezone(timedelta(hours=6))
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept": "application/json",
    "Origin": SITE,
    "Referer": SITE + "/",
}


def log(*a):
    print(datetime.now(BD_TZ).strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)


# ---------------- http helpers ----------------
def http_json(url, data=None, headers=None, timeout=30):
    body = None
    h = dict(headers or {})
    if data is not None:
        body = json.dumps(data).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def tg(method, **params):
    return http_json(f"https://api.telegram.org/bot{BOT_TOKEN}/{method}", data=params, timeout=60)


def send(chat_id, text):
    try:
        tg("sendMessage", chat_id=chat_id, text=text, parse_mode="HTML",
           disable_web_page_preview=True)
    except Exception as e:
        log("send failed to", chat_id, e)


# ---------------- state ----------------
def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            s = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        s = {}
    s.setdefault("chats", [])
    s.setdefault("offset", 0)
    s.setdefault("alerted_live", False)
    s.setdefault("known_shows", [])
    s.setdefault("last_mode", None)
    return s


def save_state(s):
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1)
    os.replace(tmp, STATE_FILE)


# ---------------- Star Cineplex ----------------
_venues = {}


def venue_name(vid):
    global _venues
    if not _venues:
        try:
            for v in http_json(f"{API}/catalog/api/venues", headers=HEADERS):
                _venues[v["id"]] = (v.get("name") or {}).get("en") or v.get("shortCode") or "?"
        except Exception as e:
            log("venues fetch failed", e)
    return _venues.get(vid, "Unknown branch")


def check_movie():
    """Returns (movie, selling_shows). selling_shows = upcoming shows on sale."""
    movie = http_json(f"{API}/catalog/api/movies/{MOVIE_SLUG}", headers=HEADERS)
    shows = http_json(f"{API}/inventory/api/shows?movieId={movie['id']}", headers=HEADERS)
    today = datetime.now(BD_TZ).strftime("%Y-%m-%d")
    selling = [s for s in shows
               if str(s.get("status", "")).lower() == "selling" and s.get("date", "") >= today]
    selling.sort(key=lambda s: (s["date"], s["time"]))
    return movie, selling


def fmt_shows(shows, limit=25):
    by_venue = {}
    for s in shows:
        by_venue.setdefault(venue_name(s["venueId"]), []).append(s)
    lines = []
    for vname, items in sorted(by_venue.items()):
        lines.append(f"\n<b>{vname}</b>")
        for s in items[:6]:
            d = datetime.strptime(s["date"], "%Y-%m-%d").strftime("%a %d %b")
            seats = f"{s.get('availableSeats', '?')} seats left"
            lines.append(f"  • {d} {s['time']} ({s.get('format', '')}) - {seats}")
        if len(items) > 6:
            lines.append(f"  • +{len(items) - 6} more")
        if len(lines) > limit:
            lines.append("\n…and more on the website")
            break
    return "\n".join(lines)


def movie_url():
    return f"{SITE}/movies/{MOVIE_SLUG}"


def status_text(movie, selling):
    title = (movie.get("title") or {}).get("en", MOVIE_SLUG)
    if selling:
        return (f"🟢 <b>{title}</b>: tickets are LIVE! {len(selling)} shows on sale.\n"
                f"{fmt_shows(selling)}\n\n🎟 Book: {movie_url()}")
    return (f"⏳ <b>{title}</b>: tickets are not live yet.\n"
            f"BD release: {movie.get('localReleaseDate') or 'coming soon'}\n"
            f"Site status: {movie.get('releaseClassification')}\n"
            f"I check every {CHECK_EVERY_SEC // 60 or 1} min and will message you the moment booking opens.")


# ---------------- bot logic ----------------
def handle_updates(state, last_check, wait=20):
    try:
        res = tg("getUpdates", offset=state["offset"], timeout=wait, allowed_updates=["message"])
    except urllib.error.HTTPError as e:
        if e.code == 401:
            sys.exit("BOT_TOKEN is wrong (Telegram said 401 Unauthorized).")
        log("getUpdates error", e)
        time.sleep(5)
        return
    except Exception as e:
        log("getUpdates error", e)
        time.sleep(5)
        return
    for u in res.get("result", []):
        state["offset"] = u["update_id"] + 1
        msg = u.get("message") or {}
        chat = (msg.get("chat") or {}).get("id")
        text = (msg.get("text") or "").strip().lower()
        if not chat:
            continue
        if text.startswith("/start"):
            if chat not in state["chats"]:
                state["chats"].append(chat)
            send(chat, "✅ Subscribed! I'll alert you as soon as <b>Avengers: Doomsday</b> "
                       "tickets go live on Star Cineplex.\n\n/status - check now\n/stop - unsubscribe")
            if last_check:
                send(chat, status_text(*last_check))
        elif text.startswith("/stop"):
            if chat in state["chats"]:
                state["chats"].remove(chat)
            send(chat, "🔕 Unsubscribed. Send /start to subscribe again.")
        elif text.startswith("/status"):
            try:
                send(chat, status_text(*check_movie()))
            except Exception as e:
                send(chat, f"⚠️ Couldn't reach Star Cineplex right now: {e}")
        else:
            send(chat, "Commands: /start, /status, /stop")
    save_state(state)


def run_check(state):
    movie, selling = check_movie()
    title = (movie.get("title") or {}).get("en", MOVIE_SLUG)
    ids = sorted(s["id"] for s in selling)
    log(f"check: classification={movie.get('releaseClassification')} nowShowing={movie.get('isNowShowing')} selling={len(selling)}")

    if selling and not state["alerted_live"]:
        msg = ("🚨🚨 <b>DOOMSDAY TICKETS ARE LIVE!</b> 🚨🚨\n\n"
               f"<b>{title}</b> booking just opened on Star Cineplex - {len(selling)} shows on sale.\n"
               f"{fmt_shows(selling)}\n\n🎟 Book now: {movie_url()}")
        for c in state["chats"]:
            send(c, msg)
        state["alerted_live"] = True
    elif selling and state["alerted_live"]:
        new = [s for s in selling if s["id"] not in set(state["known_shows"])]
        if new:
            msg = (f"➕ {len(new)} new <b>{title}</b> show(s) added:\n{fmt_shows(new)}\n\n🎟 {movie_url()}")
            for c in state["chats"]:
                send(c, msg)
    elif not selling and state["alerted_live"]:
        # everything closed again (e.g. glitch) - re-arm the big alert
        state["alerted_live"] = False

    mode = f"{movie.get('releaseClassification')}/{movie.get('isNowShowing')}"
    if state["last_mode"] and mode != state["last_mode"] and not selling:
        for c in state["chats"]:
            send(c, f"👀 Heads up: the {title} page status changed ({state['last_mode']} → {mode}). "
                    f"Booking may open soon. {movie_url()}")
    state["last_mode"] = mode
    state["known_shows"] = ids
    save_state(state)
    return movie, selling


def run_once():
    """One check + answer pending messages, then exit (for GitHub Actions / cron)."""
    state = load_state()
    last_check = None
    try:
        last_check = run_check(state)
    except Exception as e:
        log("check failed:", e)
        state["fails"] = state.get("fails", 0) + 1
        if state["fails"] == 6:  # ~30 min of failures
            for c in state["chats"]:
                send(c, f"⚠️ I couldn't reach Star Cineplex for a while ({e}). Still trying.")
    else:
        state["fails"] = 0
    handle_updates(state, last_check, wait=0)
    save_state(state)


def main():
    if not BOT_TOKEN:
        sys.exit("Set BOT_TOKEN first (get it from @BotFather on Telegram).")
    if "--once" in sys.argv:
        return run_once()
    state = load_state()
    me = tg("getMe")["result"]
    log(f"Bot @{me['username']} running. Watching '{MOVIE_SLUG}' every {CHECK_EVERY_SEC}s. "
        f"Subscribers: {len(state['chats'])}")
    last_check, next_check, fails = None, 0, 0
    while True:
        if time.time() >= next_check:
            try:
                last_check = run_check(state)
                fails = 0
            except Exception as e:
                fails += 1
                log("check failed:", e)
                if fails == 15:  # ~30 min of failures
                    for c in state["chats"]:
                        send(c, f"⚠️ I couldn't reach Star Cineplex for a while ({e}). Still trying.")
            next_check = time.time() + CHECK_EVERY_SEC
        handle_updates(state, last_check)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
