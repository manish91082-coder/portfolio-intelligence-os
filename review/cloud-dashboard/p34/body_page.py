"""Bounded Unicode codepoint windows over one already hash-verified archived body."""
import hashlib,re
PAGE=16000
MAX_BODY=1048576

def check(args,keys):
 from .backend import Closed
 if set(args)==set(keys):return
 if set(args)!=set(keys)|{'body_offset','expected_body_sha256'} or type(args['body_offset']) is not int or not 0<=args['body_offset']<MAX_BODY or args['body_offset']%PAGE or type(args['expected_body_sha256']) is not str or not re.fullmatch('[0-9a-f]{64}',args['expected_body_sha256']):raise Closed()

def window(body,digest,args):
 from .backend import Closed
 if type(body) is not str or len(body.encode())>MAX_BODY or hashlib.sha256(body.encode()).hexdigest()!=digest:raise Closed()
 offset=args.get('body_offset',0)
 if 'expected_body_sha256' in args and args['expected_body_sha256']!=digest:raise Closed()
 total=len(body)
 if offset>0 and offset>=total:raise Closed()
 end=min(total,offset+PAGE)
 return {'body_text':body[offset:end],'truncated':total>PAGE,'body_offset':offset,'body_end':end,'body_total':total,'body_page_limit':PAGE,'body_unit':'UNICODE_CODEPOINT','body_next_offset':end if end<total else None,'body_previous_offset':max(0,offset-PAGE) if offset else None}
