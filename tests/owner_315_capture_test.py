"""Exercise the in-memory fixture SMTP protocol with no listener or socket."""
from io import BytesIO
from types import SimpleNamespace
from queue import Queue
from owner_315_local import Capture, TO
from qa_315_preflight import sample
from guard_315_mail import validate


def check(address):
    capture=object.__new__(Capture)
    capture.connection=SimpleNamespace(settimeout=lambda s:None)
    capture.server=SimpleNamespace(inbox=Queue())
    capture.rfile=BytesIO((b'EHLO localhost\r\nMAIL FROM:<sender@fixture.invalid>\r\nRCPT TO:<'+
        address.encode()+b'>\r\nDATA\r\n'+sample('signup').replace(b'\n',b'\r\n')+b'.\r\nQUIT\r\n'))
    capture.wfile=BytesIO()
    capture.handle()
    if address==TO:
        validate(capture.server.inbox.get_nowait(),'beta','signup',TO,'sender@fixture.invalid')
        assert b'354 ' in capture.wfile.getvalue()
    else:
        assert capture.server.inbox.empty() and b'550 ' in capture.wfile.getvalue()


if __name__=='__main__':
    check(TO)
    check('wrong@fixture.invalid')
    print('SMTP fixture capture and wrong recipient rejection PASS')
