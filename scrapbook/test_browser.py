from test_app import *
import base64,json
from playwright.sync_api import sync_playwright
@moto.mock_aws
def test_browser():
    import app
    client=app.app.test_client(use_cookies=False)
    boto3.resource('dynamodb').create_table(TableName='tb',KeySchema=[dict(AttributeName='user_id',KeyType='HASH'),dict(AttributeName='task_id',KeyType='RANGE')],AttributeDefinitions=[dict(AttributeName=x,AttributeType='S') for x in ['user_id','task_id']],BillingMode='PAY_PER_REQUEST')
    app.ses.send_email=Mock()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.getenv('CHROME','/tmp/chromium'),args=['--no-sandbox'])
        t=b.new_page(viewport={'width':1280,'height':800})
        t.set_default_timeout(3500)
        def route(r):
            req=r.request
            h=req.all_headers()
            h['X-Forwarded-Proto']='https'
            h['X-Forwarded-For']='127.0.0.1'
            response=client.open(req.url.split('.org')[1],base_url=os.environ['ORIGIN'],headers=h,method=req.method,data=req.post_data)
            r.fulfill(status=response.status_code,body=response.data,headers=dict(response.headers))
        t.route('**/*',route);t.on('pageerror',lambda e:print(e));t.on('dialog',lambda d:d.accept())
        click=lambda s:t.get_by_role('button',name=s,exact=True).first.click()
        try:
            t.goto(os.environ['ORIGIN']);t.wait_for_selector('text=Create account');t.screenshot(path='/tmp/landing.png')
            click('Create account');t.fill('input','test@example.org');click('Continue');t.fill('input','PasswordExample1');click('Send email code')
            t.wait_for_selector('[inputmode=numeric]');t.fill('input',re.search('[0-9]{6}',app.ses.send_email.call_args.kwargs['Message']['Body']['Text']['Data']).group());click('Verify and continue')
            click('New task');t.fill('[name=title]','Publish report');click('Pin task');t.wait_for_selector('text=Publish report');click('Complete');t.wait_for_selector('.finished')
            t.reload();t.wait_for_selector('.finished');t.locator('.notes .note').first.click();click('Delete');t.wait_for_selector('.more')
            click('Reminders');click('Add item');t.fill('[name=title]','Plan lab');t.locator('dialog button.primary').click();t.wait_for_selector('text=Plan lab')
            t.locator('text=Move unfinished').click();t.wait_for_timeout(500);t.wait_for_selector('text=Plan lab');click('Sign out');t.wait_for_selector('text=Create account')

            print('Browser signup, OTP, secure session, CRUD, planner carry-over, sign-out passed')
        except Exception:
            print(t.locator('body').inner_text()[:400]);raise
        finally:b.close()
if __name__=='__main__':test_browser()
