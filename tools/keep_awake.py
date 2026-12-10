"""Houdt de Streamlit-app wakker: opent de site in een onzichtbare browser en klikt zo nodig op de wekknop.

Een gewone HTTP-ping telt bij Streamlit Community Cloud niet als bezoek; een echte browser wel.
Gebruik:  python tools/keep_awake.py https://<jouw-app>.streamlit.app
"""
import sys

from playwright.sync_api import sync_playwright

WAKE = "Yes, get this app back up"


def main(url):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=90_000)
        page.wait_for_timeout(8_000)
        button = page.get_by_role("button", name=WAKE)
        if button.count():
            print("App sliep; wekken…")
            button.first.click()
            page.wait_for_timeout(60_000)        # opstarten afwachten
        else:
            print("App is wakker.")
        page.wait_for_timeout(5_000)             # even 'op de pagina blijven' zodat het als bezoek telt
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "https://wiscondart.streamlit.app")
