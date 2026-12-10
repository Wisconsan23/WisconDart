# WisconDart

Bracket-voorspelspel voor het PDC WK darts 2026/27 (Alexandra Palace, 11 dec 2026 – 3 jan 2027).
Streamlit-app op Streamlit Community Cloud, Supabase voor accounts en opslag.

## Eenmalig instellen

### 1. Supabase
1. Maak een project op https://supabase.com (gratis plan is genoeg).
2. **SQL Editor → New query**: plak de inhoud van `supabase/schema.sql` en klik **Run**.
3. **Authentication → Sign In / Providers → Email**: zet *Confirm email* **uit** als vrienden direct moeten kunnen
   spelen (aan = eerst op een bevestigingslink klikken; de standaard Supabase-mail is beperkt tot een paar per uur).
4. **Project Settings → API Keys**: noteer de *Project URL* (Project Settings → Data API), de publishable/anon key en de
   secret/service_role key. Zowel de nieuwe (`sb_publishable_…`/`sb_secret_…`) als de legacy-sleutels werken.
5. Registreer jezelf in de app en maak jezelf admin (SQL Editor):
   `update public.profiles set is_admin = true where id = (select id from auth.users where email = 'JOUW@EMAIL');`

### 2. Streamlit Community Cloud
1. https://share.streamlit.io → **Create app** → deze repo, branch `main`, main file `streamlit_app.py`,
   Python 3.12 of 3.13.
2. **Advanced settings → Secrets**:
   ```toml
   SUPABASE_URL = "https://xxxx.supabase.co"
   SUPABASE_ANON_KEY = "sb_publishable_..."
   JOIN_CODE = "180"   # optioneel: deelnamecode bij 'Account maken'
   ```
3. Deploy en deel de link.

### 3. GitHub Actions (automatische uitslagen)
Repo → **Settings → Secrets and variables → Actions**: `SUPABASE_URL` en `SUPABASE_SERVICE_KEY` (de service_role key;
nooit in de app of de repo zetten). De workflow `.github/workflows/results.yml` draait op WK-dagen elke 10 minuten tijdens de middag- en avondsessie, plus één inhaalrun na middernacht.

## Aanpassen
- Punten, Joker-naam, bonus, deadline: `wiscondart/config.py` (deadline ook in `public.settings`, die dwingt hem af).
- Loting: `data/draw.json` (opnieuw maken: `python tools/parse_draw.py <wikitext>`).
- Spelerinfo: `data/players.json` (opnieuw maken: `python tools/scrape_players.py`).

## Lokaal
```
pip install -r requirements.txt
streamlit run streamlit_app.py
```
Zonder `.streamlit/secrets.toml` draait een demomodus zonder opslag (handig om het bracket te testen).
