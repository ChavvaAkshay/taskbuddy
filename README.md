# TaskBuddy

**[Scrapbook edition](scrapbook/)** includes the interactive task board, daily planner, calendar, progress charts and an AWS CloudFormation deployment. [Build and deployment guide](scrapbook/README.md).

## Project documents

- [Original abstract (PDF)](docs/TaskBuddy_Project_Abstract.pdf)
- [Project report (PDF)](docs/TaskBuddy.pdf)
- [Editable project report (Word)](docs/TaskBuddy.docx)

## Original edition

The instructions below apply to the original edition in this directory.

## Run locally (no AWS needed, no emails)
    pip install -r requirements.txt
    flask --app app run
Open http://127.0.0.1:5000

## Deploy to AWS
1. DynamoDB: create a table with partition key `user_id` and sort key `task_id` (both String).
2. SNS: create a standard topic. Each user is subscribed at sign-up and must confirm the email.
3. Lambda (Python): upload `lambda_function.py`, set the handler to `lambda_function.handler`,
   set `TABLE` and `TOPIC_ARN`. Role: dynamodb:GetItem, dynamodb:UpdateItem, sns:Publish, CloudWatch Logs.
4. Scheduler role: trusted by scheduler.amazonaws.com, allows lambda:InvokeFunction on that function.
5. EC2 role: sns:Subscribe and sns:Publish on the topic; DynamoDB GetItem, Query, PutItem, DeleteItem on the table; scheduler:CreateSchedule and
   scheduler:DeleteSchedule; iam:PassRole on the scheduler role.
6. On EC2, set `AWS_DEFAULT_REGION`, `TABLE`, `LAMBDA_ARN`, `SCHEDULER_ROLE_ARN`, `TOPIC_ARN`, `SECRET_KEY` (a long random value), then:
       gunicorn -b 127.0.0.1:8000 app:app
7. Put Nginx with HTTPS (or a load balancer) in front. Never send passwords over plain HTTP.

## Login OTP
Locally, the OTP is printed in the terminal running Flask.
On AWS, verify a sender in Amazon SES, set `SES_SENDER` to it and give the EC2 role ses:SendEmail.
In the SES sandbox, each recipient address must also be verified; request production access for real users.

## OTP and reminder settings
- Verify a sender address in Amazon SES and set `SES_SENDER`. In the SES sandbox, verify recipients too.
- EC2 role also needs ses:SendEmail and dynamodb:UpdateItem.
- Each task takes up to 5 reminders.

## Reminders tab (next-day to-do list)
Items with a day, optional time and optional email reminder (up to 50 items and 10 email reminders per day).
Reminders are scheduled with the same EventBridge Scheduler and Lambda setup as tasks. Task edits and status
changes also send a "TaskBuddy task update" email through SNS. Update the Lambda function with the new
lambda_function.py; no new AWS permissions are needed.
