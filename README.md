# Doomsday ticket alert bot (Star Cineplex)

Telegram e alert pathabe jokhon Star Cineplex e **Avengers: Doomsday** er kono show "on sale" hobe.

## Kivabe kaj kore
Star Cineplex er website ekta JSON API use kore (`api.kichole.com`). Bot proti 2 minute e:
1. `catalog/api/movies/avengers-doomsday` theke movie info ney
2. `inventory/api/shows?movieId=...` theke show list ney
3. Aj ba porer tarikher kono show er `status` jodi `Selling` hoy, sathe sathe alert pathay (branch, date, time, seats soho)

Ekhon (8 Dec) Doomsday er status `ComingSoon`, kono Selling show nei. BD release date 18 Dec 2026.

## Setup (5 minute)
1. Telegram e **@BotFather** open koro, `/newbot` pathao, naam dao. Se ekta token dibe (`123456:ABC...`).
2. Computer e Python 3.8+ thakte hobe. Kono extra package lagbe na.
3. Run koro:
   - Windows PowerShell: `$env:BOT_TOKEN="TOMAR_TOKEN"; python doomsday_bot.py`
   - Mac/Linux: `BOT_TOKEN=TOMAR_TOKEN python3 doomsday_bot.py`
4. Telegram e tomar notun bot e `/start` pathao. Bondhura o `/start` dile alert pabe.

## Commands
- `/start` subscribe
- `/status` ekhon ki obostha
- `/stop` unsubscribe

## Note
- Computer on ar script cholte thakle tobei alert ashbe. 24/7 chalate chaile ekta free server (Oracle Cloud free tier, PythonAnywhere paid, ba Raspberry Pi) e rakho.
- Check interval bodlate: `CHECK_EVERY_SEC=60`
- Onno movie er jonno: `MOVIE_SLUG=jumanji-open-world` (website er movie URL er sesh ongsho).

---

## 24/7 free (computer off thakleo) - GitHub Actions
GitHub proti 5 minute e bot-ta free te chalabe. Computer lagbe na. Telegram token free.

1. https://github.com e free account khulo (thakle login).
2. **New repository** → naam `doomsday-bot` → **Public** select koro (public hole Actions unlimited free; token secret e thakbe, keu dekhte parbe na) → Create.
3. **Add file → Upload files** → `doomsday_bot.py` upload → Commit.
4. **Add file → Create new file** → naam e likho `.github/workflows/doomsday.yml` → `doomsday.yml` er pura lekha paste → Commit.
5. **Settings → Secrets and variables → Actions → New repository secret** → Name: `BOT_TOKEN`, Secret: BotFather er token → Add.
6. **Actions** tab → "Doomsday ticket check" → **Run workflow** (prothombar hate chalao, green tick dekhbe).
7. Telegram e bot ke `/start` pathao. 5-10 minute er moddhe "Subscribed" reply ashbe (GitHub mode e reply instant na, porer run e ashe).

Erpor proti ~5 minute e GitHub check korbe. Ticket live holei alert.
Jodi run lal (failed) hoy, Actions tab e log dekho ba amake screenshot dao.
