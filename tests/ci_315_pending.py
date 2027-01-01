"""Inside the disposable Postgres container's network namespace only."""
import queue
import socket
import socketserver
import sys
import threading
from owner_315_local import Capture, exercise, report

if not __debug__ or socket.if_nameindex()!=[(1,'lo')] or sys.argv[1] not in ('beta','production'):
    sys.exit(2)
with socketserver.TCPServer(('127.0.0.1',1025),Capture) as smtp:
    smtp.inbox=queue.Queue()
    threading.Thread(target=smtp.serve_forever,daemon=True).start()
    try:
        exercise(smtp,sys.argv[1],'http://127.0.0.1:9999')
    except Exception as exc:
        report(sys.argv[1],exc)
        sys.exit(1)
    print(sys.argv[1],'LOCAL_AUTH_CAPTURE PASS')
