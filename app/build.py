#!/usr/bin/env python3
"""Arma la versión app de Trabado (Firebase + PWA) a partir del juego del artefacto.
Uso: python3 build.py  ->  escribe docs/index.html"""
import pathlib, re
HERE = pathlib.Path(__file__).parent
src = (HERE.parent / 'juego' / 'index.html').read_text()
s = src

def R(a, b, cnt=1):
    global s
    n = s.count(a)
    assert n == cnt, (a[:80], n)
    s = s.replace(a, b)

# ---------- cabecera: PWA ----------
R('<link rel="artifact-thumbnail" href="thumb.png">',
  '<link rel="manifest" href="manifest.webmanifest">\n'
  '<link rel="icon" href="icons/icon-192.png">\n'
  '<link rel="apple-touch-icon" href="icons/icon-180.png">\n'
  '<meta name="description" content="Trabado, el juego de cartas de la familia. Jugá contra bots o online con tu familia.">\n'
  '<meta property="og:image" content="thumb.png">')

# ---------- textos que hablaban de Claude ----------
R("""if(onlineState==='off'){b.innerHTML='<div class="warn">El modo online funciona cuando abrís esta página en claude.ai con tu cuenta. Tus familiares tienen que tener su propia cuenta de Claude y estar invitados a la página como <b>Editores</b> desde el botón Compartir.</div>';return;}""",
  """if(onlineState==='off'){b.innerHTML='<div class="warn">No hay conexión a internet. Podés jugar contra la computadora igual.</div><button class="gh" id="bRetry">Reintentar</button>';return;}
  if(onlineState==='login'){b.innerHTML=(INAPP?'<div class="warn">Estás dentro de WhatsApp u otra app, y ahí Google no deja iniciar sesión. Tocá los tres puntos ⋮ de arriba y elegí <b>Abrir en Chrome</b> (o en el navegador).</div>':'')+'<p>Entrá para jugar con tu familia, chatear y sumar puntos en el ranking.</p><button class="go" id="bLogin">Entrar con Google</button><button class="gh" id="bAnon">Entrar sin cuenta, solo con mi nombre</button><p style="font-size:13px;margin:0;color:#d8e3f2">Sin cuenta, tus puntos quedan guardados en este celular. Si borrás la app o cambiás de celular, empezás de cero.</p><div id="oerr"></div>';return;}""")
R("oerr('No se pudo crear la partida. Revisá que estés invitado como Editor.')", "oerr('No se pudo crear la partida. Revisá tu conexión.')")
R("oerr('No se pudo entrar. Revisá que estés invitado como Editor.')", "oerr('No se pudo entrar. Revisá tu conexión.')")
# la función "Enviar mi partida a Claude" no aplica en la app
R("${db&&REC.length?(sent?", "${false?(sent?")

# cuenta conectada al pie del panel online
R("""  <div id="oerr"></div>`;
}""", """  <div id="oerr"></div>
  <p class="acct">Conectado como ${esc(AUTHN||'tu cuenta de Google')} · <button class="lnk" id="bLogout">Cerrar sesión</button></p>`;
}""")
R("[hidden]{display:none!important}",
  "[hidden]{display:none!important}\n.acct{margin:0;font-size:13px;color:#d8e3f2}\n.lnk{background:none;border:0;color:#fff;text-decoration:underline;padding:0;min-height:0;font:inherit;cursor:pointer}")

# ---------- backend: Firebase en lugar de claude.use ----------
start = s.index('async function initOnline(){')
end = s.index('document.addEventListener(\'click\',async e=>{', start)
s = s[:start] + r"""const FB={apiKey:"AIzaSyDz45qStrWCEOOsX8Zg1DgPgt2jOuiHDRY",authDomain:"trabado-c1d37.firebaseapp.com",projectId:"trabado-c1d37",storageBucket:"trabado-c1d37.firebasestorage.app",messagingSenderId:"982482889653",appId:"1:982482889653:web:e540ace0fbd83dfc6007fc"};
let AUTHN='',fbAuth=null;
const INAPP=/; wv\)|FBAN|FBAV|Instagram|WhatsApp|Line\//.test(navigator.userAgent);
const loadJs=u=>new Promise((ok,ko)=>{const e=document.createElement('script');e.src=u;e.onload=ok;e.onerror=ko;document.head.appendChild(e);});
/* Firestore no guarda listas dentro de listas: el estado de la partida viaja como texto JSON */
const ENC=o=>{if(!o)return o;const r={...o};for(const k of['state','jugadas'])if(r[k]&&typeof r[k]==='object')r[k]=JSON.stringify(r[k]);return r;};
const DEC=d=>{if(d)for(const k of['state','jugadas'])if(typeof d[k]==='string'){try{d[k]=JSON.parse(d[k]);}catch(e){}}return d;};
const wDoc=s=>({id:s.id,exists:s.exists,data:()=>DEC(s.data())});
const wQs=s=>({docs:s.docs.map(wDoc)});
const wRef=r=>({get:()=>r.get().then(wDoc),set:o=>r.set(ENC(o)),update:o=>r.update(ENC(o)),delete:()=>r.delete(),onSnapshot:(cb,er)=>r.onSnapshot(s=>cb(wDoc(s)),er)});
const wQ=q=>({where:(...a)=>wQ(q.where(...a)),orderBy:(...a)=>wQ(q.orderBy(...a)),limit:n=>wQ(q.limit(n)),get:()=>q.get().then(wQs),onSnapshot:(cb,er)=>q.onSnapshot(s=>cb(wQs(s)),er),add:o=>q.add(ENC(o))});
const wDb=f=>({doc:p=>wRef(f.doc(p)),collection:p=>wQ(f.collection(p))});
async function initOnline(){
  try{
    if(!window.firebase){await loadJs('lib/firebase-app-compat.js');await loadJs('lib/firebase-auth-compat.js');await loadJs('lib/firebase-firestore-compat.js');}
    if(!firebase.apps.length)firebase.initializeApp(FB);
    const fs=firebase.firestore();try{fs.settings({ignoreUndefinedProperties:true,merge:true});}catch(e){}
    db=wDb(fs);fbAuth=firebase.auth();
    fbAuth.getRedirectResult().catch(e=>{if(e&&e.code)setTimeout(()=>oerr(`No se pudo entrar con Google (${e.code.replace('auth/','')}). Probá "Entrar sin cuenta".`),300);});
    fbAuth.onAuthStateChanged(u=>{
      if(lobbyUn){lobbyUn();lobbyUn=null;}
      if(!u){myId=null;AUTHN='';onlineState='login';$('bRank').hidden=true;renderOnline();renderChat();return;}
      myId=u.uid;AUTHN=u.isAnonymous?'sin cuenta (este celular)':(u.displayName||u.email||'');
      if(!cfg.nick&&u.displayName){cfg.nick=u.displayName.split(' ')[0].slice(0,16);saveCfg();}
      onlineState='on';renderOnline();$('bRank').hidden=false;chatRoom=null;setChatRoom();
      lobbyUn=db.collection('games').where('status','in',['lobby','play']).onSnapshot(s=>{LOBBY=s.docs.map(d=>({id:d.id,...d.data()})).sort((a,b)=>(b.created||0)-(a.created||0));if(!MODE&&!CODE)renderOnline();},()=>{});
    });
  }catch(e){onlineState='off';renderOnline();}
}
function login(){
  const p=new firebase.auth.GoogleAuthProvider();p.setCustomParameters({prompt:'select_account'});
  oerr('Abriendo Google…');
  fbAuth.signInWithPopup(p).then(()=>{}).catch(e=>{const c=(e&&e.code||'error').replace('auth/','');
    if(/popup-blocked|operation-not-supported/.test(c))return fbAuth.signInWithRedirect(p);
    if(/popup-closed|cancelled-popup/.test(c))return oerr('Se cerró la ventana de Google antes de terminar. Probá de nuevo, o entrá sin cuenta.');
    oerr(`No se pudo entrar con Google (${c}). Probá "Entrar sin cuenta" o mandale este mensaje a Lucas.`);});
}
function anon(){oerr('Entrando…');fbAuth.signInAnonymously().catch(e=>oerr(`No se pudo entrar (${(e&&e.code||'error').replace('auth/','')}). Revisá tu conexión.`));}
async function logout(){goMenu();if(chatUn){chatUn();chatUn=null;}chatRoom=null;CHAT=[];chatOpen=false;renderChat();await fbAuth.signOut();}
document.addEventListener('click',e=>{const id=e.target.id;
  if(id==='bLogin')login();else if(id==='bAnon')anon();else if(id==='bLogout')logout();else if(id==='bRetry'){onlineState='wait';renderOnline();initOnline();}});
""" + s[end:]

# ---------- ranking anterior (versión Claude), fijo ----------
import json, html
from collections import defaultdict
RA = json.loads((HERE / 'ranking_anterior.json').read_text())
J = RA['jugadores']; T = defaultdict(lambda: [0, 0])
for fecha, gan, js in RA['partidas']:
    for u in js: T[u][1] += 1
    if gan in J: T[gan][0] += 1
bots = sum(1 for p in RA['partidas'] if p[1].startswith('bot:'))
rows = sorted(T.items(), key=lambda kv: (-kv[1][0], -kv[1][0] / kv[1][1], -kv[1][1]))
tb = ''.join(f'<tr><td>{i+1}</td><td>{html.escape(J[u])}</td><td>{g}</td><td>{n}</td><td>{round(g*100/n)}%</td></tr>' for i, (u, (g, n)) in enumerate(rows))
OLD = (f'<details class="old"><summary>Ranking anterior (versión en Claude)</summary>'
       f'<p style="color:var(--mut);font-size:14px">{html.escape(RA["nota"])} Ganaron los bots {bots} veces.</p>'
       f'<table class="rk"><thead><tr><th>#</th><th>Jugador</th><th>Puntos</th><th>Jugadas</th><th>% ganadas</th></tr></thead><tbody>{tb}</tbody></table></details>')
R("async function openRank(){", "async function openRank(){await openRank0();$('rankB').insertAdjacentHTML('beforeend',OLDRANK);}\nconst OLDRANK=" + json.dumps(OLD) + ";\nasync function openRank0(){")
R("[hidden]{display:none!important}\n.acct", "[hidden]{display:none!important}\n.old{margin-top:18px;border-top:1px solid var(--line);padding-top:10px}\n.old summary{cursor:pointer;font-weight:700;font-size:17px;min-height:44px;display:flex;align-items:center}\n.acct")

# ---------- service worker (funciona sin internet contra la computadora) ----------
R("initOnline();\n\n}", """initOnline();
if('serviceWorker' in navigator&&location.protocol==='https:')navigator.serviceWorker.register('sw.js').catch(()=>{});

}""")

out = HERE.parent / 'docs'
out.mkdir(exist_ok=True)
(out / 'index.html').write_text(s)
print('ok', len(s))
