import json, os, re, secrets, time, uuid
from datetime import datetime, timezone
import boto3
from flask import Flask, abort, jsonify, redirect, request, session
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
TOPIC_ARN = os.getenv("TOPIC_ARN")
SES_SENDER = os.getenv("SES_SENDER")
TABLE = os.getenv("TABLE")
LAMBDA_ARN, ROLE_ARN = os.getenv("LAMBDA_ARN"), os.getenv("SCHEDULER_ROLE_ARN")
app.secret_key = os.environ["SECRET_KEY"] if TABLE else os.urandom(32)
app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=bool(TABLE))
table = boto3.resource("dynamodb").Table(TABLE) if TABLE else None
scheduler = boto3.client("scheduler") if LAMBDA_ARN else None
FILE = "tasks.json"

def read(path):
    if not os.path.exists(path):
        return {}
    with open(path) as f:
        return json.load(f)

def write_file(path, data):
    with open(path, "w") as f:
        json.dump(data, f)

def load_all():
    uid = session["uid"]
    if table:
        r = table.query(KeyConditionExpression=boto3.dynamodb.conditions.Key("user_id").eq(uid))
        return {t["task_id"]: t for t in r["Items"]}
    return {k: t for k, t in read(FILE).items() if t["user_id"] == uid}

def save(task_id, task=None):
    if table:
        if task:
            table.put_item(Item=task)
        else:
            table.delete_item(Key={"user_id": session["uid"], "task_id": task_id})
        return
    data = read(FILE)
    if task:
        data[task_id] = task
    elif data.get(task_id, {}).get("user_id") == session["uid"]:
        data.pop(task_id)
    write_file(FILE, data)

def load():
    return {k: t for k, t in load_all().items() if not k.startswith("todo-")}

def load_todos():
    return {k: t for k, t in load_all().items() if k.startswith("todo-")}

def notify(subject, message):
    if not TOPIC_ARN:
        print(f"LOCAL MODE EMAIL: {subject}: {message}", flush=True)
        return
    try:
        boto3.client("sns").publish(TopicArn=TOPIC_ARN, Subject=subject, Message=message,
            MessageAttributes={"user_id": {"DataType": "String", "StringValue": session["uid"]}})
    except Exception:
        app.logger.exception("Notification failed")

def find_user(email):
    if table:
        return table.get_item(Key={"user_id": "USER#" + email, "task_id": "profile"}).get("Item")
    return read("users.json").get(email)

def add_user(email, password_hash):
    user = {"uid": uuid.uuid4().hex, "password": password_hash}
    if table:
        table.put_item(Item={"user_id": "USER#" + email, "task_id": "profile", **user},
                       ConditionExpression="attribute_not_exists(user_id)")
    else:
        write_file("users.json", {**read("users.json"), email: user})
    if TOPIC_ARN:
        boto3.client("sns").subscribe(TopicArn=TOPIC_ARN, Protocol="email", Endpoint=email,
            Attributes={"FilterPolicy": json.dumps({"user_id": [user["uid"]]})})
    return user

def otp_key(email):
    return {"user_id": "OTP#" + email, "task_id": "otp"}

def get_otp(email):
    if table:
        return table.get_item(Key=otp_key(email), ConsistentRead=True).get("Item")
    return read("otp.json").get(email)

def set_otp(email, record=None):
    if table:
        if record:
            table.put_item(Item={**otp_key(email), **record})
        else:
            table.delete_item(Key=otp_key(email))
        return
    data = read("otp.json")
    data.pop(email, None)
    if record:
        data[email] = record
    write_file("otp.json", data)

def count_try(email, record):
    if not table:
        set_otp(email, {**record, "tries": record["tries"] + 1})
        return record["tries"] < 5
    try:
        table.update_item(Key=otp_key(email), UpdateExpression="ADD tries :one",
            ConditionExpression="tries < :max", ExpressionAttributeValues={":one": 1, ":max": 5})
        return True
    except table.meta.client.exceptions.ConditionalCheckFailedException:
        return False

def send_otp(email, code):
    if SES_SENDER:
        boto3.client("ses").send_email(Source=SES_SENDER, Destination={"ToAddresses": [email]},
            Message={"Subject": {"Data": "Your TaskBuddy OTP"},
                     "Body": {"Text": {"Data": f"Your OTP is {code}. It expires in 5 minutes."}}})
    elif not table:
        print(f"LOCAL TEST OTP for {email}: {code}", flush=True)
    else:
        abort(400, "Email sending is not set up.")

def parse(value):
    try:
        d = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if not d.tzinfo:
            raise ValueError
        return d.astimezone(timezone.utc)
    except (ValueError, AttributeError):
        abort(400, "Enter a valid date and time.")

def clean(data):
    title = str(data.get("title", "")).strip()
    if not title or len(title) > 100:
        abort(400, "Title must be 1 to 100 characters.")
    if data.get("priority") not in ("Low", "Medium", "High"):
        abort(400, "Choose a priority.")
    if data.get("status") not in ("Pending", "In Progress", "Completed"):
        abort(400, "Choose a status.")
    due = parse(data.get("due_at"))
    items = data.get("reminders") or []
    if not isinstance(items, list) or len(items) > 5:
        abort(400, "Add up to 5 reminders.")
    times = sorted({parse(r.get("at") if isinstance(r, dict) else r) for r in items})
    if times and times[-1] > due:
        abort(400, "Set every reminder before the deadline.")
    return {"title": title, "description": str(data.get("description", ""))[:500],
            "priority": data["priority"], "status": data["status"],
            "due_at": due.isoformat(), "reminders": [{"at": t.isoformat(), "sent": False} for t in times]}

def unschedule(task_id):
    if scheduler and task_id in load():
        for i in range(5):
            try:
                scheduler.delete_schedule(Name=f"{task_id}-{i}")
            except scheduler.exceptions.ResourceNotFoundException:
                pass

def schedule(task):
    unschedule(task["task_id"])
    if not scheduler or task["status"] == "Completed":
        return
    for i, reminder in enumerate(task["reminders"]):
        when = parse(reminder["at"])
        if reminder["sent"] or when <= datetime.now(timezone.utc):
            continue
        scheduler.create_schedule(
            Name=f"{task['task_id']}-{i}",
            ScheduleExpression=f"at({when:%Y-%m-%dT%H:%M:%S})",
            FlexibleTimeWindow={"Mode": "OFF"}, ActionAfterCompletion="DELETE",
            Target={"Arn": LAMBDA_ARN, "RoleArn": ROLE_ARN, "Input": json.dumps(
                {"user_id": task["user_id"], "task_id": task["task_id"], "remind_at": reminder["at"]})})

@app.before_request
def protect():
    if "uid" not in session:
        if request.path.startswith(("/tasks", "/todos")):
            return jsonify(error="Please log in."), 401
        if request.path == "/app":
            return redirect("/login")

@app.get("/login")
def login_page():
    return app.send_static_file("login.html")

@app.post("/login")
@app.post("/register")
def sign_in():
    data = request.get_json()
    if not isinstance(data, dict):
        abort(400, "Enter your email and password.")
    email, password = str(data.get("email", "")).strip().lower(), str(data.get("password", ""))
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        abort(400, "Enter a valid email address.")
    user = find_user(email)
    if request.path == "/register":
        if len(password) < 8:
            abort(400, "Use at least 8 characters for the password.")
        if user:
            abort(400, "This email is already registered. Log in instead.")
    elif not user or not check_password_hash(user["password"], password):
        abort(400, "Email or password is incorrect.")
    old = get_otp(email)
    if old and time.time() - int(old["sent"]) < 60:
        abort(400, "Wait one minute before asking for another OTP.")
    code = f"{secrets.randbelow(10**6):06d}"
    new_hash = generate_password_hash(password) if request.path == "/register" else ""
    send_otp(email, code)
    set_otp(email, {"code": generate_password_hash(code), "sent": int(time.time()),
                    "tries": 0, "new_hash": new_hash})
    session.clear()
    session["pending"] = email
    return jsonify(otp=True)

@app.post("/verify")
def verify():
    data = request.get_json()
    email = session.get("pending")
    record = get_otp(email) if email else None
    if not record or time.time() - int(record["sent"]) > 300:
        abort(400, "The OTP expired. Start again.")
    if not count_try(email, record):
        abort(400, "Too many wrong attempts. Start again after a few minutes.")
    if not isinstance(data, dict) or not check_password_hash(record["code"], str(data.get("otp", "")).strip()):
        abort(400, "Incorrect OTP.")
    set_otp(email)
    new = bool(record["new_hash"])
    user = find_user(email) or add_user(email, record["new_hash"])
    session.clear()
    session["uid"], session["email"] = user["uid"], email
    if TOPIC_ARN and not new:
        try:
            boto3.client("sns").publish(TopicArn=TOPIC_ARN, Subject="TaskBuddy login",
                Message="You just logged in to TaskBuddy. If this was not you, contact the admin.",
                MessageAttributes={"user_id": {"DataType": "String", "StringValue": user["uid"]}})
        except Exception:
            app.logger.exception("Login email failed")
    return jsonify(ok=True)

@app.get("/me")
def me():
    return jsonify(email=session.get("email", ""))

@app.get("/logout")
def logout():
    session.clear()
    return redirect("/")

@app.errorhandler(400)
def bad(e):
    return jsonify(error=e.description), 400

@app.get("/")
def home():
    return app.send_static_file("home.html")

@app.get("/app")
def tasks_page():
    return app.send_static_file("index.html")

@app.get("/tasks")
def list_tasks():
    return jsonify(sorted(load().values(), key=lambda t: t["due_at"]))

@app.post("/tasks")
@app.put("/tasks/<task_id>")
def write(task_id=None):
    data = request.get_json()
    if not isinstance(data, dict):
        abort(400, "Send task details as JSON.")
    old = load().get(task_id) if task_id else None
    if task_id and not old:
        abort(404)
    task = clean(data)
    sent = {r["at"] for r in (old or {}).get("reminders", []) if r["sent"]}
    for r in task["reminders"]:
        r["sent"] = r["at"] in sent
    task.update(user_id=session["uid"], task_id=task_id or uuid.uuid4().hex)
    save(task["task_id"], task)
    schedule(task)
    if old:
        if old["status"] != task["status"]:
            notify("TaskBuddy task update", f'Task "{task["title"]}" changed from {old["status"]} to {task["status"]}.')
        elif any(old[k] != task[k] for k in ("title", "description", "priority", "due_at")) or \
                [r["at"] for r in old["reminders"]] != [r["at"] for r in task["reminders"]]:
            notify("TaskBuddy task update", f'Task "{task["title"]}" was updated. Please check its details.')
    return jsonify(task)

@app.delete("/tasks/<task_id>")
def delete(task_id):
    unschedule(task_id)
    save(task_id)
    return "", 204


TIME = re.compile(r"([01]\d|2[0-3]):[0-5]\d$")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}$")

def clean_todo(data):
    title = str(data.get("title", "")).strip()
    if not title or len(title) > 60:
        abort(400, "Title must be 1 to 60 characters.")
    date, clock = str(data.get("date", "")), str(data.get("time", ""))
    if not DATE.match(date):
        abort(400, "Choose a valid day.")
    if clock and not TIME.match(clock):
        abort(400, "Enter a valid time.")
    remind = bool(data.get("remind")) and bool(clock)
    return {"title": title, "description": str(data.get("description", ""))[:120], "date": date,
            "time": clock, "remind": remind, "done": bool(data.get("done")),
            "remind_at": parse(data.get("remind_at")).isoformat() if remind else ""}

def unschedule_todo(task_id):
    if scheduler and task_id in load_todos():
        try:
            scheduler.delete_schedule(Name=task_id)
        except scheduler.exceptions.ResourceNotFoundException:
            pass

def schedule_todo(item):
    unschedule_todo(item["task_id"])
    if not scheduler or not item["remind"] or item["done"] or item["sent"]:
        return
    when = parse(item["remind_at"])
    if when <= datetime.now(timezone.utc):
        return
    scheduler.create_schedule(
        Name=item["task_id"], ScheduleExpression=f"at({when:%Y-%m-%dT%H:%M:%S})",
        FlexibleTimeWindow={"Mode": "OFF"}, ActionAfterCompletion="DELETE",
        Target={"Arn": LAMBDA_ARN, "RoleArn": ROLE_ARN, "Input": json.dumps(
            {"kind": "todo", "user_id": item["user_id"], "task_id": item["task_id"], "remind_at": item["remind_at"]})})

@app.get("/todos")
def list_todos():
    return jsonify(sorted(load_todos().values(), key=lambda t: (t["date"], t["time"] or "99:99")))

@app.post("/todos")
@app.put("/todos/<task_id>")
def write_todo(task_id=None):
    data = request.get_json()
    if not isinstance(data, dict):
        abort(400, "Send the item as JSON.")
    todos = load_todos()
    old = todos.get(task_id) if task_id else None
    if task_id and not old:
        abort(404)
    item = clean_todo(data)
    same_day = [t for k, t in todos.items() if k != task_id and t["date"] == item["date"]]
    if len(same_day) >= 50:
        abort(400, "You can plan up to 50 items for one day.")
    if item["remind"] and sum(1 for t in same_day if t["remind"]) >= 10:
        abort(400, "You can set up to 10 email reminders for one day.")
    item["sent"] = bool(old and old["sent"] and old["remind_at"] == item["remind_at"])
    item.update(user_id=session["uid"], task_id=task_id or "todo-" + uuid.uuid4().hex)
    save(item["task_id"], item)
    schedule_todo(item)
    return jsonify(item)

@app.delete("/todos/<task_id>")
def delete_todo(task_id):
    unschedule_todo(task_id)
    save(task_id)
    return "", 204
