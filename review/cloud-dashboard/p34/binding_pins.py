"""Shared server-only owner-test metadata pin validation; no hosted activation."""
import re
from .backend import Closed,dsn_endpoint
from .control_center import PIN as CONTROL_CENTER_PIN
MAPPING_PIN='P34_EXPECTED_MAPPING_SHA256'
PROJECTION_PIN='P34_EXPECTED_REVIEW_PROJECTION_SHA256'
ATTACHMENT_PIN='P34_EXPECTED_ATTACHMENT_SNAPSHOT_SHA256'
INCREMENT_PIN='P34_EXPECTED_INCREMENT_FIXTURE_SHA256'
ISOLATED_DSN_KEY='P34_ISOLATED_REVIEW_DSN'
ISOLATED_ENDPOINT_KEY='P34_EXPECTED_ISOLATED_REVIEW_ENDPOINT'
OVERLAY_PIN_KEYS=('P34_EXPECTED_WORKSTREAM_OVERLAY_VERSION','P34_EXPECTED_WORKSTREAM_OVERLAY_SNAPSHOT_SHA256','P34_EXPECTED_WORKSTREAM_OVERLAY_INDEX_MANIFEST_SHA256','P34_EXPECTED_WORKSTREAM_OVERLAY_ROWSET_SHA256')
ASSOCIATION_PIN_KEYS=('P34_EXPECTED_SOURCE_ASSOCIATION_VERSION','P34_EXPECTED_SOURCE_ASSOCIATION_MANIFEST_SHA256','P34_EXPECTED_SOURCE_ASSOCIATION_ROWSET_SHA256')
DORMANT_PIN_KEYS=OVERLAY_PIN_KEYS+ASSOCIATION_PIN_KEYS
DATA_PIN_KEYS=(MAPPING_PIN,PROJECTION_PIN,ATTACHMENT_PIN,INCREMENT_PIN,ISOLATED_DSN_KEY,ISOLATED_ENDPOINT_KEY,CONTROL_CENTER_PIN,*DORMANT_PIN_KEYS)
def _digest(v):return type(v) is str and bool(re.fullmatch(r'[0-9a-f]{64}',v))
def review_pins(env):
 """Mapping optional; typed+attachment are paired and require exact mapping digest.
 Increment reader configuration is intentionally unsupported by both host adapters.
 """
 if INCREMENT_PIN in env:raise Closed()
 mapping=env.get(MAPPING_PIN);projection=env.get(PROJECTION_PIN);attachment=env.get(ATTACHMENT_PIN)
 if MAPPING_PIN in env and not _digest(mapping):raise Closed()
 if (PROJECTION_PIN in env)!=(ATTACHMENT_PIN in env):raise Closed()
 if PROJECTION_PIN in env and (not _digest(mapping) or not _digest(projection) or not _digest(attachment)):raise Closed()
 return mapping,projection,attachment


def review_connection(env,pins):
 """Base preserved; paired metadata pins must use separately pinned isolated DSN."""
 mapping,projection,attachment=pins
 base=env.get('P34_READ_DSN')
 if type(base) is not str or not base:raise Closed()
 if projection is None and attachment is None:
  if ISOLATED_DSN_KEY in env or ISOLATED_ENDPOINT_KEY in env:raise Closed()
  return base,None
 if not all(_digest(v) for v in (mapping,projection,attachment)):raise Closed()
 if ISOLATED_DSN_KEY not in env or ISOLATED_ENDPOINT_KEY not in env:raise Closed()
 isolated=env.get(ISOLATED_DSN_KEY);endpoint=env.get(ISOLATED_ENDPOINT_KEY)
 if type(endpoint) is not str or not endpoint:raise Closed()
 # Validate base without connecting or mutating it; exact isolated endpoint must differ.
 base_host=dsn_endpoint(base)
 isolated_host=dsn_endpoint(isolated,endpoint)
 base_label,sep,base_suffix=base_host.partition('.')
 base_direct=base_label.removesuffix('-pooler')+sep+base_suffix
 if base_host==isolated_host or base_direct==isolated_host:raise Closed()
 return isolated,endpoint

def _version(v):
 if type(v) is not str or not re.fullmatch(r'[1-9][0-9]{0,9}',v):raise Closed()
 n=int(v)
 if n>2147483647:raise Closed()
 return n

def dormant_reader_pins(env,mode,pins,selected_endpoint):
 """Optional paired future owner-only TEST binding, not an admission or role grant.
 Both exact contracts must be configured together on the reviewed isolated reader.
 Never use the old canonical DSN, bootstrap or verification-only mode for these scopes.
 """
 present=[k in env for k in DORMANT_PIN_KEYS]
 if not any(present):return None,None
 if not all(present) or mode!='owner-test' or env.get('P34_RUNTIME_MODE')!='owner-test' or type(selected_endpoint) is not str or not selected_endpoint or type(pins) is not tuple or len(pins)!=3 or not all(_digest(v) for v in pins) or pins!=review_pins(env):raise Closed()
 # Independently recheck the existing selector, including exact distinct direct
 # endpoint/role/TLS binding; never accept a caller-supplied endpoint in its place.
 _,endpoint=review_connection(env,pins)
 if endpoint is None or endpoint!=selected_endpoint:raise Closed()
 def parse(keys):
  v,*digests=[env[k] for k in keys]
  if not all(_digest(x) for x in digests):raise Closed()
  return (_version(v),*digests)
 return parse(OVERLAY_PIN_KEYS),parse(ASSOCIATION_PIN_KEYS)
