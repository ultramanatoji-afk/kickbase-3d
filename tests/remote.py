"""Opt-in two-machine smoke. One independent runner per player, no transport mocks."""
import hashlib
import os
import sys
import time
from playwright.sync_api import sync_playwright

site = 'https://kickbase-v4-lab.energeticgoldfinch256.chatgpt.site/'
target=os.getenv('MATCH_TARGET','lab')
if target=='checkout':
    import threading, http.server
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    server=http.server.ThreadingHTTPServer(('127.0.0.1',8131),Quiet)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    site='http://127.0.0.1:8131/'
elif target=='stable':
    site='https://ultramanatoji-afk.github.io/kickbase-3d/'
role = sys.argv[1]
host = role == 'host'
ticket = hashlib.sha256(os.environ['PAIR'].encode()).digest()[:14]
version = '4.7.3' if target=='stable' else '4.8.1-dev'
invite = site + '?v=' + version + '&room=4a42' + ticket.hex() + '&openExternalBrowser=1'
stage = 'launch'


def play(w):
    global stage
    b = w.chromium.launch(executable_path=os.environ['CHROME'], args=['--enable-unsafe-swiftshader'])
    width, height = (390, 844) if host else (1024, 768)
    p = b.new_page(viewport=dict(width=width, height=height), has_touch=True)
    p.set_default_timeout(90000)
    try:
        stage = 'invite'
        if host:
            # Only replace the one room-id draw so the other VM can reconstruct the URL.
            p.add_init_script("""{
              const original = crypto.getRandomValues;
              crypto.getRandomValues = function(a) {
                if (a instanceof Uint8Array && a.length === 14) {
                  delete crypto.getRandomValues;
                  a.set(%s);
                  return a;
                }
                return original.call(this,a);
              };
            }""" % list(ticket))
            p.goto(site+'?metrics=1')
            p.tap('#titleOnline')
            assert p.input_value('#inviteBox input') == invite
        else:
            time.sleep(35)
            p.goto(invite+'&metrics=1')
            stage = 'join'
            for attempt in range(10):
                # The retry caption persists during a pending request and after
                # the lineup opens. Only a visible, enabled retry is actionable.
                state = p.wait_for_function('''() => {
                    if (!document.querySelector('#lineupScreen').hidden) return 'lineup';
                    const button = document.querySelector('#titleOnline');
                    if (!button.disabled && button.offsetWidth &&
                        button.textContent === '招待に再接続') return 'retry';
                }''').json_value()
                if state == 'lineup':
                    break
                print('retry unclaimed invitation', attempt+1)
                p.wait_for_timeout(4000)
                p.tap('#titleOnline:enabled')
        stage = 'lineup'
        p.wait_for_selector('#lineupStart')
        if host:
            p.select_option('#innings','5')
        else:
            p.wait_for_function("document.getElementById('innings').value==='5'")
            assert p.is_disabled('#innings')
        p.tap('#lineupStart')
        stage = 'start'
        p.wait_for_function('!!window.kickbaseMetrics && !!document.body.dataset.role')
        # data-role is already 'attack' on the title screen. Read it only
        # after the match has rendered and the lineup has disappeared.
        p.wait_for_selector('#lineupScreen', state='hidden')
        p.wait_for_function("Number.isFinite(kickbaseMetrics.frame) && Number.isFinite(kickbaseMetrics.play)")
        p.wait_for_function("document.body.dataset.role==='defense' ? !!document.querySelector('#pitchBtn').offsetWidth : !!document.querySelector('#oneHandPad').offsetWidth")
        side = p.get_attribute('body', 'data-role')
        print(role, 'ready', side)
        assert side in ('defense', 'attack')
        p.wait_for_function("document.querySelector('#scoreTable tr').cells.length===8")
        assert p.locator('#scoreTable tr').first.locator('th').all_text_contents()[-2:]==['R','H']
        if target=='checkout':
            stage='resume'
            p.wait_for_selector('#connectionState [aria-label="接続済み"]')
            if not host:
                p.wait_for_timeout(1500)
                p.evaluate("dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))")
            p.wait_for_selector('#connectionState [aria-label="再接続中…"]')
            if not host:
                p.wait_for_timeout(2500)
                p.evaluate("dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))")
            p.wait_for_selector('#connectionState [aria-label="接続済み"]')
            print(role,'resumed')
        stage = 'pitch'
        if side == 'defense':
            # A central pitch can hit a stationary batter and start a play.
            # Use the outside edge of the slider for this called-pitch test.
            p.locator('#aimSlider').press('End')
            assert p.input_value('#aimSlider')=='8'
            p.tap('#pitchBtn')
        p.wait_for_function("+strikeCount.textContent + +ballCount.textContent === 1")
        strikes, balls, route = p.evaluate('[strikeCount.textContent,ballCount.textContent,kickbaseMetrics.route]')
        assert (strikes, balls) in [('1', '0'), ('0', '1')]
        assert route in ('rtc', 'firebase')
        print(role, side, route, 'strikes', strikes, 'balls', balls)
        with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
            print(f'{role}={side}-{strikes}-{balls}', file=out)
        p.wait_for_timeout(12000 if host else 8000)
    except Exception:
        if stage=='pitch':
            print('pitch counters',p.evaluate('[kickbaseMetrics.play,kickbaseMetrics.tick,kickbaseMetrics.queue,kickbaseMetrics.received,strikeCount.textContent,ballCount.textContent,document.querySelector("#call").textContent]'))
        status = p.text_content('#titleStatus', timeout=2000) or ''
        for word in ['Firebase', 'タイムアウト', '参加', '接続', '権限', '通信', 'バージョン']:
            if word in status:
                print('status:', word)
        raise
    finally:
        p.close(run_before_unload=True)
        b.close()


try:
    with sync_playwright() as pw:
        play(pw)
except Exception as error:
    # Playwright exceptions can contain invitation links.
    sys.exit(f'{role} {stage}: {type(error).__name__}')
