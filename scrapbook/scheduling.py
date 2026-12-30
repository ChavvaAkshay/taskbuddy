import boto3,os,json,time,hashlib
from datetime import datetime,timezone
from botocore.exceptions import ClientError
scheduler=boto3.client('scheduler')
def active(items,jobs):
    ids={t['id'] for t in items if t['status']!='Completed'}
    return {(k,int(v)) for k,v in jobs.items() if k.split('_')[0] in ids and v>time.time()}
def sync(uid,events,remove=False):
    for k,stamp in sorted(events):
        name='tb-'+hashlib.sha256((uid+k+str(stamp)).encode()).hexdigest()[:48]
        common=dict(Name=name,GroupName=os.environ['GROUP'])
        if remove:
            try:scheduler.delete_schedule(**common)
            except ClientError:pass # old events recheck their task
            continue
        when=datetime.fromtimestamp(stamp,timezone.utc)
        params=dict(**common,ScheduleExpression=f'at({when:%Y-%m-%dT%H:%M:%S})',ScheduleExpressionTimezone='UTC',FlexibleTimeWindow={'Mode':'OFF'},ActionAfterCompletion='DELETE',Target=dict(Arn=os.environ['WORKER'],RoleArn=os.environ['RUNNER'],Input=json.dumps(dict(uid=uid,key=k,stamp=stamp)),RetryPolicy=dict(MaximumEventAgeInSeconds=900,MaximumRetryAttempts=2)))
        try:scheduler.create_schedule(**params)
        except scheduler.exceptions.ConflictException:scheduler.update_schedule(**params)
