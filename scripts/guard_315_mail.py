"""Gate captured isolated Auth messages before a separately authorized relay.
No SMTP client, credentials, delivery, or storage of the message or addresses.
"""
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser
from urllib.parse import urlsplit, parse_qs
import os
import re


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ('href','src','action'):
                if tag != 'a' or key != 'href' or not value:
                    raise ValueError('unexpected resource')
                self.targets.append(value)


def validate(raw, source, kind, recipient, sender):
    if source not in ('production','beta') or kind not in ('signup','recovery'):
        raise ValueError('unknown flow')
    origin = 'https://'+source+'.sakura-315.test'
    target = origin+('/' if source == 'beta' else '/sakura-one/')
    msg = BytesParser(policy=policy.default).parsebytes(raw)
    if msg.defects or any(k.lower().startswith('resent-') for k in msg):
        raise ValueError('invalid message')
    for k, expected in [('To',recipient),('From',sender)]:
        if (not expected or len(msg.get_all(k,[])) != 1 or msg[k].defects or
                [a.addr_spec for a in msg[k].addresses] != [expected]):
            raise ValueError('address mismatch')
    if any(k in msg for k in ('Cc','Bcc','Reply-To','Sender')) or msg.get_content_type() != 'text/html':
        raise ValueError('unexpected headers or format')
    links = Links()
    links.feed(msg.get_content())
    links.close()
    if len(links.targets) != 1:
        raise ValueError('one link required')
    url = urlsplit(links.targets[0])
    args = parse_qs(url.query,keep_blank_values=True,strict_parsing=True)
    if (url.scheme != 'https' or url.netloc != origin[8:] or url.fragment or
            url.path != '/gateway/auth/v1/verify' or set(args) != {'token','type','redirect_to'} or
            args['type'] != [kind] or args['redirect_to'] != [target] or
            len(args['token']) != 1 or not re.fullmatch(r'[A-Za-z0-9_-]+',args['token'][0])):
        raise ValueError('verification target mismatch')


def reserve(folder, raw, source, kind, recipient, sender):
    """Use one persistent private ledger for both origins. Never retry after uncertainty."""
    try:
        validate(raw, source, kind, recipient, sender)
    except Exception:
        raise ValueError('message refused') from None
    st = folder.lstat()
    if folder.is_symlink() or not folder.is_dir() or st.st_uid != os.getuid() or st.st_mode & 0o077:
        raise ValueError('private ledger required')
    if kind == 'recovery' and (
            not (folder/'signup-confirmed').is_file() or
            not (folder/'signup').is_file() or
            (folder/'signup').read_text() != source+' reserved\n'):
        raise ValueError('confirm registration first')
    with (folder/kind).open('xb') as f:
        f.write((source+' reserved\n').encode())
        f.flush()
        os.fsync(f.fileno())
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
