import os
from datetime import datetime, timedelta, timezone
import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE"])
sns = boto3.client("sns")

def handler(event, context):
    if event.get("kind") == "todo":
        return todo(event)
    key = {"user_id": event["user_id"], "task_id": event["task_id"]}
    task = table.get_item(Key=key).get("Item")
    if not task or task["status"] == "Completed":
        return
    index = next((i for i, r in enumerate(task.get("reminders", []))
                  if r["at"] == event["remind_at"] and not r["sent"]), None)
    if index is None:
        return
    ist = timezone(timedelta(hours=5, minutes=30))
    due = datetime.fromisoformat(task["due_at"]).astimezone(ist).strftime("%d %b %Y, %I:%M %p IST")
    sns.publish(TopicArn=os.environ["TOPIC_ARN"], Subject="TaskBuddy reminder",
                MessageAttributes={"user_id": {"DataType": "String", "StringValue": key["user_id"]}},
                Message=f"{task['title']} is due on {due}")
    table.update_item(Key=key, UpdateExpression=f"SET reminders[{index}].sent = :t",
                      ExpressionAttributeValues={":t": True})


def todo(event):
    key = {"user_id": event["user_id"], "task_id": event["task_id"]}
    item = table.get_item(Key=key).get("Item")
    if not item or item["done"] or item["sent"] or item["remind_at"] != event["remind_at"]:
        return
    hour, minute = item["time"].split(":")
    clock = f"{int(hour) % 12 or 12}:{minute} {'AM' if int(hour) < 12 else 'PM'}"
    note = f" {item['description']}" if item["description"] else ""
    sns.publish(TopicArn=os.environ["TOPIC_ARN"], Subject="TaskBuddy reminder",
                MessageAttributes={"user_id": {"DataType": "String", "StringValue": key["user_id"]}},
                Message=f"Reminder: {item['title']} at {clock}.{note}")
    table.update_item(Key=key, UpdateExpression="SET sent = :t", ExpressionAttributeValues={":t": True})
