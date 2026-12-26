"""Build an unpublished beta directory. Never connects to a database or uploads files."""
import argparse
import base64
import json
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DB = re.compile(r"https://([a-z0-9]{20})\.supabase\.co")
TOKEN = re.compile(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")
ASSETS = ("icon-180.png", "icon-192.png", "icon-512.png", "sakura-one-logo.png", "sakura-one-logo-transparent.png")
BETA_APP_MODULES = ("reflection-app-052.mjs", "team-notes-052.js", "competition-decision-v1.mjs", "parent-fees-v1.mjs", "coach-sibling-fees-v1.mjs",
                    "coach-fee-enrollment-v1.mjs", "coach-fee-deadlines-v1.mjs", "coach-fee-receipts-v1.mjs", "parent-inbox-v1.mjs")
# The parent-access demo module is not an app dependency: the verified
# login guide is inline. The ordinary beta build deliberately omits demos.
# These optional entry points already have gates in the app. A normal package
# must not include them just because index.html mentions them.
OPTIONAL_PAGE_MODULES = frozenset({
    "former-athlete-archive-v1.mjs", "chat-scoped-rehearsal-v1.mjs", "drafts/chat-contact-integration-v1.mjs",
})
PAGE_MODULE_IMPORT = re.compile(r"""\bimport\(\s*['"]\./([a-zA-Z0-9_./-]+\.mjs)['"]\s*\)""")
LEGACY_ROOM_MODULES = (
    "chat-contact-integration-v1.mjs", "chat-beta-mount-v1.mjs", "chat-room-view-v1.mjs",
    "chat-room-controller-v1.mjs", "chat-rest-v1.mjs",
)
PUBLIC_SITE_HOSTS = {"sakuraconnect396-a11y.github.io", "sakura-one.pages.dev"}
SITE_ROOT = re.compile(r"(https?)://([a-z0-9.-]+)(?::([0-9]{1,5}))?/?", re.ASCII | re.IGNORECASE)
DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
DNS_TLD = re.compile(r"[a-z][a-z0-9-]*")


def canonical_site_origin(value, *, allow_local=False):
    # Match the browser's serialized origin, not the spelling of a copied URL.
    # Only site roots are allowed: no subpaths, credentials, queries or hashes.
    match = SITE_ROOT.fullmatch(value) if isinstance(value, str) else None
    if not match:
        raise ValueError("Use a separate HTTPS site root, with no path, query or fragment.")
    scheme, host, port = match.groups()
    scheme, host = scheme.lower(), host.lower()
    port = int(port) if port else (443 if scheme == "https" else 80)
    if not 1 <= port <= 65535:
        raise ValueError("Invalid beta site port.")
    if scheme == "http":
        if not allow_local or host != "127.0.0.1" or match[3] is None:
            raise ValueError("Only an explicit loopback fixture may use HTTP.")
    else:
        labels = host.split(".")
        if len(host) > 253 or len(labels) < 2 or not all(DNS_LABEL.fullmatch(label) for label in labels) or not DNS_TLD.fullmatch(labels[-1]):
            raise ValueError("Use a valid HTTPS hostname for the separate beta site.")
        if host in PUBLIC_SITE_HOSTS or host.endswith(".supabase.co"):
            raise ValueError("The beta site must be separate from the existing site and database.")
    return scheme + "://" + host + ("" if port == (443 if scheme == "https" else 80) else f":{port}")


def replace_once(text, pattern, value):
    changed, count = re.subn(pattern, lambda _: value, text)
    if count != 1:
        raise ValueError("App layout changed; inspect the beta builder before publishing.")
    return changed


def build(beta_url, anon_key, site_origin, output, root=ROOT, *, scoped_chat_rehearsal=False, legacy_room_rehearsal=False):
    target = DB.fullmatch(beta_url)
    if not target:
        raise ValueError("Use the exact HTTPS Supabase project origin, with no path.")
    site_origin = canonical_site_origin(site_origin, allow_local=True)
    if legacy_room_rehearsal and not scoped_chat_rehearsal:
        raise ValueError("Legacy rooms can only be packaged alongside the scoped chat rehearsal.")
    if scoped_chat_rehearsal and (not site_origin.startswith("http://127.0.0.1:") or target[1] != "f" * 20):
        raise ValueError("Scoped chat rehearsal requires a loopback site and the synthetic project.")

    source = (root / "index.html").read_text(encoding="utf-8")
    prod = re.findall(r"^const base='(https://[a-z0-9]{20}\.supabase\.co)';$", source, re.MULTILINE)
    if len(prod) != 1 or beta_url == prod[0] or site_origin == prod[0]:
        raise ValueError("Production or an unknown source configuration is not a beta target.")
    if not TOKEN.fullmatch(anon_key) or len(anon_key) > 2048:
        raise ValueError("Use the beta project's legacy anon key; never a secret/service key.")
    try:
        payload = anon_key.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (ValueError, UnicodeError):
        raise ValueError("Invalid anon key.") from None
    if not isinstance(claims, dict) or claims.get("role") != "anon" or claims.get("ref") != target[1]:
        raise ValueError("Expected the matching beta project's anon key.")

    page = replace_once(source, r"(?m)^const base='[^']+';$", f"const base='{beta_url}';")
    page = replace_once(page, r"(?m)^const rawPagesPreviewV1=.*;$", "const rawPagesPreviewV1=false;")
    # The stand-alone owner demo is deliberately not packaged with a beta build.
    page = replace_once(page, r'(?m)^<a id="contactDemoEntryV1"[^>]*>[^<]*</a>$', "")

    # The private student build must never offer device-only recording.
    page = replace_once(page, r"SAKURA ONE · 0\.52-dev", "SAKURA ONE · β版 0.52")
    page = replace_once(page, r'<details id="signup23">', """
<details id="recovery84"><summary>パスワードを忘れた方・コーチの初回設定</summary>
<p>管理者がアカウントを用意したコーチは、招待コードなしでパスワードを設定できます。未登録の場合は管理者にご連絡ください。</p>
<form id="request84">
<p>登録したメールアドレスを入力してください。メールのリンクは、送信を依頼した端末の同じブラウザで開いてください。</p>
<label>登録メールアドレス<input id="recoverEmail84" type="email" autocomplete="email" required></label>
<button class="primary" type="submit">再設定メールを送信</button></form>
<form id="change84" hidden>
<label for="newPassword84">新しいパスワード（8文字以上）</label>
<div class="login-password31"><input type="password" id="newPassword84" autocomplete="new-password" minlength="8" required>
<button class="login-toggle31" id="newToggle84" aria-controls="newPassword84" aria-label="パスワードを表示" aria-pressed="false" type="button">表示</button></div>
<button class="primary" type="submit">パスワードを変更する</button></form>
<p role="status" id="message84"></p></details>
<details id="signup23">""")
    page = replace_once(page, r'<div id="account20" hidden>', """
<details id="install84"><summary>ホーム画面に追加する方法</summary>
<p>iPhoneではSafariの共有メニューから「ホーム画面に追加」を選びます。</p>
<p>AndroidではChromeの右上のメニューから「ホーム画面に追加」または「アプリをインストール」を選びます。</p></details>
<div id="account20" hidden>""")
    recovery = (root / "scripts/beta_recovery_052.js").read_text(encoding="utf-8")
    page = replace_once(page, r'function signedIn31\(active\)\{', recovery + "\nfunction signedIn31(active){")
    page = replace_once(page, r'(?m)^<p>デモは架空データのテスト環境です。</p>$', "")
    page = replace_once(page, r'(?m)^<button class="soft" id="demo20" [^\n]+</button>$', "")
    page = replace_once(page, r"(?m)^\$\('demo20'\)\.onclick=.*?;\$\('back20'\)\.onclick=.*?;$", "")
    if 'id="demo20"' in page or "classList.add('demo20')" in page:
        raise ValueError("Unexpected demo entry in the student build.")

    if scoped_chat_rehearsal:
        room_flag = ' data-legacy-room-rehearsal="enabled"' if legacy_room_rehearsal else ''
        page = replace_once(page, r'\A<!doctype html>\n<html lang="ja">',
                            '<!doctype html>\n<html lang="ja" data-scoped-chat-rehearsal="enabled"' + room_flag + '>')
    page = replace_once(page, r"(?m)^const key='[^']+';$", f"const key='{anon_key}';")
    # Enrollment in this private pilot requires an invite. The app requests
    # only email/password from Auth; the database still validates membership.
    page = replace_once(page, r"<summary>初めての方はアカウントを作成</summary>",
        "<summary>新規登録（選手・保護者）</summary>")
    page = replace_once(page, r'<label>招待コード（任意）(?:<input id="registerInvite34"[^>]+>)</label>',
        '<label>招待コード<input id="registerInvite34" type="text" autocomplete="off" '
        'autocapitalize="none" spellcheck="false" aria-describedby="betaSignupInvite052" required></label>'
        '<p id="betaSignupInvite052" class="muted">選手・保護者の初回登録には、それぞれ専用の招待コードが必要です。コーチにお尋ねください。'
        'すでに登録済みの方は、上のログインから進めます。</p>')
    page = replace_once(page, r"if\(invite&&!inviteCodePattern32.test\(invite\)\)\{",
        "if(!inviteCodePattern32.test(invite)){")
    page = replace_once(page, r"招待コードの形式を確認してください。登録だけ行う場合は空欄にできます。",
        "コーチから届いた招待コードを確認してください。")
    # GoTrue accepts redirect_to in the signup query string. Pin the target to
    # the same beta root serving this build, not a value from an incoming URL.
    redirect_arg = 'new URLSearchParams({redirect_to:' + json.dumps(site_origin + "/") + '})'
    page = replace_once(page, r"request\('/auth/v1/signup',\{", f"request('/auth/v1/signup?'+{redirect_arg},{{")
    page = replace_once(page, r"このタブでログインすると、招待コードが参加欄に入ります。",
        "登録した画面を閉じずに戻ってログインすると、招待コードが自動入力されます。画面を開き直した場合は「その他」で再入力してください。")
    page = replace_once(page, r"<title>SAKURA ONE</title>",
        f'<meta http-equiv="Content-Security-Policy" content="connect-src {beta_url}; form-action \'none\'">'
        '<meta name="robots" content="noindex,nofollow"><meta name="referrer" content="no-referrer"><title>SAKURA ONE 確認版</title>')
    page = replace_once(page, r"<body>", '<body><p class="notice" role="note">SAKURA ONE β版｜登録済みの方はそのままログインできます。</p>')
    guard = ('\nif (location.origin !== ' + json.dumps(site_origin) + ') {'
        'document.body.replaceChildren(document.createTextNode("確認版の接続先を確認できません。指定されたURLから開いてください。"));'
        'throw new Error("Beta site origin mismatch");}\n')
    class Scripts(HTMLParser):
        def __init__(self):
            super().__init__()
            self.scripts = []
            self.external = []
        def handle_starttag(self, tag, attrs):
            if tag == "script":
                if attrs == [("src", "./team-notes-052.js")]:
                    self.external.append(attrs[0][1])
                    return
                if attrs:
                    raise ValueError("Inspect every app script before adding beta script attributes.")
                self.scripts.append(self.getpos())
    parser = Scripts()
    parser.feed(page)
    if len(parser.scripts) != 3 or parser.external != ["./team-notes-052.js"]:
        raise ValueError("Inspect every app script before adding new script tags.")
    starts = [0]
    starts.extend(m.end() for m in re.finditer("\n", page))
    for line, col in reversed(parser.scripts):
        offset = starts[line - 1] + col + len("<script>")
        callback = ""
        if (line, col) == parser.scripts[0]:
            # The app uses password login, not sessions returned through a URL.
            # Treat a URL fragment as untrusted: never adopt its credentials.
            callback = """
{
  const callbackUrl = new URL(location.href);
  const authFragment = new URLSearchParams(callbackUrl.hash.slice(1));
  const failures = ['error','error_code','error_description'];
  const credentials = ['access_token','refresh_token','provider_token','provider_refresh_token'];
  const failed = failures.some(p=>authFragment.has(p)||callbackUrl.searchParams.has(p));
  const hasAuthReturn = failed || credentials.some(p=>authFragment.has(p)||callbackUrl.searchParams.has(p));
  if (hasAuthReturn) {
    for (const p of [...failures,...credentials,'token_type','expires_at','expires_in','type','code']) {
      callbackUrl.searchParams.delete(p);
    }
    history.replaceState(null,'',callbackUrl.pathname+callbackUrl.search);
    document.getElementById('status20').textContent = failed
      ? '確認リンクを使えませんでした。新しい確認メールが届いていたら、そちらを開いてください。すでに確認済みならログインできます。入れない場合はチームのコーチにご相談ください。'
      : '登録したメールアドレスとパスワードでログインしてください。招待コードは「その他」で入力できます。ログインできない場合はコーチにご相談ください。';
  }
}
"""
        page = page[:offset] + guard + callback + page[offset:]
    if prod[0] in page:
        raise ValueError("Production backend still appears in the beta app.")

    manifest = json.loads((root / "manifest.webmanifest").read_text(encoding="utf-8"))
    manifest.update(name="SAKURA ONE 確認版", short_name="SAKURA 確認版")
    offline_page = (root / "scripts/beta_offline_052.html").read_bytes()
    worker_source = (root / "scripts/beta_worker_052.js").read_text(encoding="utf-8")
    cache_prefix = f"sakura-beta-{target[1]}-"
    revision = sha256(offline_page + worker_source.encode()).hexdigest()[:12]
    worker = worker_source
    for marker, value in (
        ("__BETA_SITE__", site_origin), ("__BETA_CACHE__", cache_prefix + "offline-" + revision),
        ("__BETA_PREFIX__", cache_prefix),
    ):
        worker = replace_once(worker, marker, json.dumps(value))

    unknown_modules = set(PAGE_MODULE_IMPORT.findall(page)) - set(BETA_APP_MODULES) - OPTIONAL_PAGE_MODULES
    if unknown_modules:
        raise ValueError("Inspect new app modules before staging: " + ", ".join(sorted(unknown_modules)))
    names = [*ASSETS]
    pending = list(BETA_APP_MODULES)
    if scoped_chat_rehearsal:
        pending.append("chat-scoped-rehearsal-v1.mjs")
    if legacy_room_rehearsal:
        pending.extend("drafts/" + name for name in LEGACY_ROOM_MODULES)
    while pending:
        module = pending.pop()
        if module in names:
            continue
        assets = (root / module).read_text(encoding="utf-8")
        if prod[0] in assets:
            raise ValueError("Production backend appears in a beta module.")
        names.append(module)
        pending.extend(re.findall(r"['\"]\./(reflection-[a-z0-9-]+-052\.mjs)['\"]", assets))
    contents = {name: (root / name).read_bytes() for name in names}
    contents.update({"index.html": page.encode(), "sw.js": worker.encode(), "offline.html": offline_page,
        "manifest.webmanifest": (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode()})
    output.mkdir(exist_ok=False)
    for name, data in contents.items():
        destination = output / name
        destination.parent.mkdir(exist_ok=True)
        destination.write_bytes(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--beta-url", required=True)
    parser.add_argument("--anon-key-file", required=True, type=Path)
    parser.add_argument("--site-origin", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--scoped-chat-rehearsal", action="store_true", help="Synthetic loopback testing only")
    parser.add_argument("--legacy-room-rehearsal", action="store_true",
                        help="Include optional legacy rooms in the synthetic scoped-chat rehearsal")
    args = parser.parse_args()
    try:
        build(args.beta_url, args.anon_key_file.read_text(encoding="utf-8").strip(), args.site_origin, args.output,
              scoped_chat_rehearsal=args.scoped_chat_rehearsal, legacy_room_rehearsal=args.legacy_room_rehearsal)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
