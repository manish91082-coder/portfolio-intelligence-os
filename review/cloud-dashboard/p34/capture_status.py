"""Capture generation status: no runtime capture authority is wired.

The pure receipt contract is for future independently commissioned metadata
readers. It is not a receipt verifier or a substitute for database ACLs.
"""
import re
HASH=re.compile(r'[0-9a-f]{64}\Z')

def unavailable():
 return {'scope':'increment_capture_status','status':'CAPTURE_STATUS_NOT_BOUND',
  'execution_authorized':False,'body_access_authorized':False,
  'items':[{'generation':g,'state':'UNKNOWN_NOT_BOUND','counts':None,'capture_sha':None,
            'rowset_sha':None,'admission_state':'UNKNOWN_NOT_BOUND'} for g in ('V2','V3')],
  'authority':'No separately commissioned capture-status reader. Staging, body presence and admission are unknown to this runtime, not zero.'}

def reviewed_metadata(row,expected):
 """Pure projection of one already verified receipt; not used by deployed API.
 expected is a separately reviewed server-side exact identity, never user input.
 No text, IDs of messages/threads, SQL, or display names are accepted.
 """
 from .backend import Closed
 keys={'generation','capture_sha','rowset_sha','manifest_sha','source_sha','source_project'}
 counts={'threads','messages','complete_visible','omitted','stored_bodies'}
 if type(row) is not dict or type(expected) is not dict or set(expected)!=keys|{'admission_receipt_sha'} or set(row)!=set(expected)|counts:raise Closed()
 if any(row[k]!=expected[k] for k in expected):raise Closed()
 if expected['generation'] not in ('V2','V3') or type(expected['source_project']) is not str or not re.fullmatch(r'[a-z][a-z0-9-]{1,63}-[0-9]{8}',expected['source_project']):raise Closed()
 for k in ('capture_sha','rowset_sha','manifest_sha','source_sha'):
  if type(expected[k]) is not str or not HASH.fullmatch(expected[k]):raise Closed()
 for k in counts:
  if type(row[k]) is not int or not 0<=row[k]<=5000:raise Closed()
 if not 1<=row['threads']<=100 or not row['threads']<=row['messages'] or row['messages']!=row['complete_visible']+row['omitted'] or row['stored_bodies']>row['complete_visible']:raise Closed()
 receipt=expected['admission_receipt_sha']
 if receipt is not None and (type(receipt) is not str or not HASH.fullmatch(receipt) or row['stored_bodies']!=row['complete_visible']):raise Closed()
 return {'generation':row['generation'],'state':'VERIFIED_METADATA','capture_sha':row['capture_sha'],
  'rowset_sha':row['rowset_sha'],'manifest_sha':row['manifest_sha'],
  'source_sha':row['source_sha'],'admission_state':'VERIFIED_RECEIPT' if receipt is not None else 'NOT_ADMITTED',
  'counts':{**{k:row[k] for k in sorted(counts)},'pending_complete_bodies':row['complete_visible']-row['stored_bodies']},
  'body_access_authorized':False,'execution_authorized':False}
