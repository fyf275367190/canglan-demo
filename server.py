from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from html.parser import HTMLParser
from html import escape, unescape
from urllib.parse import urlsplit, parse_qs, quote
from http.cookies import SimpleCookie, CookieError
import hashlib, time, hmac, json, mimetypes, os, re, secrets, sqlite3

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / 'public'
DATA = ROOT / 'data'
DATA.mkdir(exist_ok=True)
password_file = DATA / '管理员密码.txt'
if not password_file.exists():
    password_file.write_text(secrets.token_urlsafe(18), encoding='utf8')
PASSWORD = os.getenv('ADMIN_PASSWORD') or password_file.read_text(encoding='utf8').strip()
SESSION_KEY = secrets.token_bytes(32)
COOKIE = 'canglan_admin'
def signature(value):
    return hmac.new(SESSION_KEY, value.encode(), hashlib.sha256).hexdigest()

HTML = (PUBLIC / 'index.html').read_text(encoding='utf8')
JS = (PUBLIC / 'app.js').read_text(encoding='utf8')
images = dict(zip(['hero.jpg', *(f'zb_{i}.png' for i in range(1,5))], ['首页背景','战士装备','法师装备','道士装备','装备属性全图']))
fields = {}
spans = []
class Catalog(HTMLParser):
    section = '顶部导航'
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'section':
            self.section = {'home':'首页','intro':'版本介绍','equipment':'装备图鉴','journey':'开区规则'}.get(a.get('id'), '其他内容')
        if tag == 'footer': self.section = '页脚'
        self.element = a.get('id','')
    def handle_data(self, raw):
        val = raw.strip()
        if not val: return
        line,col = self.getpos()
        start = sum(len(s) for s in lines[:line-1]) + col + raw.index(val)
        key = {'class-name':'gear0name','class-desc':'gear0desc'}.get(getattr(self,'element',''), f't{len(spans)}')
        fields[key] = (self.section, unescape(val))
        spans.append((start,start+len(val),key))
lines = HTML.splitlines(True)
Catalog(convert_charrefs=False).feed(HTML)
gear = list(re.finditer(r'(name|desc): "([^"]*)"',JS))
for i,m in enumerate(gear):
    fields[f'gear{i//2}{m[1]}'] = ('装备图鉴', m[2])
with sqlite3.connect(DATA/'site.db') as db:
    db.executescript('CREATE TABLE IF NOT EXISTS texts(k TEXT PRIMARY KEY,v TEXT); CREATE TABLE IF NOT EXISTS images(k TEXT PRIMARY KEY,mime TEXT,data BLOB);')

class Site(BaseHTTPRequestHandler):
    def reply(self, body, mime='text/html; charset=utf-8', code=200):
        if isinstance(body,str): body=body.encode()
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store' if self.path.startswith('/admin') else 'no-cache')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(body)
    def redirect(self, target, cookie=None):
        self.send_response(303)
        self.send_header('Location', target)
        if cookie: self.send_header('Set-Cookie', cookie)
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()

    def authorized(self):
        cookies = SimpleCookie()
        try:
            cookies.load(self.headers.get('Cookie', ''))
            token, mac = cookies[COOKIE].value.rsplit('.', 1)
            expiry, nonce = token.split('.', 1)
            return hmac.compare_digest(signature(token), mac) and int(expiry) > time.time()
        except (CookieError, KeyError, ValueError):
            return False

    def login_page(self, error=False):
        page = (ROOT/'login.html').read_text(encoding='utf8')
        return self.reply(page.replace('<!--error-->', '<p role="alert">账号或密码有误，请重新输入。</p>' if error else ''), code=401 if error else 200)

    def do_GET(self):
        path=urlsplit(self.path).path.removeprefix('/zh/')
        path=path.strip('/')
        with sqlite3.connect(DATA/'site.db') as db:
            values=dict(db.execute('SELECT k,v FROM texts'))
            if path=='admin/login':
                return self.redirect('/admin') if self.authorized() else self.login_page()
            if path=='admin':
                if not self.authorized(): return self.redirect('/admin/login')
                page=(ROOT/'admin.html').read_text(encoding='utf8')
                groups={'首页首屏': []}
                labels={'t1':'浏览器标签页标题','t15':'游戏大标题','t18':'主宣传语 · 第一行','t19':'主宣传语 · 第二行','t20':'介绍 · 第一行','t21':'介绍 · 第二行'}
                for key,(section,default) in fields.items():
                    if default=='\ufeff': continue
                    if section=='首页': section='首页首屏'
                    if key=='t1': section='网站信息'
                    groups.setdefault(section,[]).append(f'<label>{escape(labels.get(key,default[:32]))}<textarea name="{key}">{escape(values.get(key,default))}</textarea></label>')
                controls=''.join(('<details open>' if s=='首页首屏' else '<details>')+'<summary>'+s+'</summary>'+''.join(items)+'</details>' for s,items in groups.items())
                pictures=''.join(f'<label>{title}<img src="/assets/{name}"><input type="file" data-name="{name}" accept="image/png,image/jpeg,image/webp"></label>' for name,title in images.items())
                return self.reply(page.replace('<!--texts-->',controls).replace('<!--images-->',pictures))
            if path in ('','index.html','zh'):
                result=HTML
                for a,b,k in reversed(spans):
                    if k in values: result=result[:a]+escape(values[k])+result[b:]
                return self.reply(result)
            if path=='app.js':
                result=JS
                for i,m in reversed(list(enumerate(gear))):
                    key=f'gear{i//2}{m[1]}'
                    if key in values: result=result[:m.start(2)-1]+json.dumps(values[key])+result[m.end(2)+1:]
                return self.reply(result,'text/javascript; charset=utf-8')
            if path.startswith('assets/') and path[7:] in images:
                row=db.execute('SELECT data,mime FROM images WHERE k=?',(path[7:],)).fetchone()
                if row: return self.reply(*row)
            file=(PUBLIC/path).resolve()
            if file.is_relative_to(PUBLIC) and file.is_file(): return self.reply(file.read_bytes(),mimetypes.guess_type(file.name)[0] or 'application/octet-stream')
            self.send_error(404)
    def do_POST(self):
        if self.path=='/admin/login':
            length=int(self.headers.get('Content-Length',0))
            if not 0<length<=4096: return self.send_error(400)
            form=parse_qs(self.rfile.read(length).decode())
            if form.get('username')!=['admin'] or not hmac.compare_digest(form.get('password',[''])[0].encode(), PASSWORD.encode()):
                return self.login_page(True)
            token=f'{int(time.time())+28800}.{secrets.token_hex(16)}'
            return self.redirect('/admin', f'{COOKIE}={token}.{signature(token)}; Path=/admin; HttpOnly; SameSite=Strict; Max-Age=28800')
        if not self.authorized(): return self.send_error(401)
        if self.path=='/admin/logout':
            return self.redirect('/admin/login', f'{COOKIE}=; Path=/admin; HttpOnly; SameSite=Strict; Max-Age=0')
        if self.headers.get('X-Editor')!='1': return self.send_error(403)
        length=int(self.headers.get('Content-Length',0))
        if not 0<length<=20*1024*1024: return self.send_error(413)
        body=self.rfile.read(length)
        with sqlite3.connect(DATA/'site.db') as db:
            if self.path=='/admin/text':
                items=parse_qs(body.decode(),keep_blank_values=True)
                db.executemany('REPLACE INTO texts VALUES (?,?)',[(k,v[0]) for k,v in items.items() if k in fields and v[0]!=fields[k][1]])
                db.executemany('DELETE FROM texts WHERE k=?',[(k,) for k,v in items.items() if k in fields and v[0]==fields[k][1]])
            elif self.path.startswith('/admin/image/') and (name:=self.path.split('/')[-1]) in images:
                mime = 'image/png' if body.startswith(b'\x89PNG\r\n\x1a\n') else 'image/jpeg' if body.startswith(b'\xff\xd8\xff') else 'image/webp' if body[:4]==b'RIFF' and body[8:12]==b'WEBP' else None
                if not mime: return self.send_error(415)
                db.execute('REPLACE INTO images VALUES (?,?,?)',(name,mime,body))
            else: return self.send_error(404)
        self.reply('已保存','text/plain; charset=utf-8')

if __name__=='__main__':
    ThreadingHTTPServer(('127.0.0.1',int(os.getenv('PORT','8765'))),Site).serve_forever()
