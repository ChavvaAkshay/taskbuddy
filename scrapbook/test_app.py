import os,unittest,re,datetime
os.environ.update(AWS_DEFAULT_REGION='us-east-1',AWS_ACCESS_KEY_ID='testing',AWS_SECRET_ACCESS_KEY='testing',TABLE='tb',PREFIX='tb-',ORIGIN='https://test.example.org',SECRET='test'*20,SENDER='sender@example.org',TOPIC_BASE='arn:aws:sns:us-east-1:123456789012:tb-')
import boto3,moto
from unittest.mock import Mock,patch
@moto.mock_aws
def test():
    import app,reminders,scheduling
    os.environ.update(GROUP="demo",WORKER="arn:aws:lambda:us-east-1:123456789012:function:test",RUNNER="arn:aws:iam::123456789012:role/test")
    scheduling.scheduler=Mock()
    a=app.app
    a.testing=True
    boto3.resource('dynamodb').create_table(TableName='tb',KeySchema=[dict(AttributeName='user_id',KeyType='HASH'),dict(AttributeName='task_id',KeyType='RANGE')],AttributeDefinitions=[dict(AttributeName=x,AttributeType='S') for x in ['user_id','task_id']],BillingMode='PAY_PER_REQUEST')
    app.ses.send_email=Mock();reminders.sns.publish=Mock()
    c=a.test_client()
    def call(path,body=None):
        args=dict(base_url=os.environ['ORIGIN'],headers={'Origin':os.environ['ORIGIN']})
        return c.get('/api/'+path,**args) if body is None else c.post('/api/'+path,json=body,**args)
    assert call('save',{}).status_code==401
    def login(mail,mode='register',pw='Example12345'):
        auth=dict(email=mail,mode=mode,password=pw)
        r=call('code',auth)
        assert r.status_code==200,r.json
        assert call('code',auth).status_code==429
        code=re.search('[0-9]{6}',app.ses.send_email.call_args.kwargs['Message']['Body']['Text']['Data']).group()
        assert call('verify',dict(email=mail,code='bad')).status_code==400
        assert call('verify',dict(email=mail,code=code)).status_code==200
        assert call('verify',dict(email=mail,code=code)).status_code==400
    login('a@example.org')
    print('OTP challenge, cooldown and single use OK')
    when=datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(minutes=3)
    v=when.strftime('%Y-%m-%dT%H:%M')
    def item(i):return dict(id=str(i).zfill(32),title='A',desc='Notes',status='Pending',priority='Medium',kind='task',date=v[:10],time=v[11:],alerts=[v])
    def save(items,version):return call('save',dict(items=items,version=version,zone='UTC'))
    assert save([dict(item(i),kind='plan') for i in range(11)],0).status_code==400
    assert save([dict(item(i),kind='plan',alerts=[]) for i in range(51)],0).status_code==400
    assert save([item(i) for i in range(3)],0).status_code==200
    assert save([],0).status_code==409
    assert save([item(0),dict(item(1),status='Completed')],1).status_code==200
    with patch('time.time',return_value=when.timestamp()+60):
        import json
        assert scheduling.scheduler.create_schedule.call_count==3
        assert scheduling.scheduler.delete_schedule.call_count==2
        for c1 in scheduling.scheduler.create_schedule.call_args_list:
            event=json.loads(c1.kwargs['Target']['Input'])
            reminders.handler(event,None)
            reminders.handler(event,None)
    assert reminders.sns.publish.call_count==1
    print('Planner limits, stale updates, completed/deleted suppression and duplicate checks OK')
    call('logout',{});login('b@example.org');assert not call('me').json['items']
    call('logout',{});login('a@example.org','reset','Changed12345')
    assert len(call('me').json['items'])==2
    call('logout',{});login('a@example.org','login','Changed12345')
    assert call('me').json['version']==2
    print('Account isolation, reset, login and persistence OK')
if __name__=='__main__':test()
