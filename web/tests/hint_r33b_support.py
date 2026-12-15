"""Observe the current match, including a completed comparison with no ranking."""
from playwright.sync_api import TimeoutError as PlaywrightTimeout

# A hung page is a test failure, never proof that no star should appear.
WATCHDOG_MS = 90_000
PANELS = {'kids': '.hint-note', 'adult': '.match-hints'}


def wait_ranks(page, site, expected='ready'):
    selector = PANELS[site]
    try:
        state = page.wait_for_function("""sel => {
            const state = document.querySelector(sel)?.dataset.hintRankState;
            return (state === 'ready' || state === 'unavailable') && state;
        }""", arg=selector, timeout=WATCHDOG_MS).json_value()
    except PlaywrightTimeout as exc:
        current = page.evaluate('sel=>document.querySelector(sel)?.dataset.hintRankState ?? "absent"', selector)
        raise AssertionError(f'{site}: comparison did not settle, last state={current}') from exc
    assert expected is None or state == expected, f'{site}: comparison finished with {state}, expected {expected}'
    if site == 'kids':
        stars = page.locator('.kid-pit.recommended')
        assert ('おすすめ' in page.locator(selector).inner_text()) == (state == 'ready')
    else:
        stars = page.locator('.match-hints [data-hint-rank="1"]')
    assert bool(stars.count()) == (state == 'ready'), (site, state, stars.count())
    return state
