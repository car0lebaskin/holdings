"""Offline browser regression suite. See README for the mock build parameters."""
import os
import time

from playwright.sync_api import sync_playwright
p=sync_playwright().start()
b=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
page=b.new_page(reduced_motion='reduce')
page.route('**/*',lambda r:r.abort())
page.set_default_timeout(8000)
base='http://127.0.0.1:5173/'
page.route(base+'**', lambda r:r.fulfill(path='dist/'+(r.request.url.split('?')[0].split('#')[0][len(base):] or 'index.html')))
def size(w): page.set_viewport_size({'width':w,'height':850})

errors=[]
page.on('pageerror',lambda e:errors.append(str(e)))
def click(sel):page.locator(sel).first.click()
def btn(t):page.get_by_role("button",name=t,exact=True).first.click()
def tab(t):page.get_by_role('tab',name=t,exact=True).click()
def check(name):
 x=page.evaluate('''()=>[...document.querySelectorAll("body *")].filter(x=>x.clientWidth>0&&x.scrollWidth>x.clientWidth+2&&x.children.length<3&&x.tagName!=="INPUT"&&x.tagName!=="TEXTAREA").map(x=>[x.className,x.scrollWidth-x.clientWidth]).slice(0,6)''')
 assert not [el for el in x if el[0] not in ('hero','wrap hero-grid')], (name,x)
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
for w in [320,375,390,768,1024,1440]:
 size(w)
 page.goto(base+'landing.html')
 page.wait_for_selector('#host-rows .demo-person')
 bounds=page.evaluate('''()=>['.hero-proof','.phone','.hero-art'].map(s=>{let r=document.querySelector(s).getBoundingClientRect();return [Math.round(r.top),Math.round(r.bottom)]})''')
 if w<=860: assert bounds[1][0]>bounds[0][1], 'Phone overlaps hero copy'
 check('landing')
 if w<620:
  click('#menu');click('.nav a[href="#demo"]')
 page.select_option('#add-player','2')
 click('#add-button');click('#use-demo-sign');click('#confirm-sign')
 assert page.inner_text('#player-total')=='RM 600'
 check('player')
 click('#tab-settle');click('#simulate')
 assert page.locator('.pay-line').count()==2
 check('settle')

 click('#reset-demo')
 assert page.inner_text('#host-total')=='RM 1,600'
 click('.nav-cta')
 page.wait_for_selector('form')
 check('auth')
 btn('Explore a sample table')
 click('.guest-person')
 check('guest')
 btn('View full table')
 check('table')
 tab('Cash out');check('cashout')
 tab('Settle');check('settle')
 btn('Exit demo')
assert not errors,errors
print('public OK')

user=dict(id='user',email='qa@example.test',aud='authenticated',role='authenticated')
games=[];seats=[];ledger=[];profiles=[]
stamp='2026-01-01T00:00:00Z'
def api(r):
 req=r.request
 route=req.url.split('?')[0].split('/')[-1]
 method=req.method
 data=req.post_data_json if method in ('POST','PATCH') and 'json' in req.headers.get('content-type','') else {}
 out=[]
 if route=='user':out=user
 elif 'storage/v1/' in req.url:out={'Key':'mock'}
 elif route=='holdings_games':
  if method=='POST':
   out=dict(**data,id='g',status='live',invite_token='a'*36,started_at=stamp,deleted_at=None);games.append(out)
  elif method=='PATCH':games[0].update(data);out=games[0]
  else:out=games[0] if 'vnd.pgrst.object' in req.headers.get('accept','') and games else games
 elif route=='holdings_seats':out=seats
 elif route=='holdings_profiles':out=profiles
 elif route=='holdings_ledger':
  if method=='POST':
   out=dict(**data,created_at=stamp,voided_at=None);ledger.append(out)
  elif 'id=eq.' in req.url and '&id=eq.' in req.url:out=[]
  else:out=ledger
 elif route=='holdings_seat_and_buyin':
  name=data['p_display_name']
  seat=dict(id=name,profile_id=name,display_name_snapshot=name,game_id='g',created_at=stamp)
  pr=dict(id=name,display_name=name,avatar_path=None)
  tx=dict(id=name,seat_id=name,owner_id='user',game_id='g',kind='buyin',amount_cents=data['p_amount_cents'],created_at=stamp,signature_path='mock',voided_at=None)
  seats.append(seat);profiles.append(pr);ledger.append(tx)
  out=dict(seat=seat,transaction=tx,profile=pr)
 elif route=='holdings_guest_snapshot':
  out=dict(scope='player',players=[dict(seat_id='a',name='Test Guest',avatar_path=None)],transactions=[dict(id='t',seat_id='a',kind='buyin',amount_cents=50000,created_at=stamp)],game=dict(id='g',title='Test Table',currency='RM',stakes='1/2',status='live',started_at=stamp))
 r.fulfill(json=out,headers={'access-control-allow-origin':'*'})
page.route('https://example.supabase.co/**',api)
size(375)
page.goto(base+'#join='+'a'*36)
page.wait_for_selector('.guest-buyin-amount')
assert '500.00' in page.inner_text('.guest-buyin-amount') and not page.locator('.guest-view-table').count()
btn('Leave guest view')
page.evaluate("val=>localStorage.setItem('sb-example-auth-token',JSON.stringify(val))",dict(access_token='test',refresh_token='test',expires_at=int(time.time()+3600),user=user))
page.reload()
def sign():
 c=page.locator('.sig-canvas')
 c.scroll_into_view_if_needed()
 box=c.bounding_box()
 page.mouse.move(box['x']+10,box['y']+45)
 page.mouse.down()
 page.mouse.move(box['x']+95,box['y']+65,steps=6)
 page.mouse.up()
 page.get_by_text('Signature captured').wait_for()
try:
 btn('New game')
 page.keyboard.press('Escape')
 page.locator('.sheet').wait_for(state='hidden')
 btn('New game')
 page.get_by_label('Table name').fill('Friday Game')
 page.get_by_label('Standard buy-in').fill('100')
 btn('Create table')
 for name in ['Alex','Jamie']:
  btn('Add player')
  page.get_by_label('New player name').fill(name)
  if name=='Alex':
   sign()
   page.get_by_label('New player name').fill('Other')
   assert page.locator('.sheet-action-footer button').is_disabled()
   page.get_by_label('New player name').fill(name)
  sign()
  check('seat')
  btn('Seat & record buy-in')
  page.locator('.sheet').wait_for(state='hidden')
 btn('Record buy-in for Alex')
 sign()
 page.locator('.amount-input').fill('50')
 assert page.locator('.sheet-action-footer button').is_disabled()
 sign()
 btn('Confirm buy-in')
 page.get_by_text('150.00 · 2 buy-ins',exact=False).wait_for()
 tab('Cash out')
 for amount in ['250','0']:
  btn('Cash out')
  page.locator('.amount-input').fill(amount)
  sign()
  check('out')
  btn('Confirm cash-out')
  page.locator('.sheet').wait_for(state='hidden')
  page.locator('.pending-panel').wait_for(state='hidden')
 tab('Settle')
 page.wait_for_selector('.transfer-row')
 assert '100.00' in page.inner_text('.transfer-row')
 check('settle')
 btn('Close game');btn('Confirm close game')
 assert 'Jamie pays Alex' in page.locator('textarea').input_value()
 assert games[0]['status']=='closed'
 with page.expect_download() as download:
  btn('Download .txt summary')
 assert 'Jamie pays Alex' in download.value.path().read_text()
 btn('Close')
 btn('All games')
 btn('Stats')
 page.get_by_text('RM lifetime P&L').wait_for()
 btn('History')
 page.get_by_text('Friday Game',exact=True).first.wait_for()
 assert not errors,errors
 print('host OK',len(ledger))
finally:
 if errors: print(errors)
 b.close()
 p.stop()
