"""Signing in with OpenID Connect, built in, without dependencies.

The authorization code flow with PKCE: /auth/login sends the browser to the identity
provider; /auth/callback takes the code back, exchanges it for an ID token at the token
endpoint, and checks the token: signed with RS256 by a key of the provider's JWKS, issued
by the configured issuer, for this client, not expired, with the nonce of this sign-in.
The user and their groups then live in a session cookie signed with HMAC-SHA256
(CHECKLI_SESSION_SECRET). /auth/logout ends it.

  [access]
  mode = "oidc"
  [access.oidc]
  issuer = "https://id.example.com/realms/company"
  client_id = "checkli"
  client_secret_env = "CHECKLI_OIDC_SECRET"     # the name of the variable, never the secret
  redirect_uri = "https://checkli.example.com/auth/callback"
  groups_claim = "groups"
  user_claim = "preferred_username"
"""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
import urllib.parse
import urllib.request

DIGEST_INFO = bytes.fromhex('3031300d060960864801650304020105000420')   # SHA-256, for PKCS#1 v1.5


def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('ascii')


def unb64url(text):
    return base64.urlsafe_b64decode(text + '=' * (-len(text) % 4))


def rs256_verify(n, e, signed, sig):
    """RSASSA-PKCS1-v1_5 with SHA-256: the whole encoded message is compared, nothing parsed"""
    k = (n.bit_length() + 7) // 8
    if len(sig) != k:
        return False
    s = int.from_bytes(sig, 'big')
    if s >= n:
        return False
    em = pow(s, e, n).to_bytes(k, 'big')
    t = DIGEST_INFO + hashlib.sha256(signed).digest()
    if k < len(t) + 11:
        return False
    expected = b'\x00\x01' + b'\xff' * (k - len(t) - 3) + b'\x00' + t
    return hmac.compare_digest(em, expected)


def verify_jwt(token, keys, issuer, audience, nonce=None, now=None, leeway=60):
    """-> the claims of a valid RS256 token, or raises ValueError"""
    try:
        h64, p64, s64 = token.split('.')
        header, claims, sig = json.loads(unb64url(h64)), json.loads(unb64url(p64)), unb64url(s64)
    except (ValueError, json.JSONDecodeError):
        raise ValueError('not a JWT')
    if header.get('alg') != 'RS256':
        raise ValueError(f'alg {header.get("alg")}: only RS256 is accepted')
    candidates = [k for k in keys if k.get('kty') == 'RSA' and (not header.get('kid') or k.get('kid') == header.get('kid'))]
    if not any(rs256_verify(int.from_bytes(unb64url(k['n']), 'big'), int.from_bytes(unb64url(k['e']), 'big'),
                            f'{h64}.{p64}'.encode('ascii'), sig) for k in candidates):
        raise ValueError('the signature does not hold')
    now = now or time.time()
    if claims.get('iss') != issuer:
        raise ValueError('another issuer')
    aud = claims.get('aud')
    if audience not in (aud if isinstance(aud, list) else [aud]):
        raise ValueError('another audience')
    if float(claims.get('exp', 0)) + leeway < now:
        raise ValueError('expired')
    if claims.get('nbf') and float(claims['nbf']) - leeway > now:
        raise ValueError('not valid yet')
    if nonce is not None and claims.get('nonce') != nonce:
        raise ValueError('another nonce')
    return claims


class OIDC:
    def __init__(self, cfg, fetch=None):
        self.issuer = cfg.get('issuer', '').rstrip('/')
        self.client_id = cfg.get('client_id', '')
        self.secret = os.environ.get(cfg.get('client_secret_env', 'CHECKLI_OIDC_SECRET'), '')
        self.redirect = cfg.get('redirect_uri', '')
        self.scope = cfg.get('scope', 'openid profile email')
        self.groups_claim = cfg.get('groups_claim', 'groups')
        self.user_claim = cfg.get('user_claim', 'preferred_username')
        self.hours = float(cfg.get('session_hours', 8))
        key = os.environ.get('CHECKLI_SESSION_SECRET', '')
        if not (self.issuer and self.client_id and self.redirect):
            raise SystemExit('checkli: [access.oidc] needs issuer, client_id and redirect_uri')
        if len(key) < 32:
            raise SystemExit('checkli: OIDC sign-in needs CHECKLI_SESSION_SECRET, 32 characters or more')
        self.key = key.encode('utf-8')
        self.fetch = fetch or self._fetch
        self._meta = None
        self._keys = None

    @staticmethod
    def _fetch(url, data=None):
        req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None,
                                     headers={'Accept': 'application/json'})
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())

    def meta(self):
        if not self._meta:
            self._meta = self.fetch(f'{self.issuer}/.well-known/openid-configuration')
        return self._meta

    def keys(self, refresh=False):
        if not self._keys or refresh:
            self._keys = self.fetch(self.meta()['jwks_uri']).get('keys', [])
        return self._keys

    # -- cookies signed with the session secret
    def seal(self, data):
        body = b64url(json.dumps(data, separators=(',', ':')).encode())
        return body + '.' + b64url(hmac.new(self.key, body.encode(), hashlib.sha256).digest())

    def unseal(self, text):
        try:
            body, mac = text.split('.')
        except (ValueError, AttributeError):
            return None
        if not hmac.compare_digest(b64url(hmac.new(self.key, body.encode(), hashlib.sha256).digest()), mac):
            return None
        data = json.loads(unb64url(body))
        return data if data.get('exp', 0) > time.time() else None

    def cookie(self, h, name):
        for part in h.headers.get('Cookie', '').split(';'):
            k, _, v = part.strip().partition('=')
            if k == name:
                return v
        return None

    def set_cookie(self, name, value, max_age):
        secure = '; Secure' if self.redirect.startswith('https:') else ''
        return f'{name}={value}; Path=/; HttpOnly; SameSite=Lax; Max-Age={max_age}{secure}'

    # -- who is signed in
    def user(self, h):
        from .service import User
        data = self.unseal(self.cookie(h, 'checkli_session') or '')
        if not data:
            return None
        return User(data['u'], data.get('n', ''), data.get('g', []))

    # -- the flow
    def route(self, h, path, query):
        if path == '/auth/login':
            return self.login(h, query)
        if path == '/auth/callback':
            return self.callback(h, query)
        if path == '/auth/logout':
            end = self.meta().get('end_session_endpoint')
            target = f'{end}?client_id={urllib.parse.quote(self.client_id)}' if end else '/'
            return self.redirect_to(h, target, [self.set_cookie('checkli_session', '', 0)])
        h.send(404, {'error': 'no such page'})

    def redirect_to(self, h, url, cookies=()):
        h.send_response(302)
        h.send_header('Location', url)
        for c in cookies:
            h.send_header('Set-Cookie', c)
        h.send_header('Content-Length', '0')
        h.end_headers()

    def login(self, h, query):
        verifier = b64url(secrets.token_bytes(32))
        state, nonce = b64url(secrets.token_bytes(16)), b64url(secrets.token_bytes(16))
        back = urllib.parse.parse_qs(query).get('next', ['/'])[0]
        back = back if re.fullmatch(r'/(?![/\\])[!-~]*', back) else '/'      # a path of this site, printable, no CR or LF
        flow = self.seal({'s': state, 'n': nonce, 'v': verifier, 'b': back, 'exp': time.time() + 600})
        params = {'response_type': 'code', 'client_id': self.client_id, 'redirect_uri': self.redirect, 'scope': self.scope,
                  'state': state, 'nonce': nonce, 'code_challenge_method': 'S256',
                  'code_challenge': b64url(hashlib.sha256(verifier.encode()).digest())}
        url = self.meta()['authorization_endpoint'] + '?' + urllib.parse.urlencode(params)
        self.redirect_to(h, url, [self.set_cookie('checkli_oidc', flow, 600)])

    def callback(self, h, query):
        q = urllib.parse.parse_qs(query)
        flow = self.unseal(self.cookie(h, 'checkli_oidc') or '')
        if not flow or q.get('state', [''])[0] != flow['s']:
            return h.send(400, {'error': 'the sign-in is not the one this browser started; start again at /auth/login'})
        if 'error' in q:
            return h.send(401, {'error': f'the identity provider said {q["error"][0]}'})
        data = {'grant_type': 'authorization_code', 'code': q.get('code', [''])[0], 'redirect_uri': self.redirect,
                'client_id': self.client_id, 'code_verifier': flow['v']}
        if self.secret:
            data['client_secret'] = self.secret
        try:
            tokens = self.fetch(self.meta()['token_endpoint'], data)
            try:
                claims = verify_jwt(tokens['id_token'], self.keys(), self.issuer, self.client_id, flow['n'])
            except ValueError:
                claims = verify_jwt(tokens['id_token'], self.keys(refresh=True), self.issuer, self.client_id, flow['n'])
        except (ValueError, KeyError, OSError) as e:
            return h.send(401, {'error': f'the sign-in did not hold: {e}'})
        groups = claims.get(self.groups_claim, [])
        groups = [g.lstrip('/') for g in (groups if isinstance(groups, list) else [groups])]
        uid = claims.get(self.user_claim) or claims['sub']
        session = self.seal({'u': uid, 'n': claims.get('name', ''), 'g': groups, 'exp': time.time() + self.hours * 3600})
        self.redirect_to(h, flow['b'], [self.set_cookie('checkli_session', session, int(self.hours * 3600)),
                                         self.set_cookie('checkli_oidc', '', 0)])
