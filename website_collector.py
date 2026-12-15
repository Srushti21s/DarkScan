
import socket
import ipaddress
import time

from urllib.parse import urlparse
from functools import lru_cache
from playwright.sync_api import sync_playwright


class AccessRestricted(Exception):
    pass


@lru_cache(maxsize=256)
def validate_hostname(hostname):

    addresses = socket.getaddrinfo(hostname, None)

    for address in addresses:

        ip = ipaddress.ip_address(address[4][0])

        if not ip.is_global:
            raise ValueError("Only public websites are supported.")


def validate_url(url):

    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Invalid URL protocol.")

    if not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Invalid website URL.")

    validate_hostname(parsed.hostname)

    return url


def validate_content(title, text):

    combined = (title + " " + text[:500]).lower()

    blocked_messages = [
        "access denied",
        "verify you are human",
        "checking your browser",
        "just a moment",
        "unusual traffic",
        "request blocked",
        "captcha verification",
        "403 forbidden"
    ]

    if any(message in combined for message in blocked_messages):

        raise AccessRestricted(
            "The website restricts automated access. "
            "Please upload its HTML or a screenshot."
        )

    if len(text.strip()) < 30:

        raise ValueError(
            "Insufficient readable content was extracted."
        )


def extract_elements(page):

    return page.evaluate("""
        () => Array.from(
            document.querySelectorAll(
                'button, a, input, select, textarea, ' +
                '[role="dialog"], [role="button"], ' +
                '[role="checkbox"]'
            )
        ).filter(el => {

            const rect = el.getBoundingClientRect();
            const style = getComputedStyle(el);

            return rect.width > 0 &&
                   rect.height > 0 &&
                   style.visibility !== 'hidden' &&
                   style.display !== 'none';

        }).slice(0, 1500).map(el => {

            const style = getComputedStyle(el);
            const rect = el.getBoundingClientRect();

            return {

                tag: el.tagName,

                text: (
                    el.innerText ||
                    el.getAttribute('aria-label') ||
                    (el.labels ? Array.from(el.labels)
                        .map(label => label.innerText)
                        .join(' ') : '') ||
                    ''
                ).trim(),

                type: el.getAttribute('type'),

                role: el.getAttribute('role'),

                checked:
                    el.checked === true ||
                    el.getAttribute('aria-checked') === 'true',

                disabled:
                    el.disabled === true ||
                    el.getAttribute('aria-disabled') === 'true',

                color: style.color,

                background: style.backgroundColor,

                font_size: style.fontSize,

                width: rect.width,

                height: rect.height

            };
        })
    """)


def scan_with_browser(engine, url, engine_name):

    browser = engine.launch(headless=True)

    try:

        context = browser.new_context(
            viewport={"width": 1440, "height": 900},
            service_workers="block",
            accept_downloads=False
        )

        def check_request(route):

            try:

                validate_url(route.request.url)

            except Exception:

                route.abort()
                return

            if route.request.resource_type in [
                "media", "font"
            ]:

                route.abort()

            else:

                route.continue_()

        context.route("**/*", check_request)

        page = context.new_page()

        page.set_default_timeout(10000)

        response = page.goto(
            url,
            wait_until="commit",
            timeout=20000
        )

        if response:

            if response.status in [401, 403, 429]:

                raise AccessRestricted(
                    f"Website returned HTTP {response.status}. "
                    "Automated access is restricted."
                )

            if response.status >= 400:

                raise ValueError(
                    f"Website returned HTTP {response.status}."
                )

        page.locator("body").wait_for(
            state="visible",
            timeout=10000
        )

        page.wait_for_timeout(3000)

        title = page.title()

        text = page.locator("body").inner_text(
            timeout=10000
        )

        validate_url(page.url)

        validate_content(title, text)

        elements = extract_elements(page)

        return {

            "url": page.url,

            "title": title,

            "text": text,

            "elements": elements,

            "method": engine_name,

            "coverage": "Single rendered webpage",

            "scan_status": "Content extracted",

            "characters_scanned": len(text),

            "elements_scanned": len(elements)

        }

    finally:

        browser.close()


def collect_website(url):

    start_time = time.monotonic()

    validate_hostname.cache_clear()

    url = url.strip()

    if not url.startswith(("http://", "https://")):

        url = "https://" + url

    validate_url(url)

    errors = []

    with sync_playwright() as p:

        browsers = [

            ("Chromium", p.chromium),

            ("Firefox", p.firefox),

            ("WebKit", p.webkit)

        ]

        for name, engine in browsers:

            print(f"Trying {name}...")

            try:

                result = scan_with_browser(
                    engine,
                    url,
                    name
                )

                result["duration"] = round(
                    time.monotonic() - start_time,
                    2
                )

                result["previous_attempts"] = errors

                print(f"Extraction successful using {name}")

                return result

            except AccessRestricted:

                raise

            except Exception as error:

                errors.append({
                    "method": name,
                    "error": str(error)[:300]
                })

                print(f"{name} extraction failed.")

    raise ValueError(
        "Unable to extract reliable content using "
        "the available browser engines. "
        "Please check the URL or upload the page HTML."
    )


if __name__ == "__main__":

    url = input("Enter website or web app URL: ")

    try:

        result = collect_website(url)

        print("\nSCAN SUCCESSFUL")

        print("Website:", result["title"])
        print("Actual URL:", result["url"])
        print("Extraction method:", result["method"])
        print("Scan coverage:", result["coverage"])
        print("Scan duration:", result["duration"], "seconds")

        print(
            "Characters scanned:",
            result["characters_scanned"]
        )

        print(
            "Interface elements:",
            result["elements_scanned"]
        )

        print("\nACTUAL EXTRACTED CONTENT:\n")

        print(result["text"][:3000])

    except Exception as error:

        print("\nSCAN FAILED:", error)
