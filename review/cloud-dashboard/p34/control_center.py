"""Read-only owner-reviewed control index. Never reads archives, URLs or databases."""
import errno,hashlib,json,os,re,stat,threading,unicodedata
from datetime import datetime,timezone,timedelta,date
from urllib.parse import urlsplit

PIN='P34_EXPECTED_CONTROL_CENTER_SHA256'
FILE='/etc/secrets/p34-control-center.json'
MAX_BYTES=512*1024
MAX_AGE=timedelta(hours=48)
SHA=re.compile(r'[0-9a-f]{64}\Z')
ID=re.compile(r'[A-Za-z0-9_-]{1,80}\Z')
TASK_ID=re.compile(r'[a-z0-9-]{1,80}\Z')
OWNER=re.compile(r'[A-Za-z0-9-]{1,39}\Z')
ARCHIVE=re.compile(r'P(?:[0-2][0-9]|3[0-4])\Z')
HOST=re.compile(r'[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?\Z')
DIGIT_ID=r'[1-9][0-9]{0,19}'
DRIVE_ID=r'[A-Za-z0-9_-]{10,160}'
CLASSES={'LIVE_VERIFIED','SOURCE_ONLY','REVIEW','HOLD','HISTORICAL','UNKNOWN'}
ROLES={'CURRENT_APP','CURRENT_SOURCE','LATEST_ARTIFACT','ARCHIVE_FOLDER','HISTORICAL','REVIEW'}
SINGLE_ROLES=ROLES-{'HISTORICAL','REVIEW'}
AUDIENCE={'OWNER_ONLY','PUBLIC','PROTECTED','UNKNOWN'}
TASK_STATUS={'TODO','IN_PROGRESS','DONE','CANCELLED'}
WAITING={'OWNER','ASSISTANT','OTHER','NONE','UNKNOWN'}
ROOT_KEYS={'schema_version','manifest_id','generated_at','allowed_hosts','github_owner','projects','tasks'}
PROJECT_KEYS={'id','name','status','status_class','summary','next_review','verified_date','task_ids','links','archive_project_id'}
LINK_KEYS={'role','audience','label','url','verified_date','version','sha256'}
TASK_KEYS={'id','name','status','blocked','waiting_on','next_review','updated_at','project_ids'}

class InvalidManifest(ValueError):pass
# Fixed allowlisted categories only. Do not include provider exception text, path,
# hash, account, source records or secret values in the owner-facing response.
ADMISSION_REASONS=frozenset({'PIN_INVALID','FILE_MISSING','FILE_TYPE_OR_SYMLINK','FILE_SIZE','FILE_ACCESS','HASH_MISMATCH','SCHEMA_INVALID','TIME_INVALID','INTERNAL'})
class AdmissionFailure(InvalidManifest):
    def __init__(self,reason):
        self.reason=reason if reason in ADMISSION_REASONS else 'INTERNAL'
        super().__init__('CONTROL_CENTER_UNAVAILABLE')
class UnavailableControlCenter:
    def __init__(self,reason):
        self._reason=reason if reason in ADMISSION_REASONS else 'INTERNAL'
    def read(self):
        return {**empty('CONTROL_CENTER_UNAVAILABLE'),'admission_reason':self._reason}
def require(flag):
    if not flag:raise InvalidManifest('CONTROL_CENTER_INVALID')
def exact(v,keys):return type(v) is dict and set(v)==keys
def match(p,s):return type(s) is str and p.fullmatch(s) is not None
def as_text(v,n,nonempty=False):
    # No URL/credential/email-bearing prose, control/bidi/zero-width/surrogate chars,
    # or markup. Original-language summaries are curated, not raw transcript.
    require(type(v) is str and len(v)<=n and (not nonempty or bool(v.strip())))
    require(v==v.strip() and all(unicodedata.category(c) not in ('Cc','Cf','Cs') for c in v))
    require(not re.search(r'https?://|www\.|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|<[^>]*>|-----BEGIN |\b(?:password|secret|credential|bearer|api[_ -]?key)\s*[:=]',v,re.I))
    return v
def timestamp(v):
    require(type(v) is str and re.fullmatch(r'20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',v) is not None)
    try:return datetime.strptime(v,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
    except ValueError:raise InvalidManifest('CONTROL_CENTER_INVALID') from None
def day(v,asof):
    if v is None:return
    require(type(v) is str and re.fullmatch(r'20\d{2}-\d{2}-\d{2}',v) is not None)
    try:d=date.fromisoformat(v)
    except ValueError:raise InvalidManifest('CONTROL_CENTER_INVALID') from None
    require(d<=asof.date())
def unique_list(v,limit,pattern):
    require(type(v) is list and len(v)<=limit and all(match(pattern,x) for x in v) and len(set(v))==len(v))
    return v
def allowed_host(h,owner):
    if not match(HOST,h) or '..' in h or not all(0<len(x)<=63 and not x.startswith('-') and not x.endswith('-') for x in h.split('.')):return False
    return h.endswith(('.chatgpt.site','.onrender.com','.vercel.app')) or h==owner.casefold()+'.github.io'
def safe_url(v,hosts,owner):
    if type(v) is not str or not 0<len(v)<=700 or not v.isascii() or not v.startswith('https://') or any(c in v for c in ('?','#','\\','%','@')) or any(ord(c)<=32 or ord(c)==127 for c in v):return False
    try:u=urlsplit(v)
    except ValueError:return False
    h=u.hostname or ''
    if u.scheme!='https' or not h or u.netloc!=h or u.username or u.password or u.query or u.fragment or not match(HOST,h):return False
    p=u.path
    if any(x in ('.','..') for x in p.split('/')) or '//' in p:return False
    if h=='drive.google.com':return bool(re.fullmatch(r'/file/d/'+DRIVE_ID+r'/view|/drive/folders/'+DRIVE_ID,p))
    if h=='docs.google.com':return bool(re.fullmatch(r'/(?:document|spreadsheets|presentation)/d/'+DRIVE_ID+r'/(?:edit|view)',p))
    if h=='github.com':
        m=re.fullmatch(r'/([A-Za-z0-9-]{1,39})/([A-Za-z0-9_.-]{1,100})(?:/(?:pull/'+DIGIT_ID+r'|issues/'+DIGIT_ID+r'|commit/[0-9a-f]{40}|actions/runs/'+DIGIT_ID+r'))?/?',p)
        return bool(m and m[1].casefold()==owner.casefold() and m[2] not in ('.','..'))
    if h not in hosts or not allowed_host(h,owner):return False
    if h.endswith('.github.io'):return bool(re.fullmatch(r'/(?:[A-Za-z0-9._-]{1,100}/){0,6}(?:[A-Za-z0-9._-]{1,100})?',p))
    return p in ('','/')
def pairs(items):
    out={}
    for k,v in items:
        require(k not in out);out[k]=v
    return out
def parse(raw,pin):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES and match(SHA,pin))
    require(hashlib.sha256(raw).hexdigest()==pin)
    try:
        m=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(InvalidManifest('CONTROL_CENTER_INVALID')))
    except (ValueError,UnicodeError,RecursionError):raise InvalidManifest('CONTROL_CENTER_INVALID') from None
    require(exact(m,ROOT_KEYS) and m['schema_version']=='p34-control-center/v1')
    stamp=timestamp(m['generated_at']);require(m['manifest_id']=='pcc-'+stamp.strftime('%Y%m%d-%H%M%SZ'))
    owner=m['github_owner'];require(match(OWNER,owner) and not owner.startswith('-') and not owner.endswith('-'))
    hosts=unique_list(m['allowed_hosts'],100,HOST);require(all(allowed_host(h,owner) for h in hosts))
    projects=m['projects'];tasks=m['tasks']
    require(type(projects) is list and 1<=len(projects)<=80 and type(tasks) is list and len(tasks)<=50)
    pid=set();tid=set();apids=set();links_count=0
    for p in projects:
        require(exact(p,PROJECT_KEYS) and match(ID,p['id']) and p['id'] not in pid);pid.add(p['id'])
        as_text(p['name'],240,True);as_text(p['status'],240,True);require(type(p['status_class']) is str and p['status_class'] in CLASSES)
        as_text(p['summary'],1000);as_text(p['next_review'],600);day(p['verified_date'],stamp);unique_list(p['task_ids'],50,TASK_ID)
        a=p['archive_project_id'];require(a is None or (match(ARCHIVE,a) and a not in apids))
        if a is not None:apids.add(a)
        links=p['links'];require(type(links) is list and len(links)<=8);links_count+=len(links)
        roles=set();identities=set()
        for l in links:
            require(exact(l,LINK_KEYS) and type(l['role']) is str and l['role'] in ROLES and type(l['audience']) is str and l['audience'] in AUDIENCE)
            as_text(l['label'],180,True);day(l['verified_date'],stamp)
            require(l['version'] is None or type(l['version']) is str)
            if l['version'] is not None:as_text(l['version'],200,True)
            require(l['sha256'] is None or match(SHA,l['sha256']))
            if l['url'] is not None:require(l['audience']!='UNKNOWN' and l['verified_date'] is not None and safe_url(l['url'],hosts,owner))
            require(l['audience']!='UNKNOWN' or l['url'] is None)
            ident=(l['role'],l['url'],l['label']);require(ident not in identities);identities.add(ident)
            if l['role'] in SINGLE_ROLES:require(l['role'] not in roles);roles.add(l['role'])
        if p['status_class']=='LIVE_VERIFIED':require(p['verified_date'] is not None and any(l['role']=='CURRENT_APP' and l['url'] is not None for l in links))
    for t in tasks:
        require(exact(t,TASK_KEYS) and match(TASK_ID,t['id']) and t['id'] not in tid);tid.add(t['id'])
        as_text(t['name'],240,True);as_text(t['next_review'],600)
        require(type(t['status']) is str and t['status'] in TASK_STATUS and type(t['blocked']) is bool and type(t['waiting_on']) is str and t['waiting_on'] in WAITING)
        require(timestamp(t['updated_at'])<=stamp);unique_list(t['project_ids'],8,ID)
    pr={p['id']:set(p['task_ids']) for p in projects};tr={t['id']:set(t['project_ids']) for t in tasks}
    require(all(v<=tid for v in pr.values()) and all(v<=pid for v in tr.values()))
    require(all((t in pr[p])==(p in tr[t]) for p in pid for t in tid))
    return m,stamp
def empty(status):
    return {'scope':'owner_reviewed_project_control_center','status':status,'execution_authorized':False,'approval_authorized':False,'manifest':None,'manifest_sha256':None}
class ControlCenter:
    def __init__(self,raw,pin,clock=None):
        self._raw=raw;self._pin=pin;self._clock=clock or (lambda:datetime.now(timezone.utc))
        _,self._stamp=parse(raw,pin)
        now=self._clock()
        if self._stamp>now+timedelta(minutes=5):raise AdmissionFailure('TIME_INVALID')
    def read(self):
        now=self._clock()
        if self._stamp>now+timedelta(minutes=5):return UnavailableControlCenter('TIME_INVALID').read()
        if now-self._stamp>MAX_AGE:return empty('CONTROL_CENTER_STALE')
        # Parse immutable pinned bytes again to avoid caller mutation of a shared object.
        m,_=parse(self._raw,self._pin)
        return {'scope':'owner_reviewed_project_control_center','status':'CONTROL_CENTER_REVIEWED_SNAPSHOT','execution_authorized':False,'approval_authorized':False,'manifest':m,'manifest_sha256':self._pin}
def _read_fixed_file():
    # Exact provider secret-file path only. No caller-supplied paths nor URLs.
    try:fd=os.open(FILE,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    except FileNotFoundError:raise AdmissionFailure('FILE_MISSING') from None
    except OSError as e:
        raise AdmissionFailure('FILE_TYPE_OR_SYMLINK' if e.errno==errno.ELOOP else 'FILE_ACCESS') from None
    try:
        s=os.fstat(fd)
        if not stat.S_ISREG(s.st_mode):raise AdmissionFailure('FILE_TYPE_OR_SYMLINK')
        if not 0<s.st_size<=MAX_BYTES:raise AdmissionFailure('FILE_SIZE')
        with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(MAX_BYTES+1)
        if len(raw)!=s.st_size or len(raw)>MAX_BYTES:raise AdmissionFailure('FILE_SIZE')
        return raw
    except OSError:raise AdmissionFailure('FILE_ACCESS') from None
    finally:os.close(fd)
def load(env,mode,reader=None,clock=None):
    if PIN not in env:return None
    from .backend import Closed
    # Mode is an unrelated approval boundary: never admit outside the exact owner TEST runtime.
    if mode!='owner-test':raise Closed()
    try:
        if not match(SHA,env[PIN]):raise AdmissionFailure('PIN_INVALID')
        raw=(reader or _read_fixed_file)()
        if type(raw) is not bytes or not 0<len(raw)<=MAX_BYTES:raise AdmissionFailure('FILE_SIZE')
        if hashlib.sha256(raw).hexdigest()!=env[PIN]:raise AdmissionFailure('HASH_MISMATCH')
        return ControlCenter(raw,env[PIN],clock)
    except AdmissionFailure as e:return UnavailableControlCenter(e.reason)
    except InvalidManifest:return UnavailableControlCenter('SCHEMA_INVALID')
    except Exception:return UnavailableControlCenter('INTERNAL')

class DeferredControlCenter:
    # The optional mount is never touched at process startup. This object is read only
    # after the existing two owner-authentication gates surround Portfolio.read.
    # At most one worker, one fixed-file admission attempt per process; a slow mount
    # never blocks startup or starts additional workers. No retry or external I/O.
    def __init__(self,pin,reader=None,clock=None,diagnostic=None):
        self._pin=pin;self._reader=reader;self._clock=clock
        self._diagnostic=diagnostic or (lambda stage,state:None)
        self._lock=threading.Lock();self._done=threading.Event()
        self._started=False;self._result=None
    def _mark(self,state):
        # A diagnostics sink failure is not an admission failure and must not
        # cause a thread traceback that could include provider exception details.
        try:self._diagnostic('CONTROL_FILE',state)
        except Exception:pass
    def _run(self):
        result=UnavailableControlCenter('INTERNAL')
        self._mark('BEGIN')
        try:
            result=load({PIN:self._pin},'owner-test',self._reader,self._clock)
            reason=result._reason if isinstance(result,UnavailableControlCenter) else None
            self._mark(reason if reason in ADMISSION_REASONS else 'PASS')
        except Exception:
            result=UnavailableControlCenter('INTERNAL')
            self._mark('INTERNAL')
        finally:
            # Only validated objects or fixed unavailable states may become visible.
            with self._lock:
                self._result=result if isinstance(result,(ControlCenter,UnavailableControlCenter)) else UnavailableControlCenter('INTERNAL')
            self._done.set()
    def read(self):
        with self._lock:
            if not self._started:
                self._started=True
                try:threading.Thread(target=self._run,daemon=True,name='p34-optional-admission').start()
                except Exception:
                    self._result=UnavailableControlCenter('INTERNAL');self._done.set()
        # A short fixed wait for fast local reads, never an unbounded file wait.
        if not self._done.wait(timeout=0.25):return empty('CONTROL_CENTER_PENDING')
        with self._lock:result=self._result
        return result.read()
def defer_load(env,mode,reader=None,clock=None,diagnostic=None):
    if PIN not in env:return None
    from .backend import Closed
    if mode!='owner-test':raise Closed()
    if not match(SHA,env[PIN]):return UnavailableControlCenter('PIN_INVALID')
    return DeferredControlCenter(env[PIN],reader,clock,diagnostic)
