"""Chromium synthetic commissioning fixture; never communicates with actual provider."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
ROOT=Path(__file__).resolve().parents[1]/'public'
SITE='https://p34-fixture.invalid'
def run(browser,width):
 context=browser.new_context(viewport={'width':width,'height':800},service_workers='block')
 state={'active':False,'verified':False,'sent':False,'requests':[]};errors=[];unexpected=[]
 def route(r):
  url=r.request.url
  if not url.startswith(SITE+'/'):unexpected.append(url);r.abort();return
  path=url.removeprefix(SITE)
  if path=='/api/portfolio':
   b=r.request.post_data_json;a=b['action'];state['requests'].append(a)
   assert a in ('commissioning-mode','session','verification-send','verification-confirm','login','logout'),a
   if a=='commissioning-mode':d={'status':'OWNER_VERIFICATION_ONLY'}
   elif a=='session':
    if not state['active']:r.fulfill(status=401,json={'status':'AUTHENTICATION_REQUIRED'});return
    d={'status':'AUTHENTICATED'}
   elif a=='verification-send':
    assert b=={'action':a,'email':'owner@example.test'};state['sent']=True;d={'status':'CODE_REQUEST_ACCEPTED'}
   elif a=='verification-confirm':
    assert state['sent'] and b=={'action':a,'email':'owner@example.test','otp':'123456'};state['verified']=True;d={'status':'VERIFICATION_SUBMITTED_SIGN_IN'}
   elif a=='login':
    assert state['verified'] and b=={'action':a,'email':'owner@example.test','password':'synthetic-only'};state['active']=True;d={'status':'AUTHENTICATED'}
   else:state['active']=False;d={'status':'SIGNED_OUT'}
   r.fulfill(status=200,json=d);return
  assets={'/owner-verification.html':('owner-verification.html','text/html'),'/owner-verification.js':('owner-verification.js','application/javascript'),'/style.css':('style.css','text/css')}
  if path not in assets:unexpected.append(path);r.abort();return
  name,typ=assets[path];r.fulfill(status=200,content_type=typ,body=(ROOT/name).read_bytes())
 context.route('**/*',route);page=context.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.goto(SITE+'/owner-verification.html')
 page.locator('#controls').wait_for();page.wait_for_function("document.getElementById('state').textContent.includes('Ready for email verification')")
 assert not any(a.startswith('verification') for a in state['requests'])
 page.locator('#email').fill('owner@example.test');page.locator('#send').click();page.get_by_text('कोड अनुरोध स्वीकार / Code request accepted').wait_for()
 page.locator('#otp').fill('123456');page.locator('#verify button').click();page.get_by_text('अब मौजूदा पासवर्ड से साइन इन करें / Sign in with existing password').wait_for();assert page.locator('#otp').input_value()=='' and not state['active']
 page.locator('#password').fill('synthetic-only');page.locator('#login button').click();page.locator('#logout').wait_for();assert page.locator('#password').input_value()=='' and state['active']
 page.reload();page.locator('#logout').wait_for();assert state['requests'].count('verification-send')==1
 page.locator('#logout').click();page.locator('#controls').wait_for();assert not state['active']
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 assert not errors and not unexpected,(errors,unexpected);context.close();print(f'PASS Chromium {width}px synthetic explicit verification, no implicit email, reload/logout, no private read')
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.getenv('P34_CHROMIUM_EXECUTABLE') or None,headless=True,args=['--no-sandbox','--disable-background-networking'])
 try:
  for width in (1440,390):run(browser,width)
 finally:browser.close()
