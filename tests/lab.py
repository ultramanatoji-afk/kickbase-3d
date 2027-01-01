"""Opt-in public staging checks. Do not log invitations or Playwright URLs."""
import os
from playwright.sync_api import sync_playwright

site = 'https://kickbase-v4-lab.energeticgoldfinch256.chatgpt.site/'
stage = 'launch'


def player(pw, width, height):
    browser = pw.chromium.launch(executable_path=os.getenv('CHROME','/usr/bin/chromium'),
                                 args=['--enable-unsafe-swiftshader'])
    page = browser.new_page(viewport=dict(width=width,height=height),has_touch=True)
    page.set_default_timeout(45000)
    page.on('dialog',lambda d:d.accept())
    return page


def check(pw):
    global stage
    host = player(pw,844,390)
    guest = player(pw,390,844)
    try:
        stage = 'CPU'
        host.goto(site)
        assert host.title().endswith('v4.8.0-dev')
        stage = 'lesson'
        host.tap('#titleLearn')
        host.wait_for_selector('#coach')
        stage = "lesson-skip"
        host.tap('#lessonSkip')
        for _ in range(3): host.tap('#lessonAction')
        host.wait_for_selector('#aimSlider')
        host.tap('#lessonSkip')
        for _ in range(6): host.tap('#lessonAction')
        host.wait_for_selector('#oneHandPad')
        stage = "lesson-end"
        host.tap('#lessonEnd')
        print('lesson OK')
        stage = 'CPU'
        host.tap('#titleCpu')
        host.select_option('#innings','3')
        host.tap('#lineupStart')
        host.wait_for_function("document.querySelector('#scoreTable tr').cells.length===6")
        host.wait_for_function("['ボール接近中','KICK OK'].includes(timingLabel.textContent)")
        host.tap('#oneHandPad')
        host.wait_for_function("['STRIKE','BALL','HIT!','SAFE!','OUT!','FOUL!','HOME RUN!','2BASE HIT!','WALK','ERROR!'].includes(document.querySelector('#call').textContent)")
        print('CPU',host.inner_text('#call'))
        host.tap('#newMatch')
        host.tap('#lineupHome')
        stage = 'invite'
        host.tap('#titleOnline')
        invite = host.input_value('#inviteBox input')
        assert invite.startswith(site+'?v=4.8.0-dev&room=4a42')
        guest.goto(invite)
        stage = 'lineup'
        host.select_option('#innings','5')
        guest.wait_for_function("innings.value==='5'")
        assert guest.is_disabled('#innings')
        for p in (host,guest):
            p.tap('#lineupStart')
        for p in (host,guest):
            p.wait_for_function("document.querySelector('#scoreTable tr').cells.length===8 && document.querySelector('#lineupScreen').hidden")
        stage = 'pitch'
        defense = [p for p in (host,guest) if p.get_attribute('body','data-role')=='defense']
        assert len(defense)==1
        defense[0].locator('#aimSlider').press('End')
        defense[0].tap('#pitchBtn')
        scores = []
        for p in (host,guest):
            p.wait_for_function("+strikeCount.textContent + +ballCount.textContent === 1")
            scores.append(p.evaluate('[strikeCount.textContent,ballCount.textContent,scoreTable.textContent]'))
        assert scores[0]==scores[1] and 'RH' in scores[0][2]
        print('5 innings: strikes/balls',scores[0][:2],'score equal')
        stage = 'leave'
        guest.tap('#newMatch')
        for p in (host,guest):
            p.wait_for_selector('#titleScreen')
        print('exit OK')
    finally:
        for p in (guest,host):
            p.close(run_before_unload=True)


try:
    with sync_playwright() as pw:
        check(pw)
except Exception as exc:
    raise SystemExit(f'{stage}: {type(exc).__name__}') from None
