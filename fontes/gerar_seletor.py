# Gera kit/Seletor_BSPA_5_0.html (bilíngue PT/EN) a partir do regras.json.
# Uso: python fontes/gerar_seletor.py kit fontes/seletor-4x.html
# Do seletor antigo só aproveita as fontes embutidas (linhas 6 e 7), para a página funcionar sem internet.
import json, sys
from pathlib import Path

KIT = Path(sys.argv[1])
html = Path(sys.argv[2]).read_text(encoding="utf-8").split("\n")
fontes = html[5] + "\n" + html[6]
assert fontes.startswith("@font-face{font-family:heading") and "font-family:body" in html[6]
data = json.loads((KIT / "regras.json").read_text(encoding="utf-8"))

cab = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; font-src data:; img-src data:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'">
<title>Metodologia BSPA · Seletor</title>
<style>"""

css = r"""
:root{color-scheme:dark;--bg:#08121F;--deep:#050C16;--panel:#0C1A2B;--field:#0A1626;--line:#1D3249;--line2:#2A4561;
--text:#EAF2FA;--sub:#93A9BF;--cyan:#29D7FF;--cyan2:#8BEBFF;--lead:#F2A65A;--codex:#5FD3B0;--agy:#A98BFF;--oc:#4FA3FF;--help:#9DB3C6}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 body,system-ui,sans-serif;
 background-image:radial-gradient(1200px 520px at 85% -10%,#0F2A44 0,transparent 70%)}
button,select,input,textarea{font:inherit;color:inherit}
header,main,footer{width:min(1220px,92%);margin:0 auto}
header{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:22px 0 8px}
.brand{display:flex;align-items:center;gap:12px;font:700 21px heading,sans-serif;letter-spacing:-.02em}
.brand small{display:block;font:500 12.5px body,sans-serif;color:var(--sub);letter-spacing:0}
.lang{display:inline-flex;border:1px solid var(--line2);border-radius:999px;padding:3px;background:var(--deep)}
.lang button{border:0;background:transparent;border-radius:999px;padding:6px 14px;min-height:0;font-size:13px;color:var(--sub);cursor:pointer}
.lang button[aria-pressed=true]{background:var(--cyan);color:#04202B;font-weight:700}
.intro{padding:34px 0 26px;max-width:760px}
h1,h2,legend,.title{font-family:heading,system-ui,sans-serif;font-weight:700;margin:0}
h1{font-size:clamp(30px,4.2vw,48px);line-height:1.06;letter-spacing:-.035em}
.intro p{color:var(--sub);font-size:16.5px;margin:14px 0 0;max-width:62ch}
.grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.04fr);gap:clamp(26px,4vw,56px);align-items:start}
#mainForm{min-width:0}
.step{position:relative;padding:0 0 22px 46px;margin:0}
.step::before{content:attr(data-n);position:absolute;left:0;top:0;width:30px;height:30px;border-radius:50%;border:1px solid var(--line2);
 display:grid;place-items:center;font:700 13px heading,sans-serif;color:var(--cyan);background:var(--deep)}
.step::after{content:"";position:absolute;left:15px;top:34px;bottom:4px;width:1px;background:var(--line)}
.step:last-child::after{display:none}
fieldset{border:0;margin:0;padding:0;min-width:0}
.title,legend{display:block;font-size:16.5px;margin:3px 0 10px;padding:0}
.title small,legend small{font:13px body,sans-serif;color:var(--sub);margin-left:6px}
.spread{display:flex;align-items:center;justify-content:space-between;gap:10px}
select,textarea{display:block;width:100%;border-radius:12px;background:var(--field);border:1px solid var(--line2);padding:12px 14px;outline:none}
select{font-size:15.5px;font-weight:600;cursor:pointer}
textarea{resize:vertical;line-height:1.55}#idea{height:96px}
.note{font-size:13px;line-height:1.45;color:var(--sub);margin:8px 0 0}
.choice{display:flex;gap:8px;flex-wrap:wrap}
.choice input{position:absolute;opacity:0;width:1px;height:1px;pointer-events:none}
.choice span{display:inline-flex;align-items:center;min-height:40px;padding:9px 15px;border:1px solid var(--line2);border-radius:10px;
 background:var(--field);cursor:pointer;font-size:14px;color:#D5E3F0;transition:border-color .15s,background .15s}
.choice span:hover{border-color:var(--cyan)}
.choice input:checked+span{background:#0E3346;border-color:var(--cyan);color:var(--cyan2)}
.choice input:disabled+span{opacity:.35;cursor:not-allowed;border-style:dashed}
#topics span{min-height:32px;border-radius:999px;font-size:13px;padding:6px 13px}
.sugg{margin-top:14px;padding:14px 16px;border:1px solid #23506A;border-radius:14px;background:linear-gradient(120deg,#0C2638,#0A1828);
 display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.sugg .k{font-size:12.5px;color:var(--cyan)}.sugg b{display:block;font:700 18px heading,sans-serif;margin-top:2px}.sugg p{margin:3px 0 0;font-size:13px;color:var(--sub)}
button{display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:9px 16px;border-radius:10px;
 border:1px solid var(--line2);background:var(--field);cursor:pointer;font-size:14px}
button:hover{border-color:var(--cyan)}
.small{min-height:34px;padding:6px 12px;font-size:13px}
.link{border:0;background:none;color:var(--cyan);padding:4px 0;min-height:0;font-size:13px}
.link:hover{text-decoration:underline}
#route{font-size:13px;color:#F5C98F;min-height:0;margin:8px 0 0}
:focus-visible,input:focus-visible+span{outline:2px solid var(--cyan2);outline-offset:3px}
.panel{position:sticky;top:16px;min-width:0;background:var(--panel);border:1px solid var(--line);border-radius:20px;overflow:hidden}
.ptop{padding:22px 24px 0}
.ptop .code{font:600 13px body,sans-serif;color:var(--cyan)}
.ptop h2{font-size:22px;letter-spacing:-.02em;margin-top:4px}
.ptop p{color:var(--sub);font-size:14px;margin:6px 0 0}
.stage{margin:16px 0 0;padding:18px;background:radial-gradient(#173350 1px,transparent 1.5px) 0 0/18px 18px,var(--deep);border-block:1px solid var(--line)}
.robots{display:flex;flex-wrap:wrap;justify-content:center;gap:12px;align-items:stretch;min-height:96px}
.pod{display:flex;gap:10px;align-items:flex-end;padding:12px 14px 10px;border:1px solid;border-radius:14px;background:#0A1B2Dd9}
.robot{display:flex;flex-direction:column;align-items:center;gap:2px;font-size:11.5px;color:var(--sub);text-align:center;max-width:92px}
.robot svg{image-rendering:pixelated;display:block;filter:drop-shadow(0 4px 0 #04101C)}
.robot b{font-weight:700;color:var(--text);font-size:12.5px;margin-top:3px}
.team{display:contents}
.meta{display:grid;grid-template-columns:1.1fr 1fr 1fr 1fr;border-bottom:1px solid var(--line)}
.meta div{padding:13px 16px}.meta div+div{border-left:1px solid var(--line)}
.meta b{display:block;font:700 22px heading,sans-serif;color:var(--cyan2)}
.meta span{font-size:12px;color:var(--sub);line-height:1.35;display:block}
.bar{display:flex;gap:4px;height:6px;margin-top:7px}.bar i{flex:1;border-radius:3px;background:#1B3048}.bar i.on{background:var(--lead)}.bar i.sub{background:var(--help)}
.out{padding:18px 24px 22px}
#out{height:300px;font:13.5px/1.6 body,sans-serif;background:var(--deep);border-color:var(--line);color:#D8E6F2}
.buttons{display:flex;gap:10px;margin-top:12px}.buttons button{flex:1;min-height:46px}
button.primary{background:var(--cyan);border-color:var(--cyan);color:#04202B;font-weight:700}
button.primary:hover{background:var(--cyan2)}
#notices{min-height:18px;font-size:13px;color:var(--cyan2);margin-top:8px}
.rules{padding:0 24px 22px}.rules p{margin:0 0 6px;font:700 14px heading,sans-serif}
.rules ul{margin:0;padding-left:18px}.rules li{font-size:13px;color:var(--sub);margin:3px 0}
.rules .note{margin-top:12px}
footer{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--sub);padding:22px 0 30px;border-top:1px solid var(--line);margin-top:40px}
@media(max-width:900px){.grid{grid-template-columns:minmax(0,1fr)}.panel{position:static}.meta{grid-template-columns:1fr 1fr}.meta div:nth-child(3){border-left:0}
 .meta div:nth-child(n+3){border-top:1px solid var(--line)}header{flex-wrap:wrap}.intro{padding:20px 0 18px}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
"""

corpo = r"""</style></head>
<body>
<header><div class="brand"><svg viewBox="0 0 40 36" width="34" height="31" aria-hidden="true"><path fill="#29D7FF" d="M2 10L20 2L38 10L20 18Z"/><path fill="none" stroke="#F2A65A" stroke-width="3" d="M2 17L20 25L38 17"/><path stroke="#A98BFF" fill="none" stroke-width="3" d="M2 24L20 32L38 24"/></svg>
<div><span data-t="brand"></span><small data-t="brandSub"></small></div></div>
<div class="lang" role="group" aria-label="Idioma / Language"><button type="button" id="lpt" aria-pressed="false">PT</button><button type="button" id="len" aria-pressed="false">EN</button></div></header>
<main><div class="intro"><h1 data-t="h1"></h1><p data-t="lead"></p></div>
<div class="grid">
<form id="mainForm">
<div class="step" data-n="1"><div class="spread"><label class="title" for="project" data-t="project"></label><button type="reset" class="link" data-t="reset"></button></div>
<select id="project"></select><p id="pdesc" class="note"></p>
<fieldset style="margin-top:14px"><legend data-t="size"></legend><div class="choice" id="sizes"></div></fieldset>
<div class="sugg"><div><span class="k" data-t="suggested"></span><b id="sugg"></b><p id="why"></p></div><button type="button" class="small" id="useSugg" data-t="useSugg"></button></div></div>
<div class="step" data-n="2"><label class="title" for="method"><span data-t="method"></span><small data-t="methodHint"></small></label>
<select id="method"></select><p id="desc" class="note"></p></div>
<div class="step" data-n="3"><fieldset><legend data-t="category"></legend><div class="choice" id="cats"></div><p id="catinfo" class="note"></p><p id="route" role="status"></p></fieldset></div>
<div class="step" data-n="4"><fieldset><legend data-t="intent"></legend><div class="choice" id="outputs"></div></fieldset>
<label for="idea" class="title" style="margin-top:16px"><span data-t="idea"></span><small data-t="optional"></small></label><textarea id="idea" maxlength="16000"></textarea></div>
<div class="step" data-n="5"><div class="spread"><span class="title" data-t="topics"></span><button type="button" class="link" id="suggest" data-t="suggest"></button></div>
<div class="choice" id="topics"></div><p class="note" id="topichelp"></p></div>
</form>
<aside class="panel" aria-live="polite"><div class="ptop"><span class="code" id="profile"></span><h2 id="sTitle"></h2><p id="layout"></p></div>
<div class="stage"><div class="robots" id="robots"></div></div>
<div class="meta"><div><b id="limit"></b><span id="ceiling"></span><div class="bar" id="count" aria-hidden="true"></div></div>
<div><b id="sub"></b><span data-t="ctxTask"></span></div><div><b id="coord"></b><span data-t="ctxCoord"></span></div><div><b id="global"></b><span data-t="ctxGlobal"></span></div></div>
<div class="out"><div class="spread" style="margin-bottom:8px"><label class="title" for="out" style="margin:0" data-t="outTitle"></label><span class="note" id="words" style="margin:0"></span></div>
<textarea spellcheck="false" id="out" readonly></textarea>
<div class="buttons"><button class="primary" id="copy" data-t="copy"></button><button id="save" data-t="save"></button></div><div id="notices" role="status"></div></div>
<div class="rules"><p data-t="always"></p><ul><li data-t="r1"></li><li data-t="r2"></li><li data-t="r3"></li><li data-t="r4"></li></ul><p class="note" data-t="disclaimer"></p></div></aside>
</div></main>
<footer><span data-t="foot1"></span><span data-t="foot2"></span></footer>
<script>
'use strict';
const config=__CONFIG__;
const T={
pt:{brand:'Metodologia BSPA',brandSub:'Seletor local, funciona sem internet',title:'Metodologia BSPA · Seletor',
 h1:'O que você vai construir?',lead:'Escolha o tipo de projeto. O seletor indica a metodologia e a equipe; você escolhe a categoria e leva a instrução pronta para o agente.',
 project:'Tipo de projeto',reset:'Restaurar opções',size:'Tamanho',suggested:'Indicada para este projeto',useSugg:'Usar a indicada',
 method:'Metodologia',methodHint:'qualquer uma serve para qualquer projeto',category:'Categoria',intent:'O que o agente deve fazer?',
 idea:'Descreva o projeto',optional:'opcional',ideaPh:'Se deixar em branco, o agente pergunta antes de começar.',
 topics:'Assuntos e plugins',suggest:'Sugerir pela descrição',topicHelp:'Os assuntos do tipo de projeto já vêm marcados. A Claude escolhe e instala os plugins de cada assunto.',
 ctxTask:'palavras no retorno da tarefa',ctxCoord:'na coordenação de cada equipe',ctxGlobal:'no registro global',
 outTitle:'Instrução para enviar',copy:'Copiar instrução',save:'Baixar .md',always:'Valem sempre',
 r1:'Líder: Claude com Opus. Fable de reserva: entra com o alerta do Opus (até 2 vezes sem pedir).',r2:'A Claude decide os plugins de todas as equipes.',
 r3:'Autônomo não pergunta nada; chaves de API só no fim.',r4:'Revisão final do Opus antes de qualquer entrega.',
 disclaimer:'O seletor só prepara o texto. A execução, a conexão das IAs, as permissões e o modelo dependem do ambiente onde você colar a instrução.',
 foot1:'Metodologia BSPA · 12 metodologias · 4 categorias · 40 tipos de projeto',foot2:'Nada sai desta página: os dados ficam aqui até você copiar ou baixar.',
 onlyPrompt:'Só o prompt',run:'Gerar e executar',examples:'Exemplos: ',becomes:(a,c,b)=>a+' com '+c+' vira '+b+' (padrão BSPA). ',
 teams56:'05 e 06 são equipes autônomas. Para equipe com aprovação do plano, use 07 a 12 com Guiado.',profile:'Perfil ',
 variable:'Variável',asNeeded:'conforme a necessidade',oneAgent:'agente principal',maxAgents:'agentes no máximo',words:' palavras',
 leader:'líder',executor:'executor',helper:'Ajudante',subOf:'subagente de ',specialist:'especialista',and:' e ',
 leadsTeams:(n,o,eco)=>'Claude lidera '+(n===2?'duas':'três')+' equipes: a dele'+o.map((x,j)=>(j===o.length-1?' e a do ':', a do ')+x).join('')+'. Até '+(eco?'um subagente':'dois subagentes')+' por coordenador.',
 leadsDirect:o=>'Claude lidera '+o+' diretamente, sem subagentes.',
 copied:'Instrução copiada.',selected:'Texto selecionado. Use Ctrl+C para copiar.',saved:'Instrução pronta para download.',restored:'Opções iniciais restauradas.',
 applied:'Metodologia indicada aplicada.',needText:'Escreva uma descrição para receber sugestões, ou marque os assuntos à mão.',
 added:'Assuntos adicionados pela descrição. Ajuste se quiser.',none:'Nenhum assunto novo encontrado. As marcações continuam.',
 p:{head:'Metodologia BSPA',project:(n,s,sg)=>'Projeto: '+n+' ('+s+'). Metodologia indicada para este tipo e tamanho: '+sg+'.',
  hRequest:'## Pedido',userAsk:'Pedido do usuário:',ask:'Comece perguntando somente “O que você quer criar e o que gostaria de receber no final?” e aguarde a resposta.',
  build:'Use as escolhas já informadas. Gere um único prompt completo com objetivo, limites, ações, testes e resultado esperado.',
  runIt:'Depois, aplique esse prompt conforme a categoria escolhida.',onlyIt:'Entregue apenas o prompt e encerre. Não execute tarefas do projeto.',
  hMethod:'## Como trabalhar',cat:(n,pol)=>'Categoria '+n+': '+pol,eco:'Reduza o paralelismo antes de reduzir a cobertura de testes.',
  hTeam:'## Equipe',team:(ias)=>'Equipe desta execução: '+ias.join(' + ')+', com o Claude como líder.',only:(f)=>' Trabalhe só com essas IAs'+(f.length?'; não chame '+f.join(' nem '):'')+'.',
  cap:(t)=>' Teto global de '+t+' agentes ativos.',subs:' Cada coordenador cuida só da sua equipe. Conte o Claude uma vez. Subagentes não delegam.',
  helpers:'Ajudantes: abra cada equipe com --ajudantes N; cada IA usa a própria ferramenta de subagentes (Codex: spawn_agent; Antigravity: invoke_subagent; OpenCode: subagent) e cada ajudante aparece no escritório.',
  prove:(id,s)=>'Antes de distribuir, prove a equipe com python bspa.py conectar --metodo '+id+' --provar'+(s?' --subagentes':'')+' (usa pouca cota).',
  hLead:'## Liderança',hPlug:'## Plugins e assuntos',topics:'Assuntos deste projeto:',keys:k=>'Chaves típicas deste tipo de projeto (pedir só no fim): '+k+'.',
  hRec:'## Registros',solo:{A:'Decida os detalhes técnicos e corrija falhas dentro do escopo, sem consultas.',AE:'Use scripts locais, filtre saídas, evite reler o que já foi lido e preserve os testes obrigatórios.'},hReview:'## Revisão final do Opus',
  rec:(lv,g)=>'Metas de resumo em palavras: '+lv+'registro global '+g+'. Um responsável por área de escrita. Filtre os logs antes de enviá-los ao modelo. Ao retomar, confronte o CHECKPOINT com o estado atual.',
  lvSub:(a,b)=>'subagente '+a+', equipe '+b+', ',lvSpec:a=>'especialista '+a+', ',lvDirect:a=>'retorno direto '+a+', '}},
en:{brand:'BSPA Methodology',brandSub:'Local selector, works offline',title:'BSPA Methodology · Selector',
 h1:'What are you going to build?',lead:'Pick the project type. The selector suggests the methodology and the team; you choose the category and take the ready instruction to your agent.',
 project:'Project type',reset:'Reset options',size:'Size',suggested:'Suggested for this project',useSugg:'Use the suggestion',
 method:'Methodology',methodHint:'any of them works for any project',category:'Category',intent:'What should the agent do?',
 idea:'Describe the project',optional:'optional',ideaPh:'Leave it blank and the agent will ask before starting.',
 topics:'Subjects and plugins',suggest:'Suggest from the description',topicHelp:'The subjects of the project type come checked. Claude picks and installs the plugins for each subject.',
 ctxTask:'words in each task return',ctxCoord:'in each team coordination',ctxGlobal:'in the global record',
 outTitle:'Instruction to send',copy:'Copy instruction',save:'Download .md',always:'Always on',
 r1:'Leader: Claude with Opus. Fable on reserve: comes in on an Opus alert (up to 2 times without asking).',r2:'Claude decides the plugins for every team.',
 r3:'Autonomous asks nothing; API keys only at the end.',r4:'Final review by Opus before any delivery.',
 disclaimer:'The selector only prepares text. Execution, AI connections, permissions and the model depend on the environment where you paste the instruction.',
 foot1:'BSPA Methodology · 12 methodologies · 4 categories · 40 project types',foot2:'Nothing leaves this page: your data stays here until you copy or download it.',
 onlyPrompt:'Only the prompt',run:'Generate and run',examples:'Examples: ',becomes:(a,c,b)=>a+' with '+c+' becomes '+b+' (BSPA default). ',
 teams56:'05 and 06 are autonomous teams. For a team with plan approval, use 07 to 12 with Guided.',profile:'Profile ',
 variable:'Varies',asNeeded:'as needed',oneAgent:'main agent',maxAgents:'agents at most',words:' words',
 leader:'leader',executor:'executor',helper:'Helper',subOf:'subagent of ',specialist:'specialist',and:' and ',
 leadsTeams:(n,o,eco)=>'Claude leads '+(n===2?'two':'three')+' teams: its own'+o.map((x,j)=>(j===o.length-1?' and ':', ')+x+"'s").join('')+'. Up to '+(eco?'one subagent':'two subagents')+' per coordinator.',
 leadsDirect:o=>'Claude leads '+o+' directly, without subagents.',
 copied:'Instruction copied.',selected:'Text selected. Press Ctrl+C to copy.',saved:'Instruction ready to download.',restored:'Initial options restored.',
 applied:'Suggested methodology applied.',needText:'Write a description to get suggestions, or check the subjects by hand.',
 added:'Subjects added from the description. Adjust if you like.',none:'No new subject found. Your choices stay as they are.',
 p:{head:'BSPA Methodology',project:(n,s,sg)=>'Project: '+n+' ('+s+'). Suggested methodology for this type and size: '+sg+'.',
  hRequest:'## Request',userAsk:'User request:',ask:'Start by asking only “What do you want to build, and what would you like to receive at the end?” and wait for the answer.',
  build:'Use the choices already given. Generate one complete prompt with goal, limits, actions, tests and expected result.',
  runIt:'Then apply that prompt according to the chosen category.',onlyIt:'Deliver only the prompt and stop. Do not carry out project tasks.',
  hMethod:'## How to work',cat:(n,pol)=>'Category '+n+': '+pol,eco:'Reduce parallelism before reducing test coverage.',
  hTeam:'## Team',team:(ias)=>'Team for this run: '+ias.join(' + ')+', with Claude as leader.',only:(f)=>' Work only with these AIs'+(f.length?'; do not call '+f.join(' or '):'')+'.',
  cap:(t)=>' Global cap of '+t+' active agents.',subs:' Each coordinator handles only its own team. Count Claude once. Subagents do not delegate.',
  helpers:'Helpers: open each team with --ajudantes N; each AI uses its own subagent tool (Codex: spawn_agent; Antigravity: invoke_subagent; OpenCode: subagent) and each helper shows up in the office.',
  prove:(id,s)=>'Before handing out work, prove the team with python bspa.py conectar --metodo '+id+' --provar'+(s?' --subagentes':'')+' (uses little quota).',
  hLead:'## Leadership',hPlug:'## Plugins and subjects',topics:'Subjects of this project:',keys:k=>'Typical keys for this project type (ask only at the end): '+k+'.',
  hRec:'## Records',solo:{A:'Decide the technical details and fix failures within scope, without asking.',AE:'Use local scripts, filter output, avoid rereading what was already read and keep the required tests.'},hReview:'## Final review by Opus',
  rec:(lv,g)=>'Summary targets in words: '+lv+'global record '+g+'. One owner per writing area. Filter logs before sending them to the model. When resuming, compare the CHECKPOINT with the current state.',
  lvSub:(a,b)=>'subagent '+a+', team '+b+', ',lvSpec:a=>'specialist '+a+', ',lvDirect:a=>'direct return '+a+', '}}};
const $=id=>document.getElementById(id);
const form=$('mainForm');
const get=key=>new FormData(form).get(key);
const SIZE={pequeno:0,medio:1,grande:2};
let L='pt';
try{const q=new URLSearchParams(location.search).get('lang');L=q==='en'||q==='pt'?q:(localStorage.getItem('bspa-lang')||((navigator.language||'pt').toLowerCase().startsWith('pt')?'pt':'en'))}catch(e){}
if(L!=='en')L='pt';
const C=()=>L==='en'?Object.assign({},config,config.en):config;
const t=()=>T[L];
const spans={};
config.projects.forEach((p,j)=>{let e=document.createElement('option');e.value=p[0];e.defaultSelected=j===2;$('project').add(e)});
config.methods.forEach((m,j)=>{let e=document.createElement('option');e.value=String(j+1).padStart(2,'0');$('method').add(e)});
function item(place,name,code,selected=false,check=false){
 const n=document.createElement('label'),i=document.createElement('input'),s=document.createElement('span');
 i.type=check?'checkbox':'radio';i.name=name;i.value=code;i.defaultChecked=selected;n.append(i,s);$(place).append(n);spans[place+':'+code]=s;return i;
}
Object.keys(config.sizes).forEach(k=>item('sizes','size',k,k==='medio'));
const catInputs={};Object.keys(config.categories).forEach(k=>catInputs[k]=item('cats','cat',k,k==='A'));
item('outputs','intent','prompt',true);item('outputs','intent','run');
config.topics.forEach(x=>item('topics','topic',x[0],false,true));
function labels(){
 const c=C(),d=t();document.documentElement.lang=L==='en'?'en':'pt-BR';document.title=d.title;
 document.querySelectorAll('[data-t]').forEach(e=>{e.textContent=d[e.dataset.t]});
 $('idea').placeholder=d.ideaPh;$('topichelp').textContent=d.topicHelp;
 [...$('project').options].forEach((o,j)=>o.textContent=c.projects[j][1]);
 [...$('method').options].forEach((o,j)=>o.textContent=o.value+'  ·  '+c.methods[j].name+'  ·  '+c.methods[j].short);
 Object.entries(c.sizes).forEach(([k,v])=>spans['sizes:'+k].textContent=v);
 Object.entries(c.categories).forEach(([k,v])=>spans['cats:'+k].textContent=v.name);
 spans['outputs:prompt'].textContent=d.onlyPrompt;spans['outputs:run'].textContent=d.run;
 c.topics.forEach(x=>spans['topics:'+x[0]].textContent=x[1]);
 $('lpt').setAttribute('aria-pressed',L==='pt');$('len').setAttribute('aria-pressed',L==='en');
}
const tags=()=>new FormData(form).getAll('topic');
const proj=()=>C().projects.find(p=>p[0]===$('project').value);
function suggested(){return proj()[3][SIZE[get('size')||'medio']]}
function markTopics(){const want=proj()[5];document.querySelectorAll('#topics input').forEach(i=>{i.checked=want.includes(i.value)})}
function teto(k,cat){const m=config.methods[k-1],eco=cat==='GE'||cat==='AE';if(m.ias){const n=m.ias.length;return m.subs?n*(1+(eco?1:2)):n}return k===6?3:(k===5?null:1)}
const COR={Claude:'#F2A65A',Codex:'#5FD3B0',Antigravity:'#A98BFF',OpenCode:'#4FA3FF',Ajudante:'#9DB3C6'};
function robo(nome,papel,peq,rot){
 const c=COR[nome]||COR.Ajudante,s=peq?30:44,h=Math.round(s*1.27);
 const ant=nome==='Claude'?'<rect x="9" y="0" width="4" height="4" fill="#FFDE79"/><rect x="10" y="4" width="2" height="3" fill="#2a2f3a"/>':
  nome==='OpenCode'?'<rect x="5" y="1" width="3" height="2" fill="#9FE3FF"/><rect x="14" y="1" width="3" height="2" fill="#9FE3FF"/><rect x="6" y="3" width="1" height="4" fill="#2a2f3a"/><rect x="15" y="3" width="1" height="4" fill="#2a2f3a"/>':
  nome==='Antigravity'?'<rect x="9" y="1" width="4" height="2" fill="'+c+'"/>':'<rect x="10" y="3" width="2" height="4" fill="#2a2f3a"/><rect x="9" y="2" width="4" height="2" fill="'+c+'"/>';
 const visor=nome==='Codex'?'<rect x="5" y="9" width="12" height="1" fill="#102335"/>':'';
 return '<div class="robot" title="'+(rot||nome)+' · '+papel+'"><svg width="'+s+'" height="'+h+'" viewBox="0 0 22 28" aria-hidden="true">'+ant+
  '<rect x="3" y="7" width="16" height="12" rx="2" fill="#2a2f3a"/><rect x="4" y="8" width="14" height="10" rx="1" fill="'+c+'"/>'+visor+
  '<rect x="6" y="11" width="10" height="5" fill="#102335"/><rect x="8" y="12" width="2" height="3" fill="#60F5FF"/><rect x="12" y="12" width="2" height="3" fill="#60F5FF"/>'+
  '<rect x="7" y="20" width="8" height="6" fill="#2a2f3a"/><rect x="8" y="20" width="6" height="5" fill="'+c+'"/><rect x="10" y="22" width="2" height="1" fill="#60F5FF"/></svg>'+
  '<b>'+(rot||nome)+'</b><span>'+papel+'</span></div>';
}
let methodTouched=false,lastPick='';
function render(){
 const c=C(),d=t(),P=d.p,p=proj(),sg=suggested(),sm=c.methods[Number(sg)-1];
 $('pdesc').textContent=d.examples+p[2]+'.';$('sugg').textContent=sg+' · '+sm.name;$('why').textContent=p[4];
 if(!methodTouched)$('method').value=sg;
 const pick=$('method').value,route=config.route[pick];
 if(pick!==lastPick){lastPick=pick;const dc=(config.default_cat||{})[pick];if(dc&&catInputs[dc])catInputs[dc].checked=true}
 Object.entries(catInputs).forEach(([k,i])=>{i.disabled=!(k in route);if(i.disabled&&i.checked){catInputs.A.checked=true}});
 const cat=get('cat'),id=route[cat],k=Number(id),m=c.methods[k-1],eco=cat==='GE'||cat==='AE'||k===6,cn=c.categories[cat].name;
 $('desc').textContent=c.methods[Number(pick)-1].desc;
 $('catinfo').textContent=c.categories[cat].policy;
 $('route').textContent=(id!==pick?d.becomes(pick,cn,id):'')+((pick==='05'||pick==='06')?d.teams56:'');
 const top=teto(k,cat),ias=m.ias,multi=!!ias,code=id+((multi||(eco&&k!==6))?'-'+cat:'');
 $('profile').textContent=d.profile+code;$('sTitle').textContent=m.name+' · '+cn;
 const ecoCat=cat==='GE'||cat==='AE',outras=multi?ias.slice(1):[],fora=['Codex','Antigravity','OpenCode'].filter(x=>multi&&!ias.includes(x));
 const nomes=a=>a.length>1?a.slice(0,-1).join(', ')+d.and+a[a.length-1]:a.join('');
 const family=multi?(m.subs?d.leadsTeams(ias.length,outras,ecoCat):d.leadsDirect(nomes(outras))):m.desc;
 const pod=(cor,a)=>'<div class="pod" style="border-color:'+cor+'55">'+a.join('')+'</div>';
 let rb=[];
 if(multi&&m.subs){ias.forEach((x,j)=>{let a=[robo(x,j?d.executor:d.leader)];for(let q=0;q<(ecoCat?1:2);q++)a.push(robo('Ajudante',d.subOf+x,true,d.helper));rb.push(pod(COR[x],a))})}
 else if(multi){rb.push(pod(COR.Claude,ias.map((x,j)=>robo(x,j?d.executor:d.leader))))}
 else{let a=[robo('Claude',d.leader)];if(k===5||k===6)for(let q=0;q<2;q++)a.push(robo('Ajudante',d.specialist,true,d.helper));rb.push(pod(COR.Claude,a))}
 $('robots').innerHTML=rb.join('');
 $('layout').textContent=family;$('limit').textContent=top===null?d.variable:String(top);
 $('ceiling').textContent=top===null?d.asNeeded:(top===1?d.oneAgent:d.maxAgents);
 $('count').replaceChildren();$('count').style.display=top===null?'none':'flex';for(let j=0;j<9;j++){let e=document.createElement('i');e.className=(j<top?(j<(multi?ias.length:Math.min(top,3))?'on':'sub'):'');$('count').append(e)}
 const sc=config.scale[eco?'economico':'padrao'];$('sub').textContent=k<5?'—':sc[0];$('coord').textContent=multi&&m.subs?sc[1]:'—';$('global').textContent=sc[2];
 const idea=$('idea').value.trim(),want=get('intent')==='run';
 const o=['# '+P.head+' | '+code+' | '+m.name+' | '+cn,P.project(p[1],c.sizes[get('size')],sg)];
 o.push(P.hRequest+'\n'+(idea?P.userAsk+'\n'+idea:P.ask)+'\n\n'+P.build+' '+(want?P.runIt:P.onlyIt));
 const corpo=x=>{x=x.replace(/^[^:]{1,40}:\s*/,'');return x.charAt(0).toUpperCase()+x.slice(1)};
 let w=[m.prompt,P.cat(cn,(k<5&&P.solo[cat])||c.categories[cat].policy)];if(cat==='A'||cat==='AE')w.push(c.autonomy);if(eco)w.push(P.eco);
 o.push(P.hMethod+'\n'+w.join('\n\n'));
 if(multi){let e=[P.team(ias)+P.only(fora)+' '+family+P.cap(top)+(m.subs?P.subs:''),P.prove(id,m.subs),c.multi_rule];
  if(m.subs)e.push(P.helpers);if(ias.includes('OpenCode'))e.push(c.opencode_rule);o.push(P.hTeam+'\n'+e.join('\n\n'))}
 o.push(P.hLead+'\n'+corpo(c.leader));
 const subset=c.topics.filter(x=>tags().includes(x[0]));
 const plug=corpo(c.plugins_rule).split(/(?<=\.) /).filter(x=>multi||!/MCP/.test(x)).join(' ');
 o.push(P.hPlug+'\n'+plug+(subset.length?'\n\n'+P.topics+'\n'+subset.map(x=>'- '+x[1]+': '+x[3].replace(/^[^:]{1,30}:\s*/,'')).join('\n'):'')+'\n\n'+P.keys(p[6]));
 o.push(P.hRec+'\n'+P.rec(multi&&m.subs?P.lvSub(sc[0],sc[1]):k===5||k===6?P.lvSpec(sc[0]):multi?P.lvDirect(sc[0]):'',sc[2]));
 o.push(P.hReview+'\n'+corpo(c.final_review));
 $('out').value=o.join('\n\n');$('words').textContent=$('out').value.trim().split(/\s+/).length+d.words;$('out').scrollTop=0;$('notices').textContent='';
}
function setLang(x){L=x;try{localStorage.setItem('bspa-lang',x)}catch(e){}labels();render()}
$('lpt').onclick=()=>setLang('pt');$('len').onclick=()=>setLang('en');
$('project').addEventListener('change',()=>{methodTouched=false;markTopics();render()});
form.addEventListener('change',e=>{if(e.target.name==='size'){methodTouched=false}if(e.target.id==='method'){methodTouched=true}render()});
form.addEventListener('input',e=>{if(e.target.id==='idea')render()});
form.addEventListener('submit',e=>e.preventDefault());
form.addEventListener('reset',()=>setTimeout(()=>{methodTouched=false;markTopics();render();$('topichelp').textContent=t().restored},0));
$('useSugg').onclick=()=>{methodTouched=false;render();$('notices').textContent=t().applied};
$('suggest').onclick=()=>{
 const s=$('idea').value.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'');
 if(!s.trim()){$('topichelp').textContent=t().needText;return}
 const a=[...document.querySelectorAll('#topics input')],before=tags().length;
 C().topics.forEach((x,i)=>{if(new RegExp('(?:^|[^a-z0-9])(?:'+x[2]+')','i').test(s))a[i].checked=true});
 $('topichelp').textContent=tags().length>before?t().added:t().none;render();
};
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText($('out').value);$('notices').textContent=t().copied}catch(e){$('out').select();$('notices').textContent=document.execCommand('copy')?t().copied:t().selected}};
$('save').onclick=()=>{const a=document.createElement('a'),u=URL.createObjectURL(new Blob([$('out').value],{type:'text/markdown;charset=utf-8'}));a.href=u;a.download='BSPA-'+$('profile').textContent.split(' ').pop()+(L==='en'?'.en':'')+'.md';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),2000);$('notices').textContent=t().saved};
labels();markTopics();render();
</script></body></html>
"""

cfg = {k: data[k] for k in ("categories", "route", "default_cat", "scale", "methods", "projects", "sizes", "topics",
                            "autonomy", "leader", "final_review", "plugins_rule", "opencode_rule", "multi_rule", "en")}
saida = cab + "\n" + fontes + "\n" + css + corpo.replace("__CONFIG__", json.dumps(cfg, ensure_ascii=False))
assert "Fable'" not in saida and "Família" not in saida and "família" not in saida
(KIT / "Seletor_BSPA_5_0.html").write_text(saida, encoding="utf-8")
print("ok", len(saida))
