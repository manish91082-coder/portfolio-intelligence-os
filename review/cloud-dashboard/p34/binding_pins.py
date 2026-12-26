"""Shared server-only owner-test metadata pin validation; no hosted activation."""
import re
from .backend import Closed
MAPPING_PIN='P34_EXPECTED_MAPPING_SHA256'
PROJECTION_PIN='P34_EXPECTED_REVIEW_PROJECTION_SHA256'
ATTACHMENT_PIN='P34_EXPECTED_ATTACHMENT_SNAPSHOT_SHA256'
INCREMENT_PIN='P34_EXPECTED_INCREMENT_FIXTURE_SHA256'
DATA_PIN_KEYS=(MAPPING_PIN,PROJECTION_PIN,ATTACHMENT_PIN,INCREMENT_PIN)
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
