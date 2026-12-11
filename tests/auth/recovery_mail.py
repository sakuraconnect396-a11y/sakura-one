"""Use the same password recovery endpoints as the trial UI, inside the fixture network."""

import json
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

AUTH = "http://127.0.0.1:9999"
MAIL = "http://127.0.0.1:8025"
CLIENT = build_opener(ProxyHandler({}))
INITIAL_PASSWORD = "fixture-initial-password"
NEW_PASSWORD = "fixture-updated-password"


class RecoveryTemplate(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/recovery.html":
            self.send_error(404)
            return
        html = b"<p>SAKURA-CODE: {{ .Token }}</p>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html)))
        self.end_headers()
        self.wfile.write(html)

    def log_message(self, *_):
        pass


def call(origin, path, *, method="GET", data=None, token=None):
    encoded = None
    headers = {}
    if data is not None:
        headers["Content-Type"] = "application/json"
        encoded = json.dumps(data).encode()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(origin + path, data=encoded, headers=headers, method=method)
    try:
        response = CLIENT.open(request, timeout=3)
    except HTTPError as error:
        response = error
    with response:
        raw = response.read()
        return response.status, json.loads(raw) if raw else None


def wait_for(origin, path):
    for _ in range(25):
        try:
            status, _ = call(origin, path)
            if status == 200:
                return
        except URLError:
            pass
        time.sleep(0.5)
    raise AssertionError("Isolated Auth or SMTP inbox did not become ready")


def create_account(email):
    status, _ = call(AUTH, "/signup", method="POST", data={
        "email": email, "password": INITIAL_PASSWORD,
    })
    assert status == 200, f"Fixture signup returned HTTP {status}"


def recovery_email_code(email):
    status, _ = call(AUTH, "/recover", method="POST", data={"email": email})
    assert status == 200, f"Requesting a recovery code returned HTTP {status}"
    for _ in range(15):
        status, result = call(MAIL, "/api/v1/messages")
        assert status == 200
        for summary in result["messages"]:
            if not any(recipient["Address"] == email for recipient in summary["To"]):
                continue
            status, message = call(MAIL, "/api/v1/message/" + summary["ID"])
            assert status == 200
            text = (message.get("Text") or "") + (message.get("HTML") or "")
            code = re.search(r"SAKURA-CODE:\s*([0-9]{6})\b", text)
            assert code, "Recovery email did not contain the six-digit test code"
            return code[1]
        time.sleep(0.25)
    raise AssertionError("The recovery email did not reach the isolated inbox")


def verify(email, code):
    return call(AUTH, "/verify", method="POST", data={
        "type": "recovery", "email": email, "token": code,
    })


def password_login(email, password):
    return call(AUTH, "/token?grant_type=password", method="POST", data={
        "email": email, "password": password,
    })


def run():
    wait_for(AUTH, "/health")
    wait_for(MAIL, "/api/v1/messages")
    email = "recovery-user@example.invalid"
    expired_email = "expired-code-user@example.invalid"
    create_account(email)
    create_account(expired_email)
    code = recovery_email_code(email)

    wrong = "000000" if code != "000000" else "111111"
    status, rejected = verify(email, wrong)
    assert status in (400, 403) and "access_token" not in rejected
    print("Incorrect recovery code rejected")

    status, session = verify(email, code)
    assert status == 200 and session.get("access_token"), f"Valid code returned HTTP {status}"
    status, _ = call(AUTH, "/user", method="PUT", token=session["access_token"], data={
        "password": NEW_PASSWORD,
    })
    assert status == 200, f"Password update returned HTTP {status}"
    status, _ = call(AUTH, "/logout?scope=local", method="POST", token=session["access_token"])
    assert status in (200, 204), f"Recovery sign-out returned HTTP {status}"
    status, _ = password_login(email, INITIAL_PASSWORD)
    assert status == 400
    status, login = password_login(email, NEW_PASSWORD)
    assert status == 200 and login.get("access_token")
    print("Recovery email, password update and new-password sign-in passed")

    status, rejected = verify(email, code)
    assert status in (400, 403) and "access_token" not in rejected
    print("Used recovery code rejected")

    expired_code = recovery_email_code(expired_email)
    time.sleep(13)
    status, rejected = verify(expired_email, expired_code)
    assert status in (400, 403) and "access_token" not in rejected
    print("Expired recovery code rejected")


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8935), RecoveryTemplate) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            run()
        finally:
            server.shutdown()
