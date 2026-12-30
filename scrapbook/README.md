# TaskBuddy | Scrapbook edition

Plan deadlines on a visual board, set up to five reminders per task and review progress by day. The daily planner supports one optional reminder per item.

![TaskBuddy pinboard with example tasks](pinboard.jpg)

## Preview in a browser

Run `python3 build.py` from this folder and open `TaskBuddy-Scrapbook.html`. This standalone preview uses sample data and browser storage. It simulates sign-in and does not send email.

## AWS architecture

API Gateway forwards HTTPS requests through a VPC link to Nginx and Gunicorn on EC2. Flask stores user workspaces in DynamoDB and requests verification codes through SES. EventBridge Scheduler invokes a Lambda worker that checks saved items and sends reminders through SNS.

## Deploy a new stack

1. Review TaskBuddy.yaml, especially the IAM roles, networking and potential AWS charges. Use a separate stack for testing.
2. Verify the SES sender in the deployment region. Check regional sending limits and recipient eligibility before testing registration.
3. Run `python3 build.py`. Upload the resulting TaskBuddy-App.zip to the root of a private S3 bucket in the deployment region.
4. In CloudFormation, upload TaskBuddy.yaml. Enter the bucket name for CodeBucket and the verified lowercase address for Sender. Review the resources before creating the stack.
5. Once the host finishes startup, open Website under stack Outputs. Test registration with an eligible inbox. Confirm the separate SNS subscription before scheduling reminders.
6. Save a task with two future reminders. Reload, verify the saved times and check the inbox and CloudWatch logs for each reminder. Delivery may occur after the selected minute.

## Checks and maintenance

Install requirements.txt and moto in a virtual environment. Run `python test_app.py` for mocked AWS checks. For the browser test, install Playwright, set CHROME to the Chromium executable path and run `python test_browser.py`.

Keep credentials and user data outside Git. Back up DynamoDB before removing resources. Account-specific SNS topics and S3 objects may need separate cleanup. The included DM Sans font license is in OFL.txt.
