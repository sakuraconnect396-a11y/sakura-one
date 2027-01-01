"""No network, browser, delivery, or credentials."""
from pathlib import Path
from email.message import EmailMessage
import sys, tempfile, re, subprocess
from urllib.parse import urlencode
from unittest import TestCase, main
import device_check_report
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import stage_315_devices as stage
from guard_315_mail import reserve


def sample(kind, source='beta', change='', cc=False):
    origin='https://'+source+'.sakura-315.test'
    url=origin+'/gateway/auth/v1/verify?'+urlencode(dict(type=kind,token='fixture',
        redirect_to=origin+('/' if source=='beta' else '/sakura-one/')))
    m=EmailMessage()
    m['To']='recipient@fixture.invalid'
    m['From']='sender@fixture.invalid'
    if cc:
        m['Cc']='extra@fixture.invalid'
    m.set_content('<a href="'+url+change+'">verify</a>', subtype='html')
    return m.as_bytes()


class QA(TestCase):
    def test_envelope(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            def check(msg, kind='signup',source='beta'):
                reserve(folder,msg,source,kind,'recipient@fixture.invalid','sender@fixture.invalid')
            for bad in [sample('signup',cc=True),sample('signup','production'),sample('recovery'),
                        sample('signup',change='&type=signup'),sample('signup',change='evil'),
                        sample('signup').replace(b'recipient@',b'other@')]:
                with self.assertRaises(ValueError):
                    check(bad)
            with self.assertRaises(ValueError):
                check(sample('recovery'),'recovery')
            self.assertEqual(list(folder.iterdir()),[])
            check(sample('signup'))
            with self.assertRaises(FileExistsError):
                check(sample('signup','production'),source='production')
            (folder/'signup-confirmed').touch()
            with self.assertRaises(ValueError):
                check(sample('recovery','production'),'recovery','production')
            check(sample('recovery'),'recovery')
            with self.assertRaises(FileExistsError):
                check(sample('recovery'),'recovery')
            self.assertEqual((folder/'recovery').read_text(),'beta reserved\n')

    def test_devices(self):
        self.assertEqual(set(device_check_report.sections()[1]),set(range(1,39)))
        for name in stage.DIGEST:
            src=stage.ROOT/'dual-review-315'/name
            files={str(p.relative_to(src)):p.read_bytes() for p in src.rglob('*') if p.is_file()}
            with self.assertRaises(ValueError):
                stage.prepare(name,dict(files,extra=b''))
            qa,out=stage.prepare(name,files)
            self.assertIn(qa.encode(),out['sw.js'])
            self.assertIn((qa+'/gateway').encode(),out['index.html'])
            for js in [out['sw.js'],*re.findall(rb'<script>(.*?)</script>',out['index.html'],re.S)]:
                subprocess.run(['node','--check'],input=js,check=True,stderr=subprocess.DEVNULL)
            self.assertFalse(any(stage.KEY.search(b.decode()) for f,b in out.items() if not f.endswith('.png')))


if __name__=='__main__':
    main()
