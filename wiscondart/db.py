"""Supabase via de REST-API (GoTrue voor auth, PostgREST voor data). Alleen `requests`, geen extra SDK.

Secrets (st.secrets): SUPABASE_URL, SUPABASE_ANON_KEY. De gebruiker praat met zijn eigen access token met de
database, dus Row Level Security (supabase/schema.sql) bepaalt wat hij mag: eigen bracket alleen vóór de
deadline wijzigen, andermans brackets pas na de deadline lezen, uitslagen alleen als admin schrijven.
"""
import time

import requests
import streamlit as st


class DBError(Exception):
    pass


def _cfg():
    try:
        return st.secrets["SUPABASE_URL"].rstrip("/"), st.secrets["SUPABASE_ANON_KEY"]
    except Exception:
        raise DBError("Supabase is nog niet ingesteld: zet SUPABASE_URL en SUPABASE_ANON_KEY in de secrets.")


def configured():
    try:
        _cfg()
        return True
    except DBError:
        return False


def _msg(r):
    try:
        j = r.json()
        return j.get("msg") or j.get("message") or j.get("error_description") or j.get("error") or r.text
    except Exception:
        return r.text


# ------------------------------------------------------------------ auth

def _auth(path, body):
    url, key = _cfg()
    r = requests.post(f"{url}/auth/v1/{path}", json=body, headers={"apikey": key}, timeout=15)
    if r.status_code >= 400:
        raise DBError(_translate(_msg(r)))
    return r.json()


def _translate(m):
    t = {"Invalid login credentials": "Onjuist e-mailadres of wachtwoord.",
         "User already registered": "Er bestaat al een account met dit e-mailadres.",
         "Email not confirmed": "Je e-mailadres is nog niet bevestigd; klik op de link in de bevestigingsmail.",
         "Password should be at least 6 characters.": "Je wachtwoord moet minstens 6 tekens zijn.",
         "New password should be different from the old password.": "Je nieuwe wachtwoord moet anders zijn dan je oude."}
    return t.get(m, m)


def _store(sess):
    st.session_state["auth"] = {"access_token": sess["access_token"], "refresh_token": sess["refresh_token"],
                                "expires_at": time.time() + int(sess.get("expires_in", 3600)),
                                "user": sess["user"]}


def sign_up(email, password, display_name):
    """Geeft True als je direct bent ingelogd, False als er eerst een bevestigingsmail moet worden geklikt."""
    res = _auth("signup", {"email": email, "password": password, "data": {"display_name": display_name}})
    if res.get("access_token"):
        _store(res)
        return True
    return False


def sign_in(email, password):
    _store(_auth("token?grant_type=password", {"email": email, "password": password}))


def restore(refresh_token):
    """Inlog herstellen met een bewaarde refresh-token (na het verversen van de pagina). True als het lukt."""
    try:
        _store(_auth("token?grant_type=refresh_token", {"refresh_token": refresh_token}))
        return True
    except DBError:
        return False


def refresh_token():
    a = st.session_state.get("auth")
    return a["refresh_token"] if a else None


def change_password(old, new):
    """Wachtwoord wijzigen: eerst het huidige wachtwoord controleren, dan het nieuwe instellen."""
    if len(new) < 6:
        raise DBError("Je nieuwe wachtwoord moet minstens 6 tekens zijn.")
    email = (user() or {}).get("email")
    if not email:
        raise DBError("Je bent niet ingelogd.")
    try:
        _store(_auth("token?grant_type=password", {"email": email, "password": old}))
    except DBError:
        raise DBError("Je huidige wachtwoord klopt niet.")
    url, key = _cfg()
    r = requests.put(f"{url}/auth/v1/user", json={"password": new},
                     headers={"apikey": key, "Authorization": f"Bearer {_token()}"}, timeout=15)
    if r.status_code >= 400:
        raise DBError(_translate(_msg(r)))


def sign_out():
    st.session_state.pop("auth", None)
    st.session_state.pop("profile", None)


def user():
    a = st.session_state.get("auth")
    return a["user"] if a else None


def _token():
    a = st.session_state.get("auth")
    if not a:
        return None
    if a["expires_at"] - time.time() < 120:
        try:
            _store(_auth("token?grant_type=refresh_token", {"refresh_token": a["refresh_token"]}))
        except DBError:
            sign_out()
            return None
    return st.session_state["auth"]["access_token"]


# ------------------------------------------------------------------ data

def _rest(method, path, *, params=None, json=None, prefer=None, auth=True):
    url, key = _cfg()
    bearer = (_token() if auth else None) or (key if key.startswith("eyJ") else None)   # nieuwe sb_-sleutels: geen Bearer
    h = {"apikey": key, **({"Authorization": f"Bearer {bearer}"} if bearer else {})}
    if prefer:
        h["Prefer"] = prefer
    r = requests.request(method, f"{url}/rest/v1/{path}", params=params, json=json, headers=h, timeout=15)
    if r.status_code >= 400:
        raise DBError(_msg(r))
    return r.json() if r.text else None


def profile():
    u = user()
    if not u:
        return None
    if st.session_state.get("profile", {}).get("id") != u["id"]:
        rows = _rest("GET", "profiles", params={"id": f"eq.{u['id']}", "select": "*"})
        st.session_state["profile"] = rows[0] if rows else {"id": u["id"], "display_name": u["email"], "is_admin": False}
    return st.session_state["profile"]


def my_bracket():
    rows = _rest("GET", "brackets", params={"user_id": f"eq.{user()['id']}", "select": "*"})
    return rows[0] if rows else None


def save_bracket(**fields):
    """Upsert van de eigen bracket (picks, jokers, status). De database weigert dit na de deadline."""
    body = {"user_id": user()["id"], **fields}
    rows = _rest("POST", "brackets", params={"on_conflict": "user_id"}, json=body,
                 prefer="resolution=merge-duplicates,return=representation")
    return rows[0] if rows else None


def all_brackets():
    """Alle zichtbare brackets met naam (na de deadline: alle ingediende; ervoor alleen de eigen)."""
    return _rest("GET", "brackets", params={"select": "*,profiles(display_name)"})


def participants():
    """Deelnemers + status, ook vóór de deadline (zonder picks): via de view public.participants."""
    return _rest("GET", "participants", params={"select": "*", "order": "display_name"})


def admin_drafts():
    """Niet-ingediende brackets met aantallen (alleen admin, alleen na de deadline)."""
    return _rest("POST", "rpc/admin_drafts", json={}) or []


def admin_submit(user_id):
    return _rest("POST", "rpc/admin_submit", json={"target": user_id})


def results():
    rows = _rest("GET", "results", params={"select": "*"}, auth=user() is not None)
    return rows


def set_result(match_no, winner_slot, score="", source="admin"):
    return _rest("POST", "results", params={"on_conflict": "match_no"},
                 json={"match_no": match_no, "winner_slot": winner_slot, "score": score, "source": source},
                 prefer="resolution=merge-duplicates,return=representation")


def delete_result(match_no):
    return _rest("DELETE", "results", params={"match_no": f"eq.{match_no}"})


def server_deadline():
    rows = _rest("GET", "settings", params={"select": "deadline"}, auth=user() is not None)
    return rows[0]["deadline"] if rows else None
