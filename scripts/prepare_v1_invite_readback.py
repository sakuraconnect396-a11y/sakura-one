"""Apply only to a local copy of the reviewed beta220, beta222, beta223, beta224, beta226, beta235, beta239, beta240, beta241, beta242, beta248, beta249, beta260, beta261, beta265, beta268, beta269, beta272, beta289, beta290, beta299 or beta314 bundle."""
from hashlib import sha256
from pathlib import Path
import sys

page = Path(sys.argv[1]) / 'index.html'
source = page.read_bytes()
if sha256(source).hexdigest() not in {
    '61391ec8ed2be96e97d4abbad6633a49caa14b0fb6f5b6a1c8a85b32576a430b',
    '0c445d60dcc9a7f132ac2c27aa3ef4d76372cdca82d91a3d3ebd63d3e4551ffc',
    '5d55319154d4b54a180429a51479202b3a7b20b33b36d95472ea7a1f31a1ebd7',
    '7c01b38f62250259a7da011b51203ac723934b38fde27cd95ba285cd9c8fd701',
    '37f174fcac6adf7141c37cc96842720e29cd19fd2da719bf0efc151cb98276e5',
    '5ebfd567b8a7b5872b6b2ebbb87ecbaee4bc61112f686c1023eb9cbeafa608d1',
    'ecfe667b5f5b3d9bcf25d555753a612801aa3df3320acc5d95e9494c734c9e9a',
    '39ffa936cb55dc59475ceae35ce35f4395204c43c4204cc59fc7532769f3994d',
    'c95d7a5fa529208f89883b41adebb42d4e1c9e4ec1b5f8c4faf8da9444abee6b',
    'b5fb6e3146dba15422ecf0d0ce05b3689b640775e9703dff44b8eed8557081b1',
    '4e34710f430f3959244d7f43f49b6c25170c77615dac5cde45800956b0da6144',
    '33fcd6200b65547a26594f69f823c73a0de677f4d27201779d7d05b9816bdf4f',
    'd953ba629b07a53cadb13bc4ec1b621ea07bae4deebe14feda120574a3d47e51',
    'fb2204d89a2e2b1293271acdaf5ac09fe881681dad849e127bbe37fd8e9e35f9',
    '23d33d3baec0f985f480c0e7af671c13aeca5a47e5cfca0c0eaf8350b5e9e33e',
    '18e14ed78fe9223571ee1654cf471b163d02e5dbaa270d0aeba48ba3f4516de3',
    '7ea59357d543f62ba60b6342ffa5a61d1dac856a2e3f3c4b310d8be3255db573',
    '68f156fcb4ecf8f32ad50d8a5b74f4b6b6ee6a4248fa33106be4e8451223b296',
    'c6f19955c520f26d37f9f6452e5afbedb45881197db5209db1a124265d2e8b66',
    '0578a2bd1e292399ab81ffb2cd8267a7f64eb39e932d22d0f2f968f271f584b6',
    'ae7a9077681b16764d2b13c26d1e0985be19692903ae17f4d82f7d48e9bc4b58',
    '637d5e38edeb18cb2a5ede465172688bb7e8da80187eb0b8210af79c57663787',
}:
    raise SystemExit('Expected beta220, beta222, beta223, beta224, beta226, beta235, beta239, beta240, beta241, beta242, beta248, beta249, beta260, beta261, beta265, beta268, beta269, beta272, beta289, beta290, beta299 or beta314 HTML. Review newer changes before applying.')
html = source.decode()
# Offer reset only after a successful empty read, never during the first POST.
for old, new in [
    ("action.dataset.mode!=='home'||action.dataset.lock", "action.dataset.lock"),
    ("""   }else{
    $('joinStatus22').textContent='参加中のチームはまだありません。""",
     """   }else if(!joinRejected214){
    $('joinStatus22').textContent='参加中のチームはまだありません。受付結果は未確認です。時間をおいて参加状況を再確認してください。コーチに確認済みの場合はコードを入力し直せます。';
    showJoinReadback177('check',true);
    $('joinReset214').hidden=false;
   }else{
    $('joinStatus22').textContent='参加中のチームはまだありません。"""),
]:
    if html.count(old) != 1:
        raise SystemExit('Unexpected invite handler')
    html = html.replace(old, new)
page.write_text(html)
