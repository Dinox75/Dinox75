"""Run with Playwright and a local Chromium (SIMULADOR_BROWSER optional)."""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def check(browser, url, width):
    with browser.new_context(
        viewport={"width": width, "height": 900}, reduced_motion="reduce"
    ) as context:
        # The core experience should also work if optional CDNs are blocked.
        context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(url) else route.abort())
        page = context.new_page()
        page.set_default_timeout(8000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url)
        page.get_by_role("link", name="Ir direto aos projetos").click()
        expect(page.locator("#projectTitle")).to_have_text("Escalou")
        expect(page.locator("#inicio h2")).to_contain_text("Power Platform")
        expect(page.locator("#projectActions")).to_contain_text("Testar demo")
        expect(page.locator("#projectActions a").last).to_have_attribute(
            "href", "https://dinox75.github.io/simulador-escala-trabalho/"
        )
        ritmo = page.get_by_role("button", name="Ritmo", exact=True)
        ritmo.focus()
        ritmo.press("Enter")
        expect(ritmo).to_have_attribute("aria-pressed", "true")
        expect(page.locator("#projectTitle")).to_have_text("Ritmo")
        expect(page.locator("#projectActions a")).to_have_count(1)
        page.get_by_role("button", name="Smart Market", exact=True).click()
        expect(page.locator("#projectTitle")).to_have_text("Smart Market")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        pdf = context.request.get(url + "assets/cv/curriculo-vinicius-lima.pdf")
        assert pdf.ok and pdf.body().startswith(b"%PDF")


def main():
    root = Path(__file__).resolve().parents[1] / "docs"
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=root)) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.getenv("SIMULADOR_BROWSER") or None)
            for width in (320, 390, 1440):
                check(browser, url, width)
                print(f"PASS: portfolio, 3 featured projects, keyboard and CV at {width}px")
            with browser.new_context(java_script_enabled=False, viewport={"width": 320, "height": 780}) as context:
                page = context.new_page()
                page.goto(url)
                expect(page.locator("#introGate")).to_be_hidden()
                expect(page.get_by_role("link", name="Escalou", exact=True)).to_be_visible()
                expect(page.get_by_role("link", name="Ritmo", exact=True)).to_be_visible()
            print("PASS: featured projects remain reachable without JavaScript")
            browser.close()
        server.shutdown()


if __name__ == "__main__":
    main()
