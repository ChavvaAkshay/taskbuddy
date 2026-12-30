from scheduling import active,sync
"""TaskBuddy web service. DynamoDB holds accounts, OTP challenges and versioned workspaces."""
import os,secrets,time,hmac,re,json,hashlib
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
import boto3
from flask import Flask,request,session,send_from_directory
from werkzeug.security import generate_password_hash,check_password_hash
from botocore.exceptions import ClientError
app=Flask(__name__)
from werkzeug.middleware.proxy_fix import ProxyFix
app.wsgi_app=ProxyFix(app.wsgi_app,x_for=1,x_proto=1)
app.config.update(SECRET_KEY=os.environ['SECRET'],SESSION_COOKIE_SECURE=True,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Strict',PERMANENT_SESSION_LIFETIME=timedelta(hours=8),MAX_CONTENT_LENGTH=270000)
table=boto3.resource('dynamodb').Table(os.environ['TABLE'])
ses=boto3.client('ses')
sns=boto3.client('sns')
def error(s,status=400):return {'error':s},status
def key(u,k):return dict(user_id=u,task_id=k)
def get(u,k):return table.get_item(Key=key(u,k),ConsistentRead=True).get('Item',{})
def digest(v):return hmac.new(app.secret_key.encode(),v.encode(),hashlib.sha256).hexdigest()
def num():return int(time.time())
@app.before_request
def secure():
    if request.method=='POST' and (request.headers.get('Origin')!=os.environ['ORIGIN'] or not request.is_json):
        return error('Refresh this page and try again.',403)
    if request.method=='POST' and not isinstance(request.get_json(silent=True),dict):return error('Invalid request.')
@app.after_request
def headers(r):
    r.headers['Cache-Control']='no-store'
    r.headers['X-Frame-Options']='DENY'
    r.headers['X-Content-Type-Options']='nosniff'
    r.headers['Referrer-Policy']='no-referrer'
    return r
@app.errorhandler(ClientError)
def cloud_error(e):
    code=e.response['Error']['Code']
    if code=='ConditionalCheckFailedException':return error('Request expired or data changed. Refresh and try again.',409)
    app.logger.error('AWS operation failed: %s',code)
    return error('Check AWS email and database configuration.',503)
@app.get('/')
def home():return send_from_directory('static','index.html')
def limited(kind,subject,limit):
    k=key('LIMIT#'+digest(subject),kind+str(num()//600))
    res=table.update_item(Key=k,UpdateExpression='SET expires=:t ADD attempts :one',ExpressionAttributeValues={':t':num()+1200,':one':1},ReturnValues='UPDATED_NEW')
    return res['Attributes']['attempts']>limit
@app.post('/api/code')
def code():
    d=request.json
    if not all(isinstance(d.get(k),str) for k in ('email','password','mode')):return error('Invalid request.')
    email=d.get('email','').lower().strip();password=d.get('password','');mode=d.get('mode')
    if mode not in ('register','login','reset') or not re.fullmatch(r'[a-z0-9._%+-]+@[a-z0-9.-]+[.][a-z]{2,}',email) or len(email)>160 or not 10<=len(password)<=100:
        return error('Check your email and password length.')
    if limited('ip',request.remote_addr,45) or limited('account',email,10):return error('Too many attempts. Try again in ten minutes.',429)
    account=get(email,'account')
    if mode=='register' and account:return error('Try signing in or resetting your password.')
    if mode!='register' and (not account or mode=='login' and not check_password_hash(account['pw'],password)):
        return error('Check your credentials or create an account.')
    pin=f'{secrets.randbelow(1000000):06d}'
    nonce=secrets.token_hex(16)
    item=dict(**key(email,'otp'),expires=num()+300,issued=num(),attempts=0,signature=digest(nonce+pin),nonce=nonce,mode=mode,epoch=account.get('epoch',''))
    if mode!='login':item['pw']=generate_password_hash(password)
    try:table.put_item(Item=item,ConditionExpression='attribute_not_exists(issued) OR issued <= :past',ExpressionAttributeValues={':past':num()-60})
    except ClientError as e:
        if e.response['Error']['Code']=='ConditionalCheckFailedException':return error('Wait one minute before requesting another code.',429)
        raise
    ses.send_email(Source=os.environ['SENDER'],Destination={'ToAddresses':[email]},Message={'Subject':{'Data':'TaskBuddy verification code'},'Body':{'Text':{'Data':f'Your {mode} code is {pin}. It expires in five minutes. Never share this code. If you did not request it, ignore this email.'}}})
    session.clear();session['challenge']=nonce
    return {'ok':True}
def subscribe(email,uid):
    arn=sns.create_topic(Name=os.environ['PREFIX']+uid)['TopicArn']
    subscriptions=sns.list_subscriptions_by_topic(TopicArn=arn)['Subscriptions']
    if not subscriptions:
        sns.subscribe(TopicArn=arn,Protocol='email',Endpoint=email,Attributes={'FilterPolicy':json.dumps({'uid':[uid]})})
    session['pending']=not any(x['SubscriptionArn'].startswith('arn:') and x['Endpoint']==email for x in subscriptions)
    return arn
@app.post('/api/verify')
def verify():
    d=request.json; email=d.get('email',''); pin=d.get('code',''); k=key(email,'otp')
    if not isinstance(email,str) or not isinstance(pin,str) or not email:return error('Check your code.')
    nonce=session.get('challenge','')
    try:
        item=table.update_item(Key=k,UpdateExpression='ADD attempts :one',ConditionExpression='nonce=:n AND expires>:t AND attempts<:limit',ExpressionAttributeValues={':one':1,':n':nonce,':t':num(),':limit':5},ReturnValues='ALL_NEW')['Attributes']
    except ClientError as e:
        if e.response['Error']['Code']=='ConditionalCheckFailedException':return error('Expired or too many attempts. Request a new code.')
        raise
    if not hmac.compare_digest(item['signature'],digest(nonce+pin)):return error('Incorrect verification code.')
    table.delete_item(Key=k,ConditionExpression='nonce=:n',ExpressionAttributeValues={':n':nonce})
    if item['mode']=='register':
        account=dict(**key(email,'account'),uid=secrets.token_hex(16),pw=item['pw'],epoch=secrets.token_hex(16))
        table.put_item(Item=account,ConditionExpression='attribute_not_exists(user_id)')
    else:
        account=get(email,'account')
        if account['epoch']!=item['epoch']:return error('Request a new code.')
        if item['mode']=='reset':
            account.update(pw=item['pw'],epoch=secrets.token_hex(16))
            table.put_item(Item=account,ConditionExpression='epoch=:old',ExpressionAttributeValues={':old':item['epoch']})
    session.clear();session.permanent=True;session.update(email=email,epoch=account['epoch'])
    try:
        arn=subscribe(email,account['uid'])
        sns.publish(TopicArn=arn,MessageAttributes={'uid':{'DataType':'String','StringValue':account['uid']}},Subject='TaskBuddy sign-in',Message='A new sign-in to your TaskBuddy account was verified.')
    except ClientError:
        session['pending']=True
        app.logger.warning('SNS subscription or login notification unavailable')
    return {'ok':True}
def identity():
    if not session.get('email'):return {}
    a=get(session['email'],'account')
    return a if a and a['epoch']==session.get('epoch') else {}
@app.post('/api/logout')
def logout():
    session.clear()
    return {'ok':True}
@app.get('/api/me')
def me():
    a=identity()
    if not a:return {}
    w=get(a['uid'],'workspace')
    return dict(email=session['email'],pending=session.get('pending',False),items=json.loads(w.get('items','[]')),version=int(w.get('rev',0)))
def validate(items,zone,old):
    if not isinstance(items,list) or len(items)>250:raise ValueError('Keep up to 250 items.')
    seen=set(); limits={};jobs={}
    for t in items:
        if set(t)-set('id title desc date time priority status kind alerts finished'.split()):raise ValueError()
        if not re.fullmatch('[0-9a-f]{32}',t['id']) or t['id'] in seen:raise ValueError()
        seen.add(t['id'])
        if not 1<=len(t['title'].strip())<=110 or not isinstance(t['desc'],str) or len(t['desc'])>600:raise ValueError()
        if t['kind'] not in ('task','plan') or t['priority'] not in ('High','Medium','Low') or t['status'] not in ('Pending','In progress','Completed'):raise ValueError()
        if t.get('finished'):datetime.strptime(t['finished'],'%Y-%m-%d')
        plan=t['kind']=='plan';day=t['date'];alerts=t['alerts']
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',day) or not re.fullmatch(r'\d\d:\d\d',t['time']) and not(plan and t['time']==''):raise ValueError()
        due=day+'T'+(t['time'] or '23:59')
        datetime.strptime(due,'%Y-%m-%dT%H:%M')
        if not isinstance(alerts,list) or len(alerts)>5 or len(set(alerts))!=len(alerts):raise ValueError()
        if plan:
            if alerts and (not t['time'] or alerts!=[due]):raise ValueError()
            counts=limits.setdefault(day,[0,0]);counts[0]+=1;counts[1]+=len(alerts)
            if counts[0]>50 or counts[1]>10:raise ValueError('Daily planner limit reached.')
        for v in alerts:
            if not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d',v) or v>due:raise ValueError()
            k=t['id']+'_'+v
            stamp=int(datetime.strptime(v,'%Y-%m-%dT%H:%M').replace(tzinfo=zone).timestamp())
            if k not in old and stamp<=num():raise ValueError('Choose a future alert time.')
            jobs[k]=old.get(k,stamp)
    return jobs
@app.post('/api/save')
def save():
    a=identity()
    if not a:return error('Sign in again.',401)
    d=request.json;w=get(a['uid'],'workspace')
    rev=int(w.get('rev',0))
    if d.get('version')!=rev:return error('A second tab made changes. Reload before editing.',409)
    try:
        items=d['items'];jobs=validate(items,ZoneInfo(d['zone']),w.get('jobs',{}))
        if len(json.dumps(items).encode())+len(json.dumps(jobs,default=int))>320000:raise ValueError()
    except (ValueError,KeyError,TypeError,AttributeError,OverflowError):return error('Check dates, reminder limits and item sizes.')
    before={t['id']:t for t in json.loads(w.get('items','[]'))}
    changes=[t['title']+' • '+t['status'] for t in items if t['kind']=='task' and t['id'] in before and before[t['id']]!=t]
    topic=os.environ['TOPIC_BASE']+a['uid']
    previous=active(before.values(),w.get('jobs',{}))
    current=active(items,jobs)
    sync(a['uid'],current-previous)
    table.put_item(Item=dict(**key(a['uid'],'workspace'),items=json.dumps(items),rev=rev+1,jobs=jobs,topic=topic),ConditionExpression='attribute_not_exists(rev) OR (rev=:v AND jobs=:before)',ExpressionAttributeValues={':v':rev,':before':w.get('jobs',{})})
    sync(a['uid'],previous-current,True)
    msg='Saved'
    if changes:
        try:sns.publish(TopicArn=topic,MessageAttributes={'uid':{'DataType':'String','StringValue':a['uid']}},Subject='TaskBuddy task updated',Message='\n'.join(changes))
        except ClientError:msg='Saved. Notification failed. Check your subscription.'
    return dict(version=rev+1,message=msg)
