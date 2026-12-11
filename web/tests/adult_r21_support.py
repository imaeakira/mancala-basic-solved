"""Shared regression for the R22 removal and the surviving five sections."""
from playwright.sync_api import expect

HEADINGS = ['1. 初期盤面は先手の勝ち', '2. 序盤の勝ち筋をたどる',
            '3. 選び方の目安はどこまで当たるか', '4. 間違えやすい局面を試す',
            '5. 模擬対局の先後比較']
IDS = ['result-first', 'result-opening', 'result-heuristics', 'result-mistakes', 'result-verification']

def check_removed_section(page):
    expect(page.locator('.result-section > h2')).to_have_text(HEADINGS)
    expect(page.locator('.result-index button')).to_have_text(HEADINGS)
    assert page.locator('.result-section').evaluate_all('xs=>xs.map(x=>x.id)') == IDS
    expect(page.locator('#result-endgame')).to_have_count(0)
    expect(page.locator('.results-host')).not_to_contain_text('終盤の確実な規則')
