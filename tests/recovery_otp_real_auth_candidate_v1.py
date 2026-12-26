"""Recovery OTP vs legacy PKCE link using isolated real GoTrue and captured Mailpit mail."""
import base64, hashlib, json, os, re, time
from html.parser import HTMLParser
from urllib.parse import urlencode,urlsplit,parse_qs
from urllib.request import Request,build_opener,HTTPRedirectHandler,ProxyHandler
from urllib.error import HTTPError,URLError
AUTH='http://127.0.0.1:9999';MAIL='http://127.0.0.1:8025';SITE='http://127.0.0.1:18766/'
A='otp-fixture-1@example.invalid';B='otp-fixture-2@example.invalid'
OLD='isolated-recovery-old';NEW='isolated-recovery-new'
OTP_LENGTH=int(os.environ.get('SAKURA_FIXTURE_OTP_LENGTH','6'));assert OTP_LENGTH in (6,8)
class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None
opener=build_opener(ProxyHandler({}),NoRedirect())
def req(url,payload=None,bearer=None,expected=200,method=None):
 assert url.startswith(AUTH+'/') or url.startswith(MAIL+'/')
 headers={'Content-Type':'application/json'}
 if bearer:headers['Authorization']='Bearer '+bearer
 request=Request(url,data=json.dumps(payload).encode() if payload is not None else None,headers=headers,method=method)
 try:r=opener.open(request,timeout=8)
 except HTTPError as exc:r=exc
 with r:
  assert r.status in (expected if isinstance(expected,tuple) else (expected,)),('unexpected status',urlsplit(url).path,r.status)
  if 300<=r.status<400:return r.headers['Location']
  return json.load(r) if r.headers.get_content_type()=='application/json' else {}
def challenge(v):return base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).decode().rstrip('=')
def recover(email,verifier):
 req(AUTH+'/recover?'+urlencode({'redirect_to':SITE}),{'email':email,'code_challenge':challenge(verifier),'code_challenge_method':'s256'})
class Links(HTMLParser):
 def __init__(self):super().__init__();self.links=[]
 def handle_starttag(self,t,attrs):
  h=dict(attrs).get('href','')
  if t=='a' and h.startswith(AUTH+'/verify?'):self.links.append(h)
def get_mail(email,signup=False):
 for _ in range(20):
  try:
   box=req(MAIL+'/api/v1/messages')
   matches=[r for r in box.get('messages',[]) if any(x['Address']==email for x in r.get('To',[]))]
   if matches:
    if not signup:
     matches=[x for x in matches if x["Subject"]=="Reset Password"]
     if not matches:time.sleep(.5);continue
    assert len(matches)==1
    msg=req(MAIL+'/api/v1/message/'+matches[0]['ID'])
    html=msg['HTML']
    if signup:
     links=Links();links.feed(html);assert len(links.links)==1
     return links.links[0]
    m=re.search(r'<strong>([0-9]{'+str(OTP_LENGTH)+r'})</strong>',html);assert m,'full numeric code not in fixture template'
    links=Links();links.feed(html);assert len(links.links)==1,'legacy link absent'
    return m.group(1),links.links[0]
  except URLError:pass
  time.sleep(0.5)
 raise AssertionError('mail not captured')
def login(email,pwd,expected=200):
 return req(AUTH+'/token?grant_type=password',{'email':email,'password':pwd},expected=expected)
def verify(email,code,expected=200):
 return req(AUTH+'/verify',{'email':email,'token':code,'type':'recovery'},expected=expected)
def main():
 va='fixture-pkce-a-'+'a'*40;vb='fixture-pkce-b-'+'b'*40
 ua=login(A,OLD)['user']['id'];ub=login(B,OLD)['user']['id'];assert ua!=ub
 recover(A,va);ca,la=get_mail(A)
 bad='0'*OTP_LENGTH if ca!='0'*OTP_LENGTH else '1'*OTP_LENGTH
 verify(A,bad,(400,403));verify(B,ca,(400,403))
 # Direct POST of email OTP from PKCE-generated recovery must not require a
 # browser verifier. It is still an email-possession proof (not an admin token).
 session=verify(A,ca);assert session['user']['id']==ua and session['user']['email']==A
 assert session.get('access_token')
 verify(A,ca,(400,403))
 req(AUTH+'/user',{'password':NEW},bearer=session['access_token'],method='PUT')
 login(A,OLD,(400,401,403));assert login(A,NEW)['user']['id']==ua
 assert login(B,OLD)['user']['id']==ub
 # Independently generated second email uses existing link+PKCE exchange.
 recover(B,vb);cb,lb=get_mail(B)
 destination=req(lb,expected=(302,303))
 assert urlsplit(destination).netloc==urlsplit(SITE).netloc
 auth_code=parse_qs(urlsplit(destination).query)['code'][0]
 got=req(AUTH+'/token?grant_type=pkce',{'auth_code':auth_code,'code_verifier':vb})
 assert got['user']['email']==B and got['user']['id']==ub and got.get('access_token')
 verify(B,cb,(400,403))
 assert login(B,OLD)['user']['id']==ub
 print(f'PASS isolated real {OTP_LENGTH}-digit recovery code, wrong code/email, replay, password change, unrelated user, independent PKCE email link')
C='otp-new-athlete@example.invalid'
def journey():
 created=req(AUTH+'/signup?'+urlencode({'redirect_to':SITE}),{'email':C,'password':OLD})
 assert not created.get('access_token')
 login(C,OLD,(400,401,403))
 link=get_mail(C,signup=True)
 destination=req(link,expected=(302,303))
 assert destination.startswith(SITE) and 'error' not in destination
 original=login(C,OLD)
 assert original['user']['id']==created['id']
 time.sleep(1.1)
 recover(C,'isolated-new-athlete-verifier-'+'x'*40)
 code,_=get_mail(C)
 session=verify(C,code)
 assert session['user']['id']==created['id']
 req(AUTH+'/user',{'password':NEW},bearer=session['access_token'],method='PUT')
 verify(C,code,(400,403))
 login(C,OLD,(400,401,403))
 logged=login(C,NEW)
 user=req(AUTH+'/user',bearer=logged['access_token'])
 assert user['id']==created['id'] and user['email_confirmed_at']
 from uuid import UUID
 print(UUID(user['id']))

if __name__=='__main__':
 import sys
 if sys.argv[1:]==['journey']:journey()
 else:main()
