"""Only inside the offline GoTrue/Mailpit fixture. No external address input."""
import secrets
from uuid import UUID
import recovery_otp_real_auth_candidate_v1 as f

identities = []
for role in ('coach', 'athlete', 'parent'):
    email = 'family-' + role + '@example.invalid'
    password = secrets.token_urlsafe(24)
    created = f.req(f.AUTH+'/signup', {'email': email, 'password': password})
    assert not created.get('access_token')
    destination = f.req(f.get_mail(email,signup=True), expected=(302,303))
    assert destination.startswith(f.SITE) and 'error' not in destination
    session = f.login(email, password)
    assert session['user']['id'] == created['id']
    f.req(f.AUTH+'/logout', {}, bearer=session['access_token'], expected=204)
    again = f.login(email,password)
    user = f.req(f.AUTH+'/user',bearer=again['access_token'])
    assert user['id'] == created['id'] and user['email_confirmed_at']
    identities.append(UUID(user['id']))
assert len(set(identities)) == 3
print(*identities)
