import unittest
from unittest.mock import patch,MagicMock
from p34.backend import postgres_connector,Closed
D='postgresql://p34_dashboard_reader:synthetic-only@ep-fixture.neon.tech/portfolio?sslmode=verify-full&channel_binding=require'
class TestTLS(unittest.TestCase):
 def test_system_root_tls_and_channel_binding_explicit(self):
  pg=MagicMock();pg.pq.version.return_value=160000
  with patch.dict('sys.modules',{'psycopg':pg}):
   factory=postgres_connector(D);pg.connect.assert_not_called();factory()
   pg.connect.assert_called_once_with(D,connect_timeout=5,application_name='p34-dashboard-read',sslmode='verify-full',sslrootcert='system',channel_binding='require')
 def test_reject_weaker_or_foreign_or_extra_param(self):
  pg=MagicMock();pg.pq.version.return_value=160000
  with patch.dict('sys.modules',{'psycopg':pg}):
   for d in [D.replace('verify-full','require'),D.replace('channel_binding=require','channel_binding=prefer'),D.replace('p34_dashboard_reader','owner'),D.replace('ep-fixture.neon.tech','foreign.invalid'),D+'&sslrootcert=',D+'&sslmode=',D+'&host=']:
    with self.assertRaises((Closed,ValueError)):postgres_connector(d)
   pg.pq.version.return_value=150000
   with self.assertRaises(Closed):postgres_connector(D)
   pg.connect.assert_not_called()

 def test_isolated_direct_pin_checked_before_connect(self):
  from test_provider_binding_parity import ISOLATED_DSN,ISOLATED_HOST
  pg=MagicMock();pg.pq.version.return_value=160000
  with patch.dict('sys.modules',{'psycopg':pg}):
   for d,host in [(ISOLATED_DSN,'ep-foreign.neon.tech'),(D,ISOLATED_HOST),(ISOLATED_DSN.replace(ISOLATED_HOST,ISOLATED_HOST.upper()),ISOLATED_HOST),(ISOLATED_DSN.replace(ISOLATED_HOST,'ep-fixture-isolated-pooler.c-1.us-west-2.aws.neon.tech'),'ep-fixture-isolated-pooler.c-1.us-west-2.aws.neon.tech'),(ISOLATED_DSN+'&host=foreign.invalid',ISOLATED_HOST),(ISOLATED_DSN.replace('verify-full','require'),ISOLATED_HOST),(ISOLATED_DSN.replace(':synthetic-only@',':bad@extra@'),ISOLATED_HOST)]:
    with self.assertRaises(Closed):postgres_connector(d,expected_endpoint=host)
   pg.connect.assert_not_called()
   factory=postgres_connector(ISOLATED_DSN,expected_endpoint=ISOLATED_HOST)
   pg.connect.assert_not_called();factory()
   pg.connect.assert_called_once_with(ISOLATED_DSN,connect_timeout=5,application_name='p34-dashboard-read',sslmode='verify-full',sslrootcert='system',channel_binding='require')

if __name__=='__main__':unittest.main()
