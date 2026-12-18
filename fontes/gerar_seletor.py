# Gera Seletor_BSPA_5_0.html a partir do seletor antigo (mantém fontes e estilo) e do regras.json 5.0.
import json, sys
from pathlib import Path

KIT = Path(sys.argv[1])
html = Path(sys.argv[2]).read_text(encoding="utf-8").split("\n")
fontes = html[5] + "\n" + html[6]
css_antigo = "\n".join(html[7:35])  # linhas 8 a 35 do arquivo antigo (estilo)
data = json.loads((KIT / "regras.json").read_text(encoding="utf-8"))

css_novo = r"""
.sugg{margin-top:12px;padding:12px 14px;border:1px solid #2c4a44;border-radius:11px;background:#0a1714;display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.sugg b{color:var(--mint);font:700 17px heading,sans-serif}.sugg p{margin:3px 0 0;font-size:13px}
.choice input:disabled+span{opacity:.38;cursor:not-allowed;border-style:dashed}
#route{margin-top:8px;font-size:13px;color:#f1c68c;min-height:18px}
.rules{margin-top:14px;padding-top:12px;border-top:1px solid var(--line)}.rules li{font-size:13px;color:var(--sub);margin:4px 0}
.rules ul{margin:6px 0 0;padding-left:18px}
.robots{display:flex;flex-wrap:wrap;gap:10px 14px;align-items:flex-end;margin:14px 0 4px;min-height:58px}
.robot{display:flex;flex-direction:column;align-items:center;gap:3px;font-size:11px;color:var(--sub)}
.robot svg{image-rendering:pixelated;display:block}.robot b{font-weight:600;color:#dfe9e8}
"""

corpo = r"""</style></head>
<body>
<header><div class="brand"><svg viewBox="0 0 40 36" width="32" height="31" aria-hidden="true"><path fill="#59efc5" d="M2 10L20 2L38 10L20 18Z"/><path fill="none" stroke="#46ddb4" stroke-width="3" d="M2 17L20 25L38 17"/><path stroke="#258e79" fill="none" stroke-width="3" d="M2 24L20 32L38 24"/></svg>BSPA <span>5.0</span></div><div class="tag">Seletor local <span> / sem conexão</span></div></header>
<main><div class="intro"><h1>O que você vai construir?</h1><p>Escolha o tipo de projeto. O seletor indica a metodologia, você escolhe a categoria e leva a instrução pronta para o agente.</p></div>
<div class="grid">
<form id="mainForm">
<div class="spread"><label class="title" for="project">Tipo de projeto</label><button type="reset" class="silent">Restaurar opções</button></div>
<select id="project"></select><p id="pdesc" class="note"></p>
<fieldset style="margin-top:12px"><legend>Tamanho</legend><div class="choice" id="sizes"></div></fieldset>
<div class="sugg"><div><span class="tag">Indicada</span><br><b id="sugg"></b><p id="why"></p></div><button type="button" class="small" id="useSugg">Usar a indicada</button></div>
<div class="section"><label class="title" for="method">Metodologia <small>qualquer uma serve para qualquer projeto</small></label>
<select id="method"></select><p id="desc" class="note"></p></div>
<div class="section"><fieldset><legend>Categoria</legend><div class="choice" id="cats"></div><p id="catinfo" class="note"></p><p id="route" role="status"></p></fieldset></div>
<div class="section"><fieldset><legend>O que o agente deve fazer?</legend><div class="choice" id="outputs"></div></fieldset></div>
<div class="section"><label for="idea" class="title">Descreva o projeto <small>Opcional</small></label><textarea id="idea" maxlength="16000" placeholder="Se deixar em branco, o agente fará essa pergunta antes de preparar o prompt."></textarea></div>
<div class="section"><div class="spread"><span class="title">Assuntos e plugins</span><button type="button" class="silent" id="suggest">Sugerir pela descrição</button></div>
<div class="choice" id="topics"></div><p class="note" id="topichelp">Os assuntos do tipo de projeto já vêm marcados. A Claude escolhe e instala os plugins de cada assunto.</p></div>
</form>
<aside class="panel"><div class="righttitle"><div class="spread"><span class="tag" id="profile"></span><span class="mini">Claude · Opus</span></div>
<h2 style="margin-top:10px" id="sTitle"></h2><p id="layout"></p>
<div class="robots" id="robots" aria-label="Equipe de robôs desta escolha"></div></div>
<div class="numbers"><strong id="limit"></strong><span id="ceiling">participantes no máximo</span></div>
<div class="bar" id="count" aria-hidden="true"></div>
<div class="tag">Resumo por escala <span>/ palavras</span></div>
<div id="context"><div><b id="sub"></b><span>Retorno da tarefa</span></div><div><b id="coord"></b><span>Coordenação local</span></div><div><b id="global"></b><span>Registro global</span></div></div>
<div class="spread" id="outlabel"><label class="title" for="out" style="margin:0">Instrução para enviar</label><span class="mini" id="words"></span></div>
<textarea spellcheck="false" id="out" readonly></textarea>
<div class="buttons"><button class="primary" id="copy">Copiar instrução</button><button id="save">Baixar .md</button></div><div id="notices" role="status"></div>
<div class="rules"><span class="tag">Valem sempre</span><ul>
<li>Líder: Claude com Opus. Fable só com pedido de permissão.</li>
<li>A Claude decide os plugins de todas as equipes.</li>
<li>Autônomo não pergunta nada; chaves de API só no fim.</li>
<li>Revisão final do Opus antes de qualquer entrega.</li></ul></div>
<p class="note">O seletor só prepara texto. A execução, a conexão dos agentes, as permissões e o modelo efetivo dependem do ambiente de destino.</p></aside>
</div></main>
<footer><span>Metodologia BSPA 5.0 · Doze metodologias · Quatro categorias · Quarenta tipos de projeto</span><span>Os dados ficam nesta página até você copiar ou baixar a instrução.</span></footer>
<script>
'use strict';
const config=__CONFIG__;
const $=id=>document.getElementById(id);
const form=$('mainForm');
const get=key=>new FormData(form).get(key);
const SIZE={pequeno:0,medio:1,grande:2};
config.projects.forEach((p,j)=>{let e=document.createElement('option');e.value=p[0];e.textContent=p[1];e.defaultSelected=j===2;$('project').add(e)});
config.methods.forEach((m,j)=>{let e=document.createElement('option');e.value=String(j+1).padStart(2,'0');e.textContent=e.value+'  ·  '+m.name+'  ·  '+m.short;$('method').add(e)});
function item(place,name,code,label,selected=false,check=false){
 const n=document.createElement('label'),i=document.createElement('input'),t=document.createElement('span');
 i.type=check?'checkbox':'radio';i.name=name;i.value=code;i.defaultChecked=selected;t.textContent=label;n.append(i,t);$(place).append(n);return i;
}
Object.entries(config.sizes).forEach(([k,v])=>item('sizes','size',k,v,k==='medio'));
const catInputs={};Object.entries(config.categories).forEach(([k,v])=>catInputs[k]=item('cats','cat',k,v.name,k==='A'));
item('outputs','intent','prompt','Só o prompt',true);item('outputs','intent','run','Gerar e executar');
config.topics.forEach(t=>item('topics','topic',t[0],t[1],false,true));
const tags=()=>new FormData(form).getAll('topic');
const proj=()=>config.projects.find(p=>p[0]===$('project').value);
function suggested(){return proj()[3][SIZE[get('size')||'medio']]}
function markTopics(){const want=proj()[5];document.querySelectorAll('#topics input').forEach(i=>{i.checked=want.includes(i.value)})}
function teto(k,cat){const m=config.methods[k-1],eco=cat==='GE'||cat==='AE';if(m.ias){const n=m.ias.length;return m.subs?n*(1+(eco?1:2)):n}return k===6?3:(k===5?null:1)}
const COR={Claude:'#F2A65A',Codex:'#5FD3B0',Antigravity:'#A98BFF',OpenCode:'#4FA3FF',Ajudante:'#9DB3C6'};
function robo(nome,papel,peq){
 const c=COR[nome]||COR.Ajudante,s=peq?30:40,h=Math.round(s*1.25);
 const ant=nome==='Claude'?'<rect x="9" y="0" width="4" height="4" fill="#FFDE79"/><rect x="10" y="4" width="2" height="3" fill="#2a2f3a"/>':
  nome==='OpenCode'?'<rect x="5" y="1" width="3" height="2" fill="#9FE3FF"/><rect x="14" y="1" width="3" height="2" fill="#9FE3FF"/><rect x="6" y="3" width="1" height="4" fill="#2a2f3a"/><rect x="15" y="3" width="1" height="4" fill="#2a2f3a"/>':
  nome==='Antigravity'?'<rect x="9" y="1" width="4" height="2" fill="'+c+'"/>':'<rect x="10" y="3" width="2" height="4" fill="#2a2f3a"/><rect x="9" y="2" width="4" height="2" fill="'+c+'"/>';
 const visor=nome==='Codex'?'<rect x="5" y="9" width="12" height="1" fill="#102335"/>':'';
 return '<div class="robot" title="'+nome+' · '+papel+'"><svg width="'+s+'" height="'+h+'" viewBox="0 0 22 28" aria-hidden="true">'+ant+
  '<rect x="3" y="7" width="16" height="12" rx="2" fill="#2a2f3a"/><rect x="4" y="8" width="14" height="10" rx="1" fill="'+c+'"/>'+visor+
  '<rect x="6" y="11" width="10" height="5" fill="#102335"/><rect x="8" y="12" width="2" height="3" fill="#60F5FF"/><rect x="12" y="12" width="2" height="3" fill="#60F5FF"/>'+
  '<rect x="7" y="20" width="8" height="6" fill="#2a2f3a"/><rect x="8" y="20" width="6" height="5" fill="'+c+'"/><rect x="10" y="22" width="2" height="1" fill="#60F5FF"/></svg>'+
  '<b>'+nome+'</b><span>'+papel+'</span></div>';
}
let methodTouched=false,lastPick='';
function render(){
 const p=proj(),sg=suggested(),sm=config.methods[Number(sg)-1];
 $('pdesc').textContent='Exemplos: '+p[2]+'.';$('sugg').textContent=sg+' · '+sm.name;$('why').textContent=p[4];
 if(!methodTouched)$('method').value=sg;
 const pick=$('method').value,route=config.route[pick];
 if(pick!==lastPick){lastPick=pick;const dc=(config.default_cat||{})[pick];if(dc&&catInputs[dc])catInputs[dc].checked=true}
 Object.entries(catInputs).forEach(([k,i])=>{i.disabled=!(k in route);if(i.disabled&&i.checked){catInputs.A.checked=true}});
 const cat=get('cat'),id=route[cat],k=Number(id),m=config.methods[k-1],eco=cat==='GE'||cat==='AE'||k===6;
 $('desc').textContent=config.methods[Number(pick)-1].desc;
 $('catinfo').textContent=config.categories[cat].policy;
 $('route').textContent=(id!==pick?pick+' com '+config.categories[cat].name+' vira '+id+' (padrão BSPA). ':'')+((pick==='05'||pick==='06')?'05 e 06 são equipes autônomas. Para equipe com aprovação do plano, use 07 ou 08 com Guiado.':'');
 const top=teto(k,cat),ias=m.ias,multi=!!ias,code=id+((multi||(eco&&k!==6))?'-'+cat:'');
 $('profile').textContent='Perfil '+code;$('sTitle').textContent=m.name+' · '+config.categories[cat].name;
 const ecoCat=cat==='GE'||cat==='AE',outras=multi?ias.slice(1):[],fora=['Codex','Antigravity','OpenCode'].filter(x=>multi&&!ias.includes(x));
 const nomes=a=>a.length>1?a.slice(0,-1).join(', ')+' e '+a[a.length-1]:a.join('');
 const family=multi?(m.subs?'Claude lidera '+(ias.length===2?'duas':'três')+' equipes: a dele'+outras.map(x=>', a do '+x).join('')+'. Até '+(ecoCat?'um subagente':'dois subagentes')+' por coordenador.':'Claude lidera '+nomes(outras)+' diretamente, sem subagentes.'):m.desc;
 let rb=[];
 if(multi){ias.forEach((x,j)=>{rb.push(robo(x,j?'executor':'líder'));if(m.subs)for(let q=0;q<(ecoCat?1:2);q++)rb.push(robo('Ajudante','subagente de '+x,true))})}
 else{rb.push(robo('Claude','líder'));if(k===5||k===6)for(let q=0;q<2;q++)rb.push(robo('Ajudante','especialista',true))}
 $('robots').innerHTML=rb.join('');
 $('layout').textContent=family;$('limit').textContent=top===null?'Variável':String(top);
 $('ceiling').textContent=top===null?'conforme a necessidade':(top===1?'agente principal':'participantes no máximo');
 $('count').replaceChildren();$('count').style.display=top===null?'none':'flex';for(let j=0;j<9;j++){let e=document.createElement('i');e.className=(j<top?(j<(multi?ias.length:3)?'on':'sub'):'');$('count').append(e)}
 const sc=config.scale[eco?'economico':'padrao'];$('sub').textContent=k<5?'—':sc[0];$('coord').textContent=multi&&m.subs?sc[1]:'—';$('global').textContent=sc[2];
 const idea=$('idea').value.trim(),want=get('intent')==='run';
 let o=['# Metodologia BSPA 5.0 | '+code+' | '+m.name+' | '+config.categories[cat].name,'Projeto: '+p[1]+' ('+config.sizes[get('size')]+'). Metodologia indicada para este projeto: '+sg+'.'];
 o.push(idea?'Pedido do usuário\n'+idea:'Comece perguntando somente “O que você quer criar e o que gostaria de receber no final?” e aguarde a resposta.');
 o.push('Use as escolhas já informadas. Gere um único prompt completo com objetivo, limites, ações, testes e resultado esperado. '+(want?'Depois, aplique esse prompt conforme a categoria escolhida.':'Entregue apenas o prompt e encerre. Não execute tarefas do projeto.'));
 o.push(m.prompt);
 o.push('Categoria '+config.categories[cat].name+'. '+config.categories[cat].policy);
 if(cat==='A'||cat==='AE')o.push(config.autonomy);
 if(multi)o.push('Equipe desta execução: '+ias.join(' + ')+', com o Claude como líder. Trabalhe só com essas IAs'+(fora.length?'; não chame '+fora.join(' nem '):'')+'. '+family+' Teto global de '+top+' agentes ativos. '+(m.subs?'Cada coordenador cuida só da sua equipe. Conte o Claude uma vez. Subagentes não delegam. ':'')+'Antes de distribuir, confira a conexão com python bspa.py conectar --metodo '+id+'.');
 if(multi)o.push(config.multi_rule);
 if(multi&&ias.includes('OpenCode'))o.push(config.opencode_rule);
 if(eco)o.push('Reduza o paralelismo antes de reduzir a cobertura de testes.');
 o.push(config.leader);
 o.push(config.plugins_rule);
 const subset=config.topics.filter(t=>tags().includes(t[0]));
 if(subset.length)o.push('Assuntos deste projeto\n'+subset.map(t=>'- '+t[1]+': '+t[3]).join('\n'));
 o.push('Chaves típicas deste tipo de projeto (pedir só no fim): '+p[6]+'.');
 o.push('Metas de resumo em palavras: '+(multi&&m.subs?'subagente '+sc[0]+', equipe '+sc[1]+', ':k===5||k===6?'especialista '+sc[0]+', ':multi?'retorno direto '+sc[0]+', ':'')+'registro global '+sc[2]+'. Um responsável por área de escrita. Filtre os logs antes de enviá-los ao modelo. Ao retomar, confronte o CHECKPOINT com o estado atual.');
 o.push(config.final_review);
 $('out').value=o.join('\n\n');$('words').textContent=$('out').value.trim().split(/\s+/).length+' palavras';$('out').scrollTop=0;$('notices').textContent='';
}
$('project').addEventListener('change',()=>{methodTouched=false;markTopics();render()});
form.addEventListener('change',e=>{if(e.target.name==='size'){methodTouched=false}if(e.target.id==='method'){methodTouched=true}render()});
form.addEventListener('input',e=>{if(e.target.id==='idea')render()});
form.addEventListener('submit',e=>e.preventDefault());
form.addEventListener('reset',()=>setTimeout(()=>{methodTouched=false;markTopics();render();$('topichelp').textContent='Opções iniciais restauradas.'},0));
$('useSugg').onclick=()=>{methodTouched=false;render();$('notices').textContent='Metodologia indicada aplicada.'};
$('suggest').onclick=()=>{
 const s=$('idea').value.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'');
 if(!s.trim()){$('topichelp').textContent='Escreva uma descrição para obter sugestões ou marque as opções manualmente.';return}
 const a=[...document.querySelectorAll('#topics input')],before=tags().length;
 config.topics.forEach((t,i)=>{if(new RegExp('(?:^|[^a-z0-9])(?:'+t[2]+')','i').test(s))a[i].checked=true});
 $('topichelp').textContent=tags().length>before?'Assuntos adicionados pela descrição. Ajuste se necessário.':'Nenhum assunto novo encontrado. As marcações foram mantidas.';render();
};
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText($('out').value);$('notices').textContent='Instrução copiada.'}catch(e){$('out').select();$('notices').textContent=document.execCommand('copy')?'Instrução copiada.':'Texto selecionado. Use Ctrl+C para copiar.'}};
$('save').onclick=()=>{const a=document.createElement('a'),u=URL.createObjectURL(new Blob([$('out').value],{type:'text/markdown;charset=utf-8'}));a.href=u;a.download='BSPA-'+$('profile').textContent.slice(7)+'.md';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),2000);$('notices').textContent='Instrução preparada para download.'};
markTopics();render();
</script></body></html>
"""

cfg = {k: data[k] for k in ("categories", "route", "default_cat", "scale", "methods", "projects", "sizes", "topics",
                            "autonomy", "leader", "final_review", "plugins_rule", "opencode_rule", "multi_rule")}
cab = "\n".join(html[0:5]).replace("Metodologia BSPA 4.0 · Seletor de metodologias", "Metodologia BSPA 5.0 · Seletor de metodologias")
saida = cab + "\n" + fontes + "\n" + css_antigo + css_novo + corpo.replace("__CONFIG__", json.dumps(cfg, ensure_ascii=False))
assert "Fable'" not in saida
(KIT / "Seletor_BSPA_5_0.html").write_text(saida, encoding="utf-8")
print("ok", len(saida))
