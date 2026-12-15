import os
import sqlite3
import secrets
from datetime import datetime, timezone
from functools import wraps
from flask import Flask, request, jsonify, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash

ROOT=os.path.dirname(os.path.abspath(__file__))
DB=os.environ.get('FEATUREFLOW_DB',os.path.join(ROOT,'featureflow.sqlite3'))
app=Flask(__name__,static_folder='dist',static_url_path='')
app.secret_key=os.environ.get('SECRET_KEY',secrets.token_hex(32))
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')
REQUEST_STATES = ('Pendente', 'Aprovado', 'Rejeitado')
PRIORITIES = ('Baixa', 'Média', 'Alta')
DEVELOPMENT_STATES = ('Por iniciar', 'Em desenvolvimento', 'Concluído')
def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def conn():
 c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON');return c
def rows(cur):
 return [dict(x) for x in cur.fetchall()]

def request_items(c, sql, params=()):
 return [item(c, row[0]) for row in c.execute(sql, params)]
def init():
 with conn() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,password TEXT NOT NULL,role TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,description TEXT NOT NULL,author_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'Pendente',priority TEXT,roadmap_order INTEGER,deadline TEXT,dev_status TEXT NOT NULL DEFAULT 'Por iniciar',team TEXT NOT NULL DEFAULT 'Equipa Atlas',responsible TEXT);
  CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY AUTOINCREMENT,request_id INTEGER NOT NULL REFERENCES requests(id),kind TEXT NOT NULL,description TEXT NOT NULL,actor_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL);
  ''')
  if not c.execute('SELECT 1 FROM users LIMIT 1').fetchone():
   users=[('Tiago Martins','tiago@roadmap.pt','user'),('Ricardo Sousa','ricardo@roadmap.pt','product'),('Ana Ferreira','ana@roadmap.pt','project'),('Sofia Costa','sofia@roadmap.pt','dev'),('Marta Lopes','marta@roadmap.pt','user')]
   for name,email,role in users:c.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)',(name,email,generate_password_hash('Demo12345!'),role))
   demo=[('Modo escuro na aplicação','Permitir alternar entre o tema claro e escuro.',1,'Pendente',None,None,None,'Por iniciar'),('Notificações por email','Notificar quando o estado do pedido for alterado.',5,'Aprovado','Alta',1,'2027-01-15','Em desenvolvimento'),('Pesquisa avançada','Filtrar pedidos por estado, prioridade e datas.',1,'Aprovado','Média',2,'2027-02-20','Por iniciar'),('Exportação para PDF','Exportar listas de pedidos em PDF.',5,'Rejeitado',None,None,None,'Por iniciar')]
   for title,desc,author,status,prio,order,deadline,dev in demo:
    cur=c.execute('INSERT INTO requests(title,description,author_id,created_at,status,priority,roadmap_order,deadline,dev_status) VALUES(?,?,?,?,?,?,?,?,?)',(title,desc,author,now(),status,prio,order,deadline,dev))
    c.execute('INSERT INTO history(request_id,kind,description,actor_id,created_at) VALUES(?,?,?,?,?)',(cur.lastrowid,'Criação','Pedido criado',author,now()))
init()
@app.errorhandler(400)
def bad(e):return jsonify(error=getattr(e,'description','Pedido inválido')),400
@app.errorhandler(403)
def forbidden(e):return jsonify(error='Acesso não autorizado'),403
@app.errorhandler(404)
def missing(e):return jsonify(error='Registo não encontrado'),404
@app.errorhandler(409)
def conflict(e):return jsonify(error=getattr(e,'description','Operação inválida')),409

def require(*roles):
 def deco(fn):
  @wraps(fn)
  def wrapper(*a,**kw):
   if not session.get('uid'):return jsonify(error='Autenticação necessária'),401
   if roles and session.get('role') not in roles:return jsonify(error='Sem permissões para esta operação'),403
   return fn(*a,**kw)
  return wrapper
 return deco

def payload():return request.get_json(silent=True) or {}
def error(message,status=400):return jsonify(error=message),status
def item(c,id):
 r=c.execute('''SELECT r.*,u.name author FROM requests r JOIN users u ON u.id=r.author_id WHERE r.id=?''',(id,)).fetchone()
 if not r:return None
 d=dict(r);d['code']=f'FR-{1000+d["id"]}';return d
def log(c,id,kind,description):c.execute('INSERT INTO history(request_id,kind,description,actor_id,created_at) VALUES(?,?,?,?,?)',(id,kind,description,session['uid'],now()))
@app.post('/api/login')
def login():
 d=payload()
 with conn() as c:u=c.execute('SELECT * FROM users WHERE email=?',(str(d.get('email','')).strip().lower(),)).fetchone()
 if not u or not check_password_hash(u['password'],str(d.get('password',''))):return error('Credenciais inválidas',401)
 session.clear();session.update(uid=u['id'],role=u['role']);return jsonify(user={k:u[k] for k in ('id','name','email','role')})
@app.post('/api/logout')
def logout():session.clear();return jsonify(ok=True)
@app.get('/api/me')
@require()
def me():
 with conn() as c:u=c.execute('SELECT id,name,email,role FROM users WHERE id=?',(session['uid'],)).fetchone()
 return jsonify(user=dict(u))
@app.get('/api/requests')
@require()
def list_requests():
 with conn() as c:
  sql='SELECT id FROM requests';params=[]
  if session['role']=='user':sql+=' WHERE author_id=?';params.append(session['uid'])
  sql+=' ORDER BY id DESC';return jsonify(items=request_items(c,sql,params))
@app.post('/api/requests')
@require('user')
def create_request():
 d=payload();title=str(d.get('title','')).strip();desc=str(d.get('description','')).strip()
 if not title or not desc:return error('Título e descrição são obrigatórios')
 if len(title)>150 or len(desc)>5000 or len(title)<3 or len(desc)<8:return error('Título ou descrição inválidos')
 with conn() as c:
  cur=c.execute('INSERT INTO requests(title,description,author_id,created_at) VALUES(?,?,?,?)',(title,desc,session['uid'],now()));log(c,cur.lastrowid,'Criação','Pedido criado com estado Pendente');return jsonify(item=item(c,cur.lastrowid)),201
@app.get('/api/requests/<int:id>')
@require()
def detail(id):
 with conn() as c:
  r=item(c,id)
  if not r:return error('Pedido inexistente',404)
  if session['role']=='user' and r['author_id']!=session['uid']:return error('Acesso não autorizado',403)
  h=rows(c.execute('''SELECT h.*,u.name actor FROM history h JOIN users u ON u.id=h.actor_id WHERE request_id=? ORDER BY h.id ASC''',(id,)))
  return jsonify(item=r,history=h)
@app.patch('/api/requests/<int:id>/decision')
@require('product')
def decision(id):
 d=payload();status=d.get('status')
 if status not in ('Aprovado','Rejeitado'):return error('Decisão inválida')
 with conn() as c:
  r=item(c,id)
  if not r:return error('Pedido inexistente',404)
  if r['status']!='Pendente':return error('Só pedidos pendentes podem ser avaliados',409)
  c.execute('UPDATE requests SET status=? WHERE id=?',(status,id));log(c,id,'Decisão',f'Pedido {status.lower()}');return jsonify(item=item(c,id))
@app.patch('/api/requests/<int:id>/priority')
@require('product')
def priority(id):
 value=payload().get('priority')
 if value not in PRIORITIES:return error('Prioridade inválida')
 with conn() as c:
  r=item(c,id)
  if not r:return error('Pedido inexistente',404)
  if r['status']!='Aprovado':return error('Apenas pedidos aprovados podem ser priorizados',409)
  c.execute('UPDATE requests SET priority=? WHERE id=?',(value,id));log(c,id,'Prioridade',f'Prioridade alterada para {value}');return jsonify(item=item(c,id))
@app.post('/api/roadmap/<int:id>')
@require('product')
def roadmap_add(id):
 with conn() as c:
  r=item(c,id)
  if not r:return error('Pedido inexistente',404)
  if r['status']!='Aprovado':return error('Apenas pedidos aprovados podem entrar no roadmap',409)
  if r['roadmap_order'] is not None:return error('Já existe no roadmap',409)
  n=c.execute('SELECT COALESCE(MAX(roadmap_order),0)+1 FROM requests').fetchone()[0]
  c.execute('UPDATE requests SET roadmap_order=? WHERE id=?',(n,id));log(c,id,'Roadmap','Adicionado ao roadmap');return jsonify(item=item(c,id))
@app.delete('/api/roadmap/<int:id>')
@require('product')
def roadmap_remove(id):
 with conn() as c:
  r=item(c,id)
  if not r:return error('Pedido inexistente',404)
  if r['roadmap_order'] is None:return error('Não está no roadmap',409)
  c.execute('UPDATE requests SET roadmap_order=NULL WHERE id=?',(id,));log(c,id,'Roadmap','Removido do roadmap; pedido preservado');return jsonify(ok=True)
@app.patch('/api/roadmap/order')
@require('product')
def reorder():
 ids=payload().get('ids',[])
 if not isinstance(ids,list) or len(ids)!=len(set(map(str,ids))):return error('Ordem inválida')
 with conn() as c:
  current=[r[0] for r in c.execute('SELECT id FROM requests WHERE roadmap_order IS NOT NULL')]
  if set(ids)!=set(current):return error('A ordem deve incluir todas as funcionalidades do roadmap')
  for n,id in enumerate(ids,1):c.execute('UPDATE requests SET roadmap_order=? WHERE id=?',(n,id))
  return jsonify(ok=True)
@app.get('/api/roadmap')
@require()
def roadmap():
 with conn() as c:return jsonify(items=request_items(c,'SELECT id FROM requests WHERE roadmap_order IS NOT NULL ORDER BY roadmap_order'))
@app.patch('/api/requests/<int:id>/planning')
@require('product','project')
def planning(id):
 d=payload();deadline=d.get('deadline');team=d.get('team');responsible=d.get('responsible')
 if deadline is not None and deadline!='':
  try:datetime.strptime(deadline,'%Y-%m-%d')
  except ValueError:return error('Data inválida')
 with conn() as c:
  r=item(c,id)
  if not r:return error('Pedido inexistente',404)
  if r['roadmap_order'] is None:return error('Funcionalidade fora do roadmap',409)
  for field,value in [('deadline',deadline),('team',team),('responsible',responsible)]:
   if value is not None:c.execute(f'UPDATE requests SET {field}=? WHERE id=?',(value or None if field=='deadline' else value,id))
  log(c,id,'Planeamento','Planeamento atualizado');return jsonify(item=item(c,id))
@app.patch('/api/requests/<int:id>/development')
@require('dev')
def development(id):
 state=payload().get('status')
 with conn() as c:
  r=item(c,id)
  if not r:return error('Pedido inexistente',404)
  if r['roadmap_order'] is None:return error('Funcionalidade não atribuída ao roadmap',409)
  if (r['dev_status'],state) not in [('Por iniciar','Em desenvolvimento'),('Em desenvolvimento','Concluído')]:return error('Transição de estado inválida',409)
  c.execute('UPDATE requests SET dev_status=? WHERE id=?',(state,id));log(c,id,'Estado',f'Estado alterado para {state}');return jsonify(item=item(c,id))
@app.post('/api/requests/<int:id>/updates')
@require('dev')
def updates(id):
 d=payload();kind=d.get('kind');description=str(d.get('description','')).strip()
 if kind not in ('Atualização','Dificuldade'):return error('Tipo inválido')
 if not description:return error('Descrição obrigatória')
 if len(description)>3000:return error('Descrição demasiado longa')
 with conn() as c:
  r=item(c,id)
  if not r:return error('Pedido inexistente',404)
  if r['roadmap_order'] is None:return error('Funcionalidade fora do roadmap',409)
  log(c,id,kind,description);return jsonify(ok=True),201
@app.get('/api/reports')
@require('project')
def reports():
 with conn() as c:
  req={s:c.execute('SELECT COUNT(*) FROM requests WHERE status=?',(s,)).fetchone()[0] for s in REQUEST_STATES}
  dev={s:c.execute('SELECT COUNT(*) FROM requests WHERE roadmap_order IS NOT NULL AND dev_status=?',(s,)).fetchone()[0] for s in DEVELOPMENT_STATES}
  return jsonify(requests=req,development=dev)
@app.get('/')
def index():return send_from_directory(app.static_folder,'index.html') if os.path.exists(os.path.join(app.static_folder,'index.html')) else jsonify(message='Execute npm run build e abra novamente.')
@app.get('/<path:path>')
def static_files(path):
 if path.startswith('api/'):return error('Rota inexistente',404)
 if os.path.isfile(os.path.join(app.static_folder,path)):return send_from_directory(app.static_folder,path)
 return index()
if __name__=='__main__':app.run(port=int(os.environ.get('PORT',5000)),debug=os.environ.get('FLASK_DEBUG')=='1')
