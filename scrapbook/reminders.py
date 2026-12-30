"""Single-use scheduled event. Recheck the live record before delivery."""
import boto3,os,json,time
from botocore.exceptions import ClientError
table=boto3.resource('dynamodb').Table(os.environ['TABLE'])
sns=boto3.client('sns')
def handler(event,context):
    key={'user_id':event['uid'],'task_id':'workspace'}
    k=event['key']
    row=table.get_item(Key=key,ConsistentRead=True).get('Item',{})
    stamp=row.get('jobs',{}).get(k)
    if not stamp or stamp!=event['stamp'] or stamp>int(time.time()):return
    t=next((t for t in json.loads(row['items']) if t['id']==k.split('_')[0]),None)
    if not t or t['status']=='Completed':return
    def mark(old,new):
        table.update_item(Key=key,UpdateExpression='SET jobs.#k=:new',ConditionExpression='rev=:r AND jobs.#k=:old',ExpressionAttributeNames={'#k':k},ExpressionAttributeValues={':new':new,':old':old,':r':row['rev']})
    try:mark(stamp,0)
    except ClientError as e:
        if e.response['Error']['Code']=='ConditionalCheckFailedException':
            if table.get_item(Key=key,ConsistentRead=True).get('Item',{}).get('jobs',{}).get(k)==stamp:raise
            return
        raise
    try:sns.publish(TopicArn=row['topic'],Subject='TaskBuddy reminder',Message=t['title']+'\nDue '+t['date']+' '+t['time']+'\n'+t['desc'],MessageAttributes={'uid':{'DataType':'String','StringValue':event['uid']}})
    except Exception:
        mark(0,stamp)
        raise
