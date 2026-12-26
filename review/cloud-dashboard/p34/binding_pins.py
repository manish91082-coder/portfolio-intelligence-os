"""Shared server-only owner-test metadata pin validation; no hosted activation."""
import re
from .backend import Closed,dsn_endpoint
MAPPING_PIN='P34_EXPECTED_MAPPING_SHA256'
PROJECTION_PIN='P34_EXPECTED_REVIEW_PROJECTION_SHA256'
ATTACHMENT_PIN='P34_EXPECTED_ATTACHMENT_SNAPSHOT_SHA256'
INCREMENT_PIN='P34_EXPECTED_INCREMENT_FIXTURE_SHA256'
ISOLATED_DSN_KEY='P34_ISOLATED_REVIEW_DSN'
ISOLATED_ENDPOINT_KEY='P34_EXPECTED_ISOLATED_REVIEW_ENDPOINT'
DATA_PIN_KEYS=(MAPPING_PIN,PROJECTION_PIN,ATTACHMENT_PIN,INCREMENT_PIN,ISOLATED_DSN_KEY,ISOLATED_ENDPOINT_KEY)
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
