"""Opt-in public RC smoke. One independent runner per player, no transport mocks."""
import hashlib
import os
import sys
import time
from playwright.sync_api import sync_playwright

site = 'https://kickbase-v4-lab.energeticgoldfinch256.chatgpt.site/'
role = sys.argv[1]
host = role == 'host'
ticket = hashlib.sha256(os.environ['PAIR'].encode()).digest()[:14]
invite = site + '?v=4.0.0-rc&room=4c40' + ticket.hex() + '&openExternalBrowser=1'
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
                p.wait_for_function('''!document.querySelector("#lineupScreen").hidden ||
                    document.querySelector("#titleOnline").textContent === "招待に再接続"''')
                if p.is_visible('#lineupScreen'):
                    break
                print('retry unclaimed invitation', attempt+1)
                p.wait_for_timeout(4000)
                p.tap('#titleOnline')
        stage = 'lineup'
        p.tap('#lineupStart')
        stage = 'start'
        p.wait_for_function('!!window.kickbaseMetrics && !!document.body.dataset.role')
        side = p.get_attribute('body', 'data-role')
        assert side in ('defense', 'attack')
        stage = 'pitch'
        if side == 'defense':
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
