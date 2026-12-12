"""Only for tests whose former position setup used the removed game-file UI.
Normal runs instrument app.mjs via Playwright's local route; bridge runs use
its existing script scope. Neither helper ships in site/ or exposes a UI.
"""
import sys
from pathlib import Path
from playwright.sync_api import expect

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = '--bridge' in sys.argv
HOOK = '''globalThis.__r27TestFixture = {
 position(j){
  const g=games[active], r=replay(j.start,j.initialTurn,j.moves.map(h=>h-1)), goals=[0,0];
  const history=r.history.map(s=>{const item={board:s.board,turn:s.turn,hole:s.move.hole,goals:goals.slice()};goals[s.turn]+=s.move.goals[0];goals[1-s.turn]+=s.move.goals[1];return item});
  Object.assign(g,{start:j.start.slice(),initialTurn:j.initialTurn,human:g.practice?0:j.human,board:r.board,turn:r.turn,goals,history,rev:g.rev+1,pending:null,checking:false,data:null,show:false,note:'',aiNote:'',motion:null,mark:[],celebrate:false,event:'start'});
  saveMatchRecord(g);refresh();
 },record(){return adultMatchRecord(games[active])}
};'''


def install_fixture_route(page):
    if not BRIDGE:
        page.route('**/app.mjs', lambda route: route.fulfill(
            content_type='text/javascript', body=(ROOT/'site/app.mjs').read_text(encoding='utf-8')+'\n'+HOOK))


def ensure_hook(page):
    if BRIDGE:
        page.evaluate(HOOK)


def position_fixture(page, record):
    ensure_hook(page)
    page.evaluate('record=>globalThis.__r27TestFixture.position(record)', record)
    expect(page.locator('.game-stage .board')).to_be_visible()


def game_record(page):
    ensure_hook(page)
    return page.evaluate('()=>globalThis.__r27TestFixture.record()')


def open_match_settings(page):
    details=page.locator('.match-settings')
    if details.count() and details.get_attribute('open') is None:
        details.locator('summary').click()
        expect(details).to_have_attribute('open','')


def match_select(page, label, value):
    open_match_settings(page)
    return page.get_by_label(label).select_option(value)


def match_sound(page, name):
    open_match_settings(page)
    return page.get_by_role('button',name=name,exact=True)


def open_history(page):
    details=page.locator('.match-history')
    if details.get_attribute('open') is None:
        details.locator('summary').click()
