'use strict';
// The interview sends decimal strings to Python. All tax and money totals are server-side.
let question='freelance', screen='questions', saving=false;
const names={sources:'About your income',freelance:'Freelance work',business:'Shop, business or vehicles',salary:'Salary or pension',india:'Indian investments',sales:'Property & fund sales',foreign:'Foreign investments',assets:'Foreign holdings',interest:'Bank interest',crypto:'Crypto',trading:'Intraday & F&O',property:'Rent & home loan',other:'Family pension, gifts & winnings',payments:'Taxes already paid',deductions:'Old-regime deductions',losses:'Losses from earlier years',finish:'Final checks'};
// A return that has not been saved. It is kept only in this page, like an example, until there is a passphrase.
const DRAFT='draft',isDraft=()=>state.data?.profile.id===DRAFT,isTemp=id=>isSample(id)||id===DRAFT;
const legacySave=save;
save=async function(data=state.data){if(!isDraft())return legacySave(data);adopt(await json('/api/preview',{method:'POST',body:JSON.stringify(data)}));render();};
const legacyAdopt=adopt;
// The calculation names its open points in accountants' words. People get them in plain ones, and one job is one line.
const plainTodo=[[/^Confirm that all income.*/,'Tick that all your income and tax payments are here.'],[/^Finish reconciliation.*/,'Tick that you checked the amounts against your papers.'],
 [/^Confirm residency.*/,'Say where you lived.'],[/^Answer the remaining questions in: /,'Finish the questions in: '],[/^Confirm whether filing is mandatory.*/,'Say whether you have to file a return. It decides the late fee.']];
function plainTodos(list){
 const out=(list||[]).map(x=>plainTodo.reduce((t,[from,to])=>t.replace(from,to),x)),ticks=out.filter(x=>x.startsWith('Tick that '));
 if(ticks.length<2)return out;
 const rest=out.filter(x=>!x.startsWith('Tick that '));return [...rest,'Do the final checks: tick that everything is here and that you checked it.'];
}
adopt=function(payload){legacyAdopt(payload);if(state.result)state.result.actions=plainTodos(state.result.actions||state.result.blockers);state.guide=payload.guide;if(!state.guide.steps.includes(question))question=state.guide.steps[0];};
const localGuideSources={
 fa:'https://www.incometax.gov.in/iec/foportal/nudge/nudge-schedule-fa',
 al:'https://www.incometax.gov.in/iec/foportal/sites/default/files/2026-06/CBDT_e-filing_ITR-3_Validation%20Rules_V1.0_AY%2026-27.pdf',
 attachments:'https://incometaxindia.gov.in/Tutorials/5-filing%20of%20return%20of%20income.pdf',
 credit:'https://www.incometaxindia.gov.in/w/double-taxation-relief'
};
// Years under the Income-tax Act, 2025 use new section and form numbers. The server sends the official
// old-to-new table; every text on screen passes through it once, just after it is added to the page.
let lawTerms=null,lawPattern=null;
function lawText(text){
 const terms=state.guide?.period?.terms;if(!terms)return text;
 if(!lawPattern){lawTerms=new Map(terms.map(t=>[t.old,t.new]));lawPattern=new RegExp('(?<![A-Za-z0-9“-])(?:'+terms.map(t=>t.old.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|')+')(?![A-Za-z0-9]|\\(\\d|-[A-Z])','g');}
 return text.replace(lawPattern,(old,at)=>{
  if(/(?:Schedule |old |1961 Act: )$/.test(text.slice(Math.max(0,at-10),at)))return old;
  const now=lawTerms.get(old);return text[at+old.length]===')'&&now.endsWith(')')&&now.includes(' (old ')?now.slice(0,-1).replace(' (old ',', old '):now;
 });
}
new MutationObserver(changes=>{
 if(!state.guide?.period?.terms)return;
 for(const c of changes)for(const node of c.addedNodes){
  if(node.nodeType!==Node.TEXT_NODE&&node.nodeType!==Node.ELEMENT_NODE)continue;
  const walk=document.createTreeWalker(node,NodeFilter.SHOW_TEXT);let t=node.nodeType===Node.TEXT_NODE?node:walk.nextNode();
  for(;t;t=walk.nextNode()){if(t.parentElement?.closest('textarea,script,style,.trace-ref,.law-changes'))continue;const now=lawText(t.nodeValue);if(now!==t.nodeValue)t.nodeValue=now;}
 }
}).observe(document.body,{childList:true,subtree:true});
function yearNote(){
 if(!yr().provisional)return '';
 const m=state.result?.rules||{},waiting=m.waiting_for;
 return `<div class="gentle-note provisional-year"><strong>${esc(yr().fy_label)} is the first year under the Income-tax Act, 2025.</strong> ${waiting?`The tax rules here are confirmed against the new Act. Figures stay a draft until ${esc(waiting)}.`:'The rules for this year are not all confirmed yet, so treat the figures as estimates.'} Section and form numbers are the new ones, with the old ones beside them.${yearChanges()}</div>`;
}
function yearChanges(){const c=yr().changes;return c?.length?`<details class="quiet-details law-changes"><summary>What changed this year (${c.length})</summary><ul>${c.map(x=>`<li><strong>${esc(x.title)}.</strong> ${esc(x.text)} <small>${esc(x.law)}</small></li>`).join('')}</ul><p class="field-note"><strong>What stayed the same:</strong> ${esc(yr().unchanged)}</p></details>`:'';}
function helpButton(key,label){return `<button type="button" class="help-button" data-guide="help" data-key="${key}" aria-label="Where do I find ${esc(label)}?">Where do I find this?</button>`;}
function answer(name,label,options,value,help=''){
 const unsure=([k,v])=>['unknown','unconfirmed','UNCONFIRMED'].includes(k)&&/^(I’m not sure|I need|Not yet|Not decided)/.test(v);
 const open=options.find(unsure);if(open&&value===open[0]&&state.data.guide.answers[name]===undefined)value=null;
 const note=help?`<p class="field-note" id="note-${name}">${help}</p>`:'';
 if(options.length>4)return `<div class="question-field"><label for="answer-${name}">${label}</label><select id="answer-${name}" name="answer-${name}" ${help?`aria-describedby="note-${name}"`:''}>${value===null?'<option value="" selected>Choose one</option>':''}${options.map(([k,v])=>`<option value="${k}" ${value===k?'selected':''}>${v}</option>`).join('')}</select>${note}</div>`;
 // Every option is visible, with "I'm not sure" last. The group keeps the id, so a change event reads the same as a select's.
 const list=[...options.filter(o=>!unsure(o)),...options.filter(unsure)],short=list.every(([,v,more])=>v.length<16&&!more);
 return `<fieldset class="question-field" id="answer-${name}" ${open?`data-open="${open[0]}"`:''} ${help?`aria-describedby="note-${name}"`:''}><legend>${label}</legend><div class="choices ${short?'short':''}">${list.map(o=>`<label class="choice ${unsure(o)?'unsure':''}"><input type="radio" name="answer-${name}" value="${o[0]}" ${value===o[0]?'checked':''}><span>${o[1]}${o[2]?`<small>${o[2]}</small>`:''}</span></label>`).join('')}</div>${note}<p class="box-message" role="alert" hidden></p></fieldset>`;
}
function moneyInput(value){const parts=String(value).split('.');parts[0]=parts[0].replace(/(\d)(?=(\d{2})*\d{3}$)/g,'$1,');return parts.join('.');}
// Display only: the server reads the amount again with the same rules (engine/amounts.py).
function uiAmount(raw){
 const text=String(raw??'').trim();if(!text)return NaN;let total=0;
 for(const part of text.replace(/^\+\s*/,'').split('+')){const times=part.trim().match(/^(.+?)\s*[x×*]\s*(\d{1,3})$/i),v=oneAmount(times?times[1]:part);if(!isFinite(v))return NaN;total+=v*(times?Number(times[2]):1);}
 return Math.round(total*100)/100;
}
// What is sent to the engine: the number this page understood. Adding a zero to 12,00,000 makes 12,00,0000, which the engine refuses.
const AMOUNT_LIMIT=99999999999999;      // the same as in engine/amounts.py
function plainAmount(raw){const v=uiAmount(raw);return isFinite(v)&&Math.abs(v)<=AMOUNT_LIMIT?String(v):String(raw??'').trim();}
function oneAmount(raw){let s=String(raw??'').trim().replace(/[−–—]/g,'-');if(!s)return NaN;let neg=false;if(/^\(.*\)$/.test(s)){neg=true;s=s.slice(1,-1).trim();}s=s.replace(/^(₹|rs\.?|inr)\s*/i,'');if(s.startsWith('-')){neg=!neg;s=s.slice(1).trim();}s=s.replace(/^(₹|rs\.?|inr)\s*/i,'').replace(/\/-$/,'').replace(/(\d)[.,]$/,'$1').trim();const m=s.match(/^((?:\d[\d,]*)?\.?\d+)\s*(k|thousand|l|lacs?|lakhs?|cr|crores?)?$/i);if(!m)return NaN;const unit={k:1e3,thousand:1e3,l:1e5,lac:1e5,lacs:1e5,lakh:1e5,lakhs:1e5,cr:1e7,crore:1e7,crores:1e7}[(m[2]||'').toLowerCase()]||1;const v=Math.round(Number(m[1].replace(/,/g,''))*unit*100)/100;return neg?-v:v;}
function amountWords(raw){
 const v=uiAmount(raw);if(!String(raw).trim()||!isFinite(v))return '';
 const a=Math.abs(v),sign=v<0?'minus ':'';
 if(a>=1e7)return `= ${sign}₹${(a/1e7).toLocaleString('en-IN',{maximumFractionDigits:2})} crore`;
 if(a>=1e5)return `= ${sign}₹${(a/1e5).toLocaleString('en-IN',{maximumFractionDigits:2})} lakh`;
 if(a>=1e3)return `= ${sign}₹${(a/1e3).toLocaleString('en-IN',{maximumFractionDigits:2})} thousand`;
 return '';
}
// A phone's number pad has no "x" or "+", so the two sums people need are buttons.
const MONTHLY=['salary','rent_annual_value','rent_paid','hra_received','hra_salary'],SEVERAL=['tds','tcs','savings_interest','deposit_interest','dividends','freelance_receipts'];
function sumButton(key){
 return MONTHLY.includes(key)?`<button type="button" class="text-button sum-button" data-guide="monthly" data-key="${key}">This is for one month: × 12</button>`:SEVERAL.includes(key)?`<button type="button" class="text-button sum-button" data-guide="another" data-key="${key}">+ Add another amount</button>`:'';
}
function amount(key,optional=false){
 const f=state.guide.fields[key],where=state.guide.where?.[key];
 const from=state.data.entries.find(e=>e.category===key&&e.role==='input'&&!/^(Manually|Illustrative|sample|illustrative)/.test(e.evidence.source)&&e.evidence.source)?.evidence.source;
 const tip={tds:'',rent_annual_value:'',rent_paid:''}[key]||'';
 const note=f.locked?`${f.count} detailed record(s) kept. ${btn('View records','', 'subtle compact',`type="button" data-guide="records" data-key="${key}"`)}`:f.signed?'For a loss, start with a minus sign.':[from?`From ${esc(from)}.`:'',tip].filter(Boolean).join(' ');
 return `<div class="question-field amount-field"><div class="field-heading"><label for="amount-${key}">${esc(f.label)}</label>${where?'':helpButton(key,f.label)}</div><div class="amount-input"><span aria-hidden="true">₹</span><input id="amount-${key}" name="amount-${key}" type="text" inputmode="decimal" autocomplete="off" value="${esc(moneyInput(f.value))}" placeholder="${optional?'Leave blank if none':'Full-year amount'}" ${f.locked?'readonly aria-readonly="true"':''} aria-describedby="note-${key} words-${key}">${!f.locked?`<button type="button" data-guide="zero" data-key="${key}" aria-label="None: set ${esc(f.label)} to zero" ${f.value===''?'':'hidden'}>None</button>`:''}</div><span class="amount-words" id="words-${key}" aria-live="polite">${amountWords(f.value)}</span>${f.locked?'':sumButton(key)}<p class="field-note" id="note-${key}" ${note||!f.confirmed?'':'hidden'}>${note}${!f.confirmed?' <strong>This saved amount needs your review.</strong>':''}</p><p class="box-message" id="msg-${key}" role="alert" hidden></p>${whereBlock(key)}</div>`;
}
// Tell people at the box, while they can still see what they typed.
const INCOME_KEYS=['salary','freelance_receipts','business_turnover','stcg_111a','ltcg_112a','stcg_other','ltcg_other','dividends','foreign_stcg','foreign_ltcg','foreign_dividends','vda_profit','intraday_profit','fno_profit','rent_annual_value','savings_interest','deposit_interest','other_interest','family_pension','other_income','winnings'];
function boxProblem(input){
 const text=input.value.trim(),key=input.id.replace('amount-',''),v=uiAmount(text);
 if(!text)return null;
 if(!isFinite(v))return ['error','Type a number, like 5,00,000 or 5 lakh.'];
 if(v<0&&!state.guide.fields[key]?.signed)return ['error','This can’t be less than zero. Remove the minus sign.'];
 if(Math.abs(v)>AMOUNT_LIMIT)return ['error','That is more than this app can work with. Check for extra digits.'];
 if(Math.abs(v)>=1e9&&key!=='tds')return ['hint',`That is ${amountWords(text).slice(2)}. Is the number of zeros right?`];
 if(['rent_annual_value','rent_paid'].includes(key)&&v>0&&v<36000)return ['hint',`${inr(v)} for the whole year? If that is one month, press “× 12” above.`];
 if(key==='rent_paid'&&v>0&&['hra_received','hra_salary'].some(k=>!(uiAmount(document.querySelector('#amount-'+k)?.value)>0)))return ['rent','Rent counts only together with the next two boxes. Both are on your payslip. No HRA line there? Then leave the rent out.'];
 if(key==='salary'&&v>0&&v<60000)return ['hint',`${inr(v)} for the whole year? If that is one month, press “× 12” above.`];
 if(key==='tds'&&v>0){const t=state.result?.input_totals||{},income=INCOME_KEYS.reduce((s,k)=>s+Math.max(0,Number(t[k]||0)),0)+state.data.sales.reduce((s,x)=>s+Number(x.sale_value),0);
  if(!state.data.vehicles.length&&v>income*.45)return ['sure',v>income?`That is more than all the income you entered (${inr(income)}). Check for an extra digit.`:`That is very high for an income of ${inr(income)}. Check for an extra digit.`];}
 return null;
}
let pressing=false;
document.addEventListener('pointerdown',()=>{pressing=true;},true);
for(const end of ['pointerup','pointercancel'])document.addEventListener(end,()=>{pressing=false;},true);
// Leaving a box can add or remove a message. If a finger is on a button at that moment, wait until it is lifted.
function afterPress(fn){if(!pressing)return fn();const go=()=>setTimeout(fn,60);document.addEventListener('pointerup',go,{once:true});}
function showBoxProblem(input){
 const p=boxProblem(input),box=document.querySelector('#msg-'+input.id.replace('amount-',''));if(!box)return p;
 box.hidden=!p;box.className='box-message '+(p?.[0]||'');input.toggleAttribute('aria-invalid',p?.[0]==='error');
 const sure=state.data.guide.answers.tds_sure==='yes'&&uiAmount(input.value)===Number(state.guide.fields.tds?.value||NaN);
 box.innerHTML=p?esc(p[1])+(p[0]==='sure'?`<label class="check"><input type="checkbox" name="answer-tds_sure" value="yes" ${sure?'checked':''}><span>It is right</span></label>`:''):'';
 return p;
}
// Before Continue: stop at mistakes. For something left empty, ask once, then let the person go on.
function readyToContinue(form){
 const boxes=[...form.querySelectorAll('.amount-input input:not([readonly])')].filter(x=>!x.closest('[hidden]'));
 const wrong=boxes.find(x=>showBoxProblem(x)?.[0]==='error');
 if(wrong){wrong.closest('details')?.setAttribute('open','');showField(wrong);const el=document.querySelector('#question-error');el.className='question-error';el.textContent='One amount needs fixing. It is marked above.';return false;}
 const say=(el,text)=>{const box=el.querySelector('.box-message');box.className='box-message error';box.textContent=text;box.hidden=false;};
 if(question==='sources'){
  const missing=['age','residency'].map(k=>form.querySelector('#answer-'+k)).find(x=>!x.querySelector(':checked'));
  if(missing){say(missing,'Choose one to continue.');showField(missing);return false;}
  const m=form.querySelector('#source-message'),stop=(text,cls)=>{m.textContent=text;m.className='box-message '+cls;m.hidden=false;m.scrollIntoView({block:'center'});form.querySelector('[name=source]').focus({preventScroll:true});return false;};
  if(!form.querySelector('[name=source]:checked'))return stop('Tick at least one kind of income.','error');
  // Bank interest is what people forget, and the list can be below the screen when Continue is pressed.
  if(!state.data.guide.completed.includes('sources')&&!form.dataset.asked&&!form.querySelector('[name=source][value=interest]').checked){form.dataset.asked='yes';askOnce('Is that all your income?');return stop('No bank interest? A savings account nearly always earns some.','hint');}
  return true;
 }
 if(form.dataset.asked){(form.dataset.none||'').split(' ').filter(Boolean).forEach(id=>{const x=form.querySelector('#'+id);if(x&&!x.value.trim())x.value='0';});return true;}
 const shown=x=>!x.closest('[hidden]')&&!x.closest('details:not([open])');
 const empty=boxes.filter(x=>!x.value.trim()&&x.placeholder==='Full-year amount'),open=[...form.querySelectorAll('fieldset[data-open]')].filter(x=>shown(x)&&!x.querySelector('input:checked'));
 const doubt=boxes.filter(x=>shown(x)&&x.value.trim()&&!x.closest('.amount-field').querySelector('[name=answer-tds_sure]:checked')&&['sure','rent'].includes(boxProblem(x)?.[0]));
 const all=[...empty,...open,...doubt];if(!all.length)return true;
 form.dataset.asked='yes';
 const none=['interest','india','trading'].includes(question)&&empty.length>0&&empty.length===all.length&&boxes.some(x=>x.placeholder==='Full-year amount'&&x.value.trim());
 if(none)form.dataset.none=empty.map(x=>x.id).join(' ');
 empty.forEach(x=>{const m=document.querySelector('#msg-'+x.id.replace('amount-',''));m.className='box-message hint';m.textContent=none?'Empty. Did you have none?':'Still empty. Press None if you had none.';m.hidden=false;});
 open.forEach(x=>{say(x,'Not answered yet.');x.querySelector('.box-message').className='box-message hint';});
 askOnce(none?`${empty.length===1?'One box is empty':empty.length+' boxes are empty'}. Did you have none?`:`${all.length===1?'One thing above needs':all.length+' things above need'} a look.`);
 const first=all.sort((a,b)=>a.compareDocumentPosition(b)&4?-1:1)[0];showField(first);return false;
}
// Said beside the button too, because the box itself can be off the screen.
function askOnce(text){
 const el=document.querySelector('#question-error'),label=document.querySelector('#guide-form button[type=submit]').textContent;
 el.className='question-error hint';el.textContent=`${text} ${/\?$/.test(text)?'If yes,':'To leave it for later,'} press “${label}” again.`;
}
function showField(el){(el.matches('fieldset')?el.querySelector('input'):el).focus({preventScroll:true});(el.closest('.question-field')||el).scrollIntoView({block:'center'});}
function wherePick(group){try{return localStorage.getItem('itr-where-'+group);}catch{return null;}}
function whereBlock(key){
 const g=state.guide.where?.[key];if(!g)return '';
 const saved=wherePick(g.group),pick=g.entries.find(e=>e.platform===saved)?.platform||g.entries[0].platform;
 return `<details class="where" data-group="${esc(g.group)}"><summary>Where do I find this?<span>${g.entries.map(e=>esc(e.label)).join(', ')}</span></summary><div class="where-body"><div class="where-chips" role="tablist" aria-label="Pick your app or document">${g.entries.map(e=>`<button type="button" role="tab" class="where-chip ${e.platform===pick?'on':''}" aria-selected="${e.platform===pick}" data-where="${esc(e.platform)}">${esc(e.label)}</button>`).join('')}</div>${g.entries.map(e=>`<div class="where-panel" data-panel="${esc(e.platform)}" ${e.platform===pick?'':'hidden'}><p><b>Get it:</b> ${esc(e.where)}</p><p><b>Look for:</b> ${esc(e.look)}</p>${e.tip?`<p class="where-tip">${esc(e.tip)}</p>`:''}</div>`).join('')}${g.tip?`<p class="where-tip all">${esc(g.tip)}</p>`:''}<div class="where-more"><p>${esc(state.guide.fields[key].help)}</p><p><b>In the ITR:</b> ${esc(state.guide.fields[key].destination)}</p></div></div></details>`;
}
function stepBody(){
 const p=state.data.profile,a=state.data.guide.answers;
 switch(question){
 case 'sources':{const known=state.data.guide.completed.includes('sources');return `<h1>You and your income</h1><p class="question-subtitle">Two facts about you, then everything you earned from. You can change this anytime.</p>${!known&&state.result?.plan?.deadline?.stage==='belated'?`<div class="gentle-note"><strong>You can still file until ${fmtDate(state.result.plan.deadline.belated_end)}.</strong> The last date to file on time was ${fmtDate(state.result.plan.deadline.due_dates.other)}, or ${fmtDate(state.result.plan.deadline.due_dates.business)} with freelance, business or trading income. So there may be a late fee of up to ₹5,000.</div>`:''}${answer('age',`How old were you on 31 March ${yr().fy1}?`,[['under60','Under 60'],['senior','60 to 79'],['super_senior','80 or older']],a.age||(known?p.age:null),'From 60, some rules change in your favour.')}${answer('residency','Where did you live?',[['ROR','In India','Most people: in India for most of the year, and in the years before.'],['RNOR','I came back to India recently','After living abroad for most of the last 10 years.'],['NR','Abroad','In India for less than 182 days in the year.'],['UNCONFIRMED','I’m not sure']],a.residency||(known?p.residency:null))}<p class="field-note"><button type="button" class="text-button" data-guide="residency">Work it out from my days in India</button></p><h2 class="sub-question" id="income-list">What income did you have?</h2>${docCard('any','Have a Form 16, a broker report, or your AIS (the tax department’s own list of your income)? KhudTaxBharo can fill in the amounts for you to check.')}<p class="field-note">Tick everything you earned from, even a little.</p><p class="box-message error" id="source-message" role="alert" hidden>Tick at least one kind of income.</p><div class="source-choices">${state.guide.sources.map(s=>`<label class="source-choice"><input type="checkbox" name="source" value="${s.id}" ${state.guide.selected.includes(s.id)?'checked':''}><span><strong>${esc(s.label)}</strong><small>${esc(s.help)}</small></span></label>`).join('')}</div><p class="field-note">If you untick a type, its amounts are set aside. Tick it again and they come back.</p><p class="field-note">${lateNew()?`Rent you pay, PPF, insurance: these do not lower the tax on a return filed late, so we don’t ask about them.`:'Rent you pay, PPF, insurance: we ask about these at the end, if they can lower your tax.'}</p><div id="parked">${parkedNotice()}</div><details class="quiet-details"><summary>More about where you lived</summary><p>Tax forms call these resident (ROR), resident but not ordinarily resident (RNOR) and non-resident (NR). It depends on days in India and earlier years, not on nationality or where clients live. “Work it out” applies the section 6 tests to your days.</p><p>Non-residents pay tax only on income earned or received in India. People who came back recently also leave out most income earned abroad.</p></details>`;}
 case 'freelance':return `<h1>Your freelance income</h1><p class="question-subtitle">Start with what your clients paid you. We’ll calculate the professional profit.</p>${amount('freelance_receipts')}${answer('eligible','Is your work one of the listed professions?',[['unknown','I’m not sure yet'],['yes','Yes, it is on the list'],['no','No, it is not']],a.eligible||(p.eligible_profession_confirmed?'yes':'unknown'),'On the list: <strong>software and IT</strong>, engineering, technical consultancy, law, medicine, accountancy, architecture, interior decoration, film work and company secretaries. Not on it: selling goods, commission work, or a salary from an overseas employer.')}<details class="quiet-details"><summary>What the list changes</summary><p>A listed profession can use the simple 50% method (section 44ADA): half of what clients paid you counts as profit, and the other half as your expenses. You need no accounts.</p>${freelanceExample()}<p>You can declare a higher profit below if you made one. Other income is added separately.</p></details><details class="quiet-details" ${p.business_mode==='actual'||state.guide.missing.freelance?.includes('cash_receipts')?'open':''}><summary>Cash receipts, higher profit, or actual expenses</summary>${answer('method','How should professional profit be calculated?',[['44ada','50% method (44ADA)'],['actual','Actual receipts less allowable expenses']],p.business_mode==='actual'?'actual':'44ada')}${amount('cash_receipts',true)}${amount('presumptive_profit',true)}<div id="actual-expenses" ${p.business_mode==='actual'?'':'hidden'}>${amount('freelance_expenses')}<p class="field-note">If your work is one of the listed professions and you declare less than half of your receipts as profit, a tax audit is needed once your income is above the basic exemption (section 44AB(d)).</p>${answer('expenses_reviewed','Have you reviewed expense eligibility and depreciation?',[['unknown','Not yet'],['yes','Yes']],p.business_expenses_reviewed?'yes':'unknown')}</div></details>${yearEndLink()}`;
 case 'business':{const kind=a.biz_kind||(state.data.vehicles.length?'vehicles':'shop');return `<h1>Your shop, business or goods vehicles</h1><p class="question-subtitle">Two simple schemes need no accounts: 44AD for a shop or trade, and 44AE for trucks and tempos you run for hire.</p>${answer('biz_kind','What kind of business is it?',[['shop','A shop, trade or contract work (44AD)'],['vehicles','Goods vehicles for hire: trucks, tempos (44AE)'],['both','Both']],kind)}<div id="vehicle-box" ${kind==='shop'?'hidden':''}>${vehiclesBlock()}</div><div id="shop-box" ${kind==='vehicles'?'hidden':''}><h2 class="sub-question">Shop or trade (44AD)</h2><p class="field-note">You don’t need accounts: tax is on 6% of sales received digitally and 8% of cash sales. Turnover up to ₹2 crore, or ₹3 crore if cash is 5% or less.</p>${amount('business_turnover')}${amount('business_cash_turnover',true)}${answer('cash_share','Were your cash receipts and cash payments each 5% or less of the total?',[['unknown','I’m not sure'],['low','Yes, 5% or less (mostly UPI / bank)'],['high','No, more than 5% in cash']],a.cash_share||'unknown','Only matters if turnover is above ₹1 crore: the audit limit is then ₹10 crore instead of ₹1 crore.')}${answer('ad_eligible','Is this a business that can use 44AD?',[['unknown','I’m not sure'],['yes','Yes: trading, shop, manufacturing, contracting or similar']],a.ad_eligible||(p.business_44ad_confirmed?'yes':'unknown'),'Not for professions like doctors, lawyers, engineers or consultants (use Freelance work, 44ADA), commission or brokerage income, or running goods vehicles (44AE).')}<details class="quiet-details"><summary>My real profit is higher than 6% / 8%</summary>${amount('business_profit_offered',true)}</details></div><p class="gentle-note">With business income, the old tax regime also needs Form 10-IEA before the due date. ${kind==='vehicles'?'Advance tax with goods vehicles (44AE) is due in the usual four instalments (June, September, December, March).':'Advance tax under 44AD is due in one go, by 15 March'+(kind==='both'?'; with goods vehicles (44AE) as well, it is due in the usual four instalments.':'.')}</p>${yearEndLink()}`;}
 case 'salary':return `<h1>Your salary or pension</h1><p class="question-subtitle">One total for the year, from Form 16. We take off the standard deduction for you.</p>${docCard('form16','Have your Form 16 as a PDF? KhudTaxBharo can read the salary and tax deducted for you.')}${amount('salary')}<details class="quiet-details"><summary>My employer contributed to NPS</summary>${amount('employer_nps',true)}${amount('nps_salary',true)}${answer('gov_employer','Do you work for the central or a state government?',[['no','No'],['yes','Yes']],p.employer_government?'yes':'no','In the old regime, 14% of basic + DA counts for government employees and 10% for everyone else.')}</details>${arrearsBlock()}`;
 case 'india':return `<h1>Your Indian investments</h1><p class="question-subtitle">Use your broker’s Tax P&L for this financial year. Gains and dividends go in separate boxes.</p>${docCard('broker','Have your broker’s tax report (Excel)? KhudTaxBharo reads Groww, Lemonn and INDmoney reports, adds up several apps, and fills these boxes for you to check.')}${amount('stcg_111a')}${amount('ltcg_112a')}${amount('dividends')}<p class="gentle-note">Only listed shares and equity funds go in the two gain boxes. Intraday and F&O go under “Intraday or F&O trading”.</p><details class="quiet-details" ${Number(state.guide.fields.stcg_other.value||0)?'open':''}><summary>I sold debt funds, a liquid ETF or unlisted shares</summary>${amount('stcg_other',true)}</details>`;
 case 'crypto':return `<h1>Your crypto</h1><p class="question-subtitle">Use your exchange’s tax report for ${esc(yr().range)}.</p>${docCard('broker','Have your crypto exchange’s tax report (Excel, with a “Schedule VDA” sheet)? KhudTaxBharo reads the profit and the 1% TDS from it.')}${amount('vda_profit')}<p class="gentle-note">Crypto profit is taxed at a flat 30% plus cess, with no tax-free part. A crypto loss does not reduce any other income. The exchange took 1% of each sale as tax (TDS): you get credit for it under Taxes already paid.</p>`;
 case 'trading':return `<h1>Intraday and F&O trading</h1><p class="question-subtitle">Use your broker’s Tax P&L for ${esc(yr().range)}. Press None for the kind you didn’t do.</p>${docCard('broker','Have your broker’s tax report (Excel)? KhudTaxBharo can fill these boxes for you to check.')}${amount('intraday_profit')}${amount('fno_profit')}<p class="field-note">Any intraday or F&O amount, even a few rupees, means filing ITR-3.</p><div id="turnover-box">${amount('intraday_turnover',true)}${amount('fno_turnover',true)}${amount('trading_expenses',true)}${answer('ad_optout','In the last 5 years, was a shop or trade of yours taxed by the simple 6% / 8% method (44AD), and did you stop using it this year?',[['no','No'],['yes','Yes']],a.ad_optout||'no','Most people answer No. A Yes can mean that you need a tax audit.')}</div>${auditHint()}<details class="quiet-details"><summary>I made a loss on F&O or intraday</summary><p>Enter it with a minus sign. We set an F&O loss against your other business income first, then against interest, rent and slab-rate gains, never against salary. Whatever is left carries forward for 8 years, if you file by the due date. An intraday loss only reduces intraday profit and carries forward 4 years.</p></details>`;
 case 'foreign':return `<h1>Your foreign investments</h1><p class="question-subtitle">Amounts in rupees for the financial year. The next step covers holdings.</p>${['NR','RNOR'].includes(p.residency)?`<div class="explain-verdict yes"><strong>Not taxed in India for you.</strong> As ${p.residency==='NR'?'a non-resident':'a not-ordinarily-resident person'}, foreign dividends and gains on foreign shares are left out of your Indian return, and Schedule FA is not needed. You can leave these blank.</div>`:''}${docCard('broker','Invest in US stocks through INDmoney? KhudTaxBharo reads its consolidated tax report: US gains, dividends, the US tax taken, and every Schedule FA row.')}${amount('foreign_stcg')}${amount('foreign_ltcg')}${amount('foreign_dividends')}${answer('fx_reviewed','Have these totals been calculated using Indian tax rules and the applicable exchange rates?',[['unknown','Not yet / I only have USD totals'],['yes','Yes — I checked the INR calculation']],a.fx_reviewed||'unknown')}${answer('withholding','Was any tax deducted outside India?',[['unknown','I need to check'],['none','No overseas tax was deducted'],['yes','Yes — for example, tax on US dividends']],a.withholding||(p.foreign_tax_reviewed&&!state.data.foreign_taxes.length?'none':'unknown'))}<div id="credit-working" ${a.withholding==='yes'||state.data.foreign_taxes.length?'':'hidden'}>${amount('foreign_tax_withheld',true)}${form67Explainer()}${answer('form67','Will you file Form 67 before you file the return?',[['unknown','I need to decide'],['yes','Yes: I filed it or will file it first (claim the credit)'],['no','No: skip the credit']],a.form67||'unknown')}<details class="quiet-details"><summary>Enter a reviewed credit working instead (advanced)</summary>${creditWorking()}</details></div>`;
 case 'assets':return `<h1>Foreign shares or accounts you held</h1><p class="question-subtitle">A list the ITR asks for: what you held abroad. It is not taxed; it only discloses the holdings.</p>${answer('holdings_2025',`Did you have any of these at any time from 1 January to 31 December ${yr().fa_year}?`, [['unknown','I’m not sure — I’ll check my account statement'],['yes','Yes — even if I did not sell anything'],['no','No — I had none during those dates']],a.holdings_2025||(state.data.foreign_assets.some(x=>x.calendar_year===yr().fa_year)?'yes':'unknown'))}<details class="quiet-details"><summary>My first account or investment was opened in ${yr().fa_year+1}</summary><p>Choose No if you had no overseas account or investment at any time in ${yr().fa_year}. An account opened before ${yr().fa_year+1} still counts even if your first share purchase was in ${yr().fa_year+1}. Include accounts closed and shares sold during ${yr().fa_year}.</p><p>The holdings list for this return covers January–December ${yr().fa_year}. Income still covers ${esc(yr().range)}; keep income from January–March ${yr().fy1} in your income totals.</p></details><div class="explain-box"><h3>What is this? (Schedule FA)</h3><p>If you held anything abroad at any time from 1 January to 31 December ${yr().fa_year} (a US broker account through INDmoney, Vested or another app, US shares, an overseas bank account), the ITR has a table called <strong>Schedule FA</strong>. It lists the account once, and every share holding: when you bought it, what you paid, its highest value, its value on 31 December, dividends and any sale amount.</p><p>It does not change your tax. But leaving it out can attract a ₹10 lakh penalty under the Black Money Act, even when no tax is due.</p><h3>Where the rows come from</h3><ul><li><strong>INDmoney:</strong> consolidated tax report → sheet <strong>“Schedule FA”</strong>. It is already in the portal’s layout: table A2 is the US custodial account (for example Alpaca Securities), table A3 has one row per share purchase. You copy those rows into the portal.</li><li><strong>Vested and other US brokers:</strong> look for a “Schedule FA” report in their tax documents, or use the ${yr().fa_year} annual statement.</li><li><strong>Form 1042-S</strong> is different: it shows the US tax on your dividends and is used for Form 67, not for this table.</li></ul></div><div id="holdings-followup" ${a.holdings_2025==='yes'||state.data.foreign_assets.some(x=>x.calendar_year===yr().fa_year)?'':'hidden'}>${answer('assets_reviewed','How will you fill Schedule FA?',[['unknown','Not decided yet'],['broker','I’ll copy my broker’s Schedule FA sheet into the portal'],['yes','I’ve entered each account and holding here']],a.assets_reviewed||'unknown','Copying your broker’s sheet is the easiest way. Entering them here is only needed if your broker gives no such report.')}<details class="quiet-details"><summary>Enter accounts and holdings here instead</summary>${assetList()}<button class="btn" type="button" data-guide="asset">+ Add an account or investment</button></details></div><details class="quiet-details"><summary>Where do these details go? Do I upload a file?</summary>${assetInstructions()}</details>`;
 case 'losses':{const has=a.has_bf_losses||(['bf_stcl','bf_ltcl','bf_house_loss','bf_business_loss','bf_speculative_loss'].some(k=>Number(state.guide.fields[k].value||0))?'yes':'unknown');return `<h1>Losses from earlier years</h1><p class="question-subtitle">Losses carried forward in earlier returns reduce the same kind of income this year, so you pay less tax.</p>${answer('has_bf_losses','Did an earlier return carry forward a loss?',[['unknown','I need to check'],['no','No'],['yes','Yes']],has,'Most people answer No. Choose Yes only if you lost money on shares, property or business in an earlier year and filed that return on time. Last year’s return lists such losses near the end, in a table named Schedule CFL.')}<div id="bf-details" ${has==='yes'?'':'hidden'}>${state.guide.selected.some(k=>['india','sales','foreign'].includes(k))?amount('bf_stcl')+amount('bf_ltcl'):''}${state.guide.selected.some(k=>['trading','business','freelance'].includes(k))?amount('bf_business_loss',true)+amount('bf_speculative_loss',true):''}${state.guide.selected.includes('property')?amount('bf_house_loss',true):''}${answer('bf_on_time','Were the returns for those loss years filed by their due dates?',[['unknown','I need to check'],['yes','Yes'],['no','No — at least one was late']],a.bf_on_time||'unknown','A loss from a late (belated) return cannot be carried forward, except a house-property loss. Only include losses from returns filed on time, and not older than 8 years.')}</div>`;}
 case 'property':return `<h1>Rent and home loans</h1><p class="question-subtitle">Leave blank anything that does not apply. We apply the 30% standard deduction on rent and the interest limits for you.</p><h3 class="q-group">A property you rent out</h3>${amount('rent_annual_value',true)}${amount('municipal_tax',true)}${amount('let_interest',true)}<h3 class="q-group">The home you live in</h3>${amount('self_interest',true)}<div id="loan-box" ${Number(state.guide.fields.self_interest.value||0)?'':'hidden'}>${answer('loan_after_1999',yr().act==='2025'?'Was this loan taken to buy or build the house, and was it finished within 5 years?':'Was this loan taken after 1 April 1999 to buy or build the house, and finished within 5 years?',[['unknown','I’m not sure'],['yes','Yes (limit ₹2,00,000)'],['no','No (limit ₹30,000)']],a.loan_after_1999||(p.self_loan_eligible?'yes':'unknown'))}</div><p class="gentle-note">Home-loan interest on the home you live in only helps in the <strong>old regime</strong>. The principal you repay counts under 80C in the deductions question.</p>`;
 case 'interest':return `<h1>Your bank interest</h1><p class="question-subtitle">Use the bank’s annual interest certificate. Count interest, not your bank balance.</p>${docCard('ais','Your AIS shows savings and deposit interest from every bank. Let KhudTaxBharo read it.')}${amount('savings_interest')}${amount('deposit_interest')}<details class="quiet-details"><summary>Other taxable interest</summary>${amount('other_interest',true)}</details>`;
 case 'payments':return `<h1>Has any tax already been paid?</h1><p class="question-subtitle">Answer these three questions. We’ll subtract the amounts and calculate the balance.</p>${docCard('ais','Your AIS lists every TDS and TCS reported against your PAN. Let KhudTaxBharo read it.')}${lateNew()?`<div class="gentle-note"><strong>Health insurance, PPF or rent you pay?</strong> On a return filed late, they do not change your tax. So there is no box for them.</div>`:''}${answer('deducted','Was tax deducted from any money paid to you (TDS)?',[['unknown','I need to check'],['no','No'],['yes','Yes']],paymentAnswer('deducted','tds'),'TDS is tax taken out before you were paid. It counts if your employer, a client, a bank, a company paying you dividends, or a crypto exchange (1% of every sale) deducted it. Form 26AS lists every one of them.')}${Number(state.data.entries.filter(e=>e.category==='vda_profit').reduce((t,e)=>t+Number(e.amount),0))>0&&paymentAnswer('deducted','tds')!=='yes'?`<div class="explain-box nudge"><strong>You sold crypto.</strong> Indian exchanges deduct 1% TDS on every sale, and it is your money: answer Yes and add it below. It is the “TDS deducted” column in the exchange’s tax report, and in Form 26AS under the exchange’s company name (Bitcipher Labs LLP is CoinSwitch).</div>`:''}<div id="tds-details" ${paymentAnswer('deducted','tds')==='yes'?'':'hidden'}>${amount('tds')}</div>${answer('collected','Did a bank or seller collect tax from you, for example on money sent abroad?',[['unknown','I need to check'],['no','No'],['yes','Yes']],paymentAnswer('collected','tcs'),'Rare: it happens when you buy a car above ₹10 lakh, book a foreign tour, or send money abroad. Form 26AS lists it as TCS.')}<div id="tcs-details" ${paymentAnswer('collected','tcs')==='yes'?'':'hidden'}>${amount('tcs')}</div>${answer('extra_payments','Did you make a tax payment yourself on the Income Tax portal?',[['unknown','I need to check'],['no','No'],['yes','Yes']],a.extra_payments||(state.data.entries.some(e=>['advance_tax','self_assessment'].includes(e.category))?'yes':'unknown'),'For example, advance tax during the year or the payment made before submitting your return.')}<div id="payment-records" ${a.extra_payments==='yes'||state.data.entries.some(e=>['advance_tax','self_assessment'].includes(e.category))?'':'hidden'}>${paymentList()}<button type="button" class="btn" data-guide="payment">+ Add the payment from my receipt</button></div><details class="quiet-details"><summary>Where do I find Form 26AS?</summary><p>Sign in to the Income Tax portal → e-File → Income Tax Returns → View Form 26AS. Select ${esc(yr().short)}. Use the tax credit amounts relating to income included in this return, not the gross income columns. A credit from a different year needs separate review.</p><p>Leave “I need to check” selected if you are unsure. You can still see the income-tax estimate.</p></details>`;
 case 'sales':return `<h1>What did you sell?</h1><p class="question-subtitle">Add each sale: a flat, a plot, gold, a debt fund, unlisted shares. We work out whether it is short- or long-term, the cost to use, indexation and any exemption.</p>${saleList()}<button class="btn" type="button" data-guide="sale">+ Add a sale</button><p class="gentle-note">Listed shares and equity funds are easier as totals from your broker’s Tax P&L under “Indian shares or equity funds”. Add them here only if they are not in those totals, for example a grandfathered holding bought before February 2018.</p><p class="gentle-note"><strong>Leave out:</strong> farm land in a rural area, and Sovereign Gold Bonds repaid by the RBI${yr().act==='2025'?' if you bought them when they were first issued and kept them to maturity':''}. These are not taxed. Bonds you sold on a stock exchange are.</p>${answer('sales_complete','Have you added every sale in '+esc(yr().range)+'?',[['unknown','Not yet'],['yes','Yes, that is all of them']],a.sales_complete||'unknown')}<details class="quiet-details"><summary>What counts as long-term?</summary><ul><li><strong>Listed shares and equity funds:</strong> held more than 12 months.</li><li><strong>ETFs bought on a stock exchange</strong> (such as gold ETFs): held more than 12 months.</li><li><strong>Bonds listed on a stock exchange:</strong> held more than 12 months.</li><li><strong>Property, gold, unlisted shares, other funds:</strong> held more than 24 months.</li><li><strong>Debt and liquid funds bought on or after 1 April 2023:</strong> always short-term, taxed at your slab rate.</li></ul><p>Long-term gains are taxed at 12.5%. For a house or land bought before 23 July 2024 the tax is the lower of 12.5% and 20% with indexation; we pick the lower one.</p></details>`;
 case 'other':return `<h1>Pension, gifts and winnings</h1><p class="question-subtitle">Leave blank anything that does not apply.</p>${amount('family_pension',true)}${amount('other_income',true)}${amount('winnings',true)}${amount('agri_income',true)}<details class="quiet-details"><summary>Something not covered here?</summary><div class="question-field"><label for="answer-other_description">Describe it (optional)</label><textarea id="answer-other_description" name="answer-other_description" maxlength="600" placeholder="For example: income from a partnership firm, or a minor child’s income">${esc(a.other_description||'')}</textarea></div><p class="field-note">This app does not calculate what you describe here, so it stays on your to-do list to check separately.</p></details>`;
 case 'deductions':{const salaried=state.guide.selected.includes('salary');return `<h1>Old-regime deductions</h1><p class="question-subtitle">Enter what applies, so we can compare both regimes fairly. None of these reduce tax in the new regime (except employer NPS, asked with salary).</p>
 <h3 class="q-group">Savings and insurance</h3>${amount('80c',true)}${amount('80ccd1b',true)}${amount('80d_self',true)}${answer('senior_family','Is your husband, wife or anyone else covered (not your parents) 60 or older?',[['no','No'],['yes','Yes']],a.senior_family||'no','With a senior citizen in the family, the limit for this insurance is ₹50,000 instead of ₹25,000.')}${amount('80d_parents',true)}
 ${salaried?`<h3 class="q-group">Rent you pay (HRA)</h3><p class="field-note">Have a payslip ready. Rent counts only if your pay has an HRA line, and we need your basic salary too.</p>${amount('rent_paid',true)}${amount('hra_received',true)}${amount('hra_salary',true)}${answer('hra_city','Which city do you live in?',[['Delhi','Delhi'],['Mumbai','Mumbai'],['Kolkata','Kolkata'],['Chennai','Chennai'],['Bengaluru','Bengaluru'],['Hyderabad','Hyderabad'],['Pune','Pune'],['Ahmedabad','Ahmedabad'],['Other','Another city']],a.hra_city||(p.hra_city&&p.hra_city!=='Other'?p.hra_city:null),'Metro cities allow 50% of basic + DA, others 40%. The list of metro cities depends on the year.')}${answer('hra_same_period','Do the HRA, basic salary and rent above cover the same months?',[['yes','Yes'],['no','No, they differ']],a.hra_same_period||(p.hra_same_period_confirmed?'yes':'yes'))}${answer('landlord','Who is your landlord?',[['unrelated','Someone not related to me'],['relative','A relative (for example a parent)']],a.landlord||(String(p.landlord_relationship).startsWith('relative')?'relative':'unrelated'),'Paying rent to a parent is allowed if you really pay it, have an agreement, and they show it as their income.')}${amount('professional_tax',true)}`:''}
 <h3 class="q-group">Other deductions</h3>${amount('80e',true)}${amount('80g',true)}
 <p class="gentle-note"><strong>Not covered here:</strong> 80DD, 80DDB and 80U (disability and serious illness), 80GG (rent without HRA), 80EE, 80EEA and 80EEB (older home and electric-vehicle loans), 80GGA, 80GGC and 80CCH. If one applies, the old regime will cost less than shown here.</p>
 <p class="gentle-note">Savings-bank interest up to ₹10,000 (₹50,000 for seniors, including deposits) is deducted automatically. ${yr().act==='2025'?'You choose the old regime inside the return itself, filed by the due date.':'With business income, choosing the old regime also needs Form 10-IEA before the due date.'}</p>`;}
 case 'finish':{const reg=state.result?.plan?.regimes,late=reg&&reg.eligible===false&&!p.old_election_confirmed,compare=answer('compare_old','Do you want to compare with the old regime?',[['yes','Yes — ask about my deductions (HRA, 80C, home loan…)'],['no','No — use the new regime']],a.compare_old||(state.guide.selected.includes('salary')&&!late?'yes':'no'));return `<h1>A quick final check</h1><p class="question-subtitle">One thing to confirm, then your estimate.</p>${state.data.guide.recheck?`<div class="todo-banner" role="status"><strong>You changed ${esc(names[state.data.guide.recheck]||'an answer')} after ticking this.</strong><span>Look at the amounts once more, then tick it again.</span></div>`:''}${updBlock()}${alBlock()}${answer('already_filed','Have you already filed this return?',[['no','Not yet'],['yes','Yes — it’s filed and verified']],a.already_filed||'no','If yes, open “Filing date and return details” below and set the date from your acknowledgement.')}<div class="final-checks">${check('income_complete','Everything is here: all my income and all the tax I paid. I checked the amounts against my papers.',p.income_complete&&p.reconciliation_complete)}<p class="field-note">Your papers are your Form 16, bank and broker reports, and the tax department’s own lists: AIS and Form 26AS.</p></div>${late?`<div class="gentle-note"><strong>You’ll file under the new regime.</strong> A return filed after the due date cannot use the old one. So the rent you pay, PPF and health insurance do not change your tax this year, and you don’t need to enter them.</div><details class="quiet-details"><summary>See what the old regime would have cost</summary>${compare}</details>`:compare}${!late&&(a.compare_old==='yes'||p.old_election_confirmed)?`${answer('regime','Which regime will you file under?',[['new','New regime'],['old','Old regime']],a.regime||(p.old_election_confirmed?'old':'new'),state.result?.plan?.regimes?`On your figures the ${state.result.plan.regimes.cheaper==='same'?'two cost the same':state.result.plan.regimes.cheaper+' regime is cheaper by '+inr(state.result.plan.regimes.difference)}.`:'')}${state.guide.has_business&&yr().act!=='2025'?input('answer-form10iea','Form 10-IEA acknowledgement number (needed for the old regime with business income)',a.form10iea||'','text','Filed on the portal before the due date','maxlength="60"')+answer('iea_earlier','Is that form from an earlier year?',[['no','No, I filed it for this year'],['yes','Yes, and I have stayed in the old regime since']],a.iea_earlier||'no','Once filed, it applies to later years too, even if this return is late.'):''}`:''}<details class="quiet-details"><summary>Filing date and return details</summary><p>These affect late fees and interest, not the annual income tax. Check them before comparing a payable / refund amount.</p>${input('answer-filing_date','Calculation / filing date',p.filing_date,'date','','required')}${answer('return_kind','Type of return',[['original','Original'],['belated','Belated'],['revised','Revised'],['updated','Updated (ITR-U)']],p.return_kind)}<div id="first-return-box" ${['revised','updated'].includes(p.return_kind)?'':'hidden'}>${answer('first_return','Which regime was your first return in?',[['unknown','I need to check'],['new','New regime, or filed after the due date'],['old','Old regime, filed on time']],a.first_return||'unknown','A correction filed after the due date must stay in the same regime.')}</div>${state.guide.has_business||p.audit!=='unconfirmed'?answer('audit','Is a tax audit required?',[['unconfirmed',state.result?.audit&&state.result.audit.required!==null&&state.result.audit.required!==undefined?`Let KhudTaxBharo decide (it says: ${state.result.audit.applies?'yes':'no'})`:'I’m not sure'],['no','No'],['yes','Yes']],p.audit,'KhudTaxBharo works this out from your turnover and answers (section 44AB). Choose Yes or No only if a CA has told you otherwise.'):''}${answer('filing_required','Are you required to file a return?',[['unconfirmed','Let KhudTaxBharo work it out'],['yes','Yes'],['no','No']],p.filing_required)}<p class="field-note">Foreign holdings can create a filing requirement even when income tax is zero. Revised and updated returns require additional checks.</p>${state.result?.plan?`<p class="field-note"><strong>Filing today makes this a${state.result.plan.deadline.return_kind==='original'?'n':''} ${esc(state.result.plan.deadline.return_kind)} return.</strong> Set the date to the day you will actually file.</p>`:''}</details>`;}
 }
}
function assetInstructions(){return `<p>You normally <strong>enter the details in the ITR schedules</strong>; you do not attach your portfolio PDF to the ITR. Keep statements as evidence.</p><ul><li><strong>US broker / custody account:</strong> Schedule FA, table A2.</li><li><strong>Foreign bank / deposit account:</strong> Schedule FA, table A1.</li><li><strong>Foreign shares:</strong> Schedule FA, table A3, with the applicable holding details. The account and shares can both need reporting.</li><li><strong>Foreign income / tax credit:</strong> income schedules plus FSI; TR and Form 67 for a credit claim. The tax certificate / statement and payment or deduction proof are attached to Form 67 on the portal.</li></ul><p>For AY 2026–27, Schedule AL is also required when total income exceeds ₹1 crore. It lists applicable assets and liabilities at 31 March 2026; it does not replace Schedule FA. FA is relevant to ordinarily resident taxpayers, without that income threshold.</p><p class="field-note">These local records are a preparation aid. The portal additionally needs full account / entity information, addresses, country codes and ownership details. This app does not generate a filing-ready FA schedule.</p><p class="source-links"><a href="${localGuideSources.fa}" target="_blank" rel="noreferrer">Official foreign-asset guide ↗</a> · <a href="${localGuideSources.al}" target="_blank" rel="noreferrer">AY 2026–27 AL rule ↗</a> · <a href="${localGuideSources.credit}" target="_blank" rel="noreferrer">Form 67 attachments ↗</a></p>`;}
function assetList(){return `<div class="record-list">${state.data.foreign_assets.map(a=>`<div><span><strong>${esc(a.name)}</strong><small>${esc(a.kind)} · ${a.calendar_year} · closing ${inr(a.closing_value)} · ${a.evidence.confirmed?'reviewed':'needs review'}</small></span><button type="button" class="btn compact" data-guide="asset" data-id="${esc(a.id)}">Edit</button></div>`).join('')||'<p class="muted small">No accounts or holdings added yet.</p>'}</div>`;}
const saleAssets=[['house','Residential house or flat'],['land','Land, plot or commercial building'],['listed_equity','Listed shares or equity mutual fund'],['debt_fund','Debt or liquid mutual fund'],['other_fund','Gold, international or hybrid fund'],['other','Gold, jewellery, unlisted shares or other asset']];
function saleList(){
 const rows=state.result?.sales||[];
 return `<div class="record-list sale-list">${state.data.sales.map(x=>{const r=rows.find(y=>y.id===x.id);const ex=r?Object.entries(r.exemptions).filter(([,v])=>Number(v)):[];return `<div class="sale-row"><span><strong>${esc(x.description||saleAssets.find(a=>a[0]===x.asset)[1])}</strong><small>Sold ${fmtDate(x.sold)} for ${inr(x.sale_value)}${r?` · <b class="term ${r.term}">${r.term==='long'?'Long-term':'Short-term'}</b> · ${Number(r.taxable)<0?'loss '+inr(String(r.taxable).slice(1)):'taxable gain '+inr(r.taxable)}`:''}</small>${r?.option?`<small class="sale-extra">${r.option.better==='indexed'?`20% with indexation is cheaper: tax ${inr(r.option.tax_indexed)} instead of ${inr(r.option.tax_plain)}`:`12.5% without indexation is cheaper here (20% with indexation would be ${inr(r.option.tax_indexed)})`}</small>`:''}${ex.length?`<small class="sale-extra">Exempt: ${ex.map(([k,v])=>`${inr(v)} under ${k}`).join(', ')}</small>`:''}${(r?.issues||[]).map(i=>`<small class="sale-issue">${esc(i)}</small>`).join('')}${r?.notes?.length?`<details class="sale-notes"><summary>${r.notes.length} note${r.notes.length>1?'s':''}</summary><ul>${r.notes.map(n=>`<li>${esc(n)}</li>`).join('')}</ul></details>`:''}</span><button type="button" class="btn compact" data-guide="sale" data-id="${esc(x.id)}">Edit</button></div>`;}).join('')||'<p class="muted small">No sales added yet.</p>'}</div>`;
}
function manualSale(id){
 const x=state.data.sales.find(y=>y.id===id),v=k=>x?.[k]??'';
 modal(x?'Edit sale':'Add a sale',`<p class="small muted">Use the sale and purchase deeds, or the capital-gains statement from your fund house / CAMS / KFintech. Amounts in rupees.</p><form id="sale-form"><div class="form-grid">${select('asset','What did you sell?',saleAssets,x?.asset||'house')}${input('description','A name for it',v('description'),'text','For example: Flat in Pune, or HDFC Short Term Debt Fund','maxlength="200"')}${input('bought','Bought on',v('bought'),'date','For inherited or gifted assets, the date the previous owner bought it.','required')}${input('sold','Sold on',v('sold'),'date','The date of the sale deed / redemption.','required')}${input('sale_value','Sale price',v('sale_value'),'number','','required min="0" step="0.01"')}${input('cost','Purchase cost',v('cost'),'number','Price paid plus stamp duty and registration when you bought it. Inherited: the previous owner’s cost.','required min="0" step="0.01"')}${input('expenses','Selling expenses',v('expenses')||'0','number','Brokerage, legal fees, exit load. Not STT.','min="0" step="0.01"')}</div>
 <div data-for="house land" class="form-grid">${input('stamp_value','Stamp-duty value on the sale (optional)',v('stamp_value'),'number','From the sale deed. If it is more than 110% of the price, it is taxed instead.','min="0" step="0.01"')}${input('improvement','Improvement cost (optional)',v('improvement')||'0','number','Major additions or renovation, not repairs.','min="0" step="0.01"')}${input('improvement_date','Improvement made on',v('improvement_date'),'date','Needed for indexation.','')}</div>
 <div data-for="other" class="form-grid">${input('improvement_o','Improvement cost (optional)',v('improvement')||'0','number','','min="0" step="0.01"')}</div>
 <div class="form-grid">${input('fmv','',v('fmv'),'number','','min="0" step="0.01"')}</div>
 <div data-for="listed_equity" class="final-checks">${check('stt_paid','STT was paid on the purchase and sale (normal for shares and equity funds bought on an exchange or from the fund).',x?x.stt_paid:true)}</div>
 <div data-for="other_fund other" class="final-checks">${check('listed','I bought and sold it on a stock exchange (for example a gold ETF or a listed bond).',x?.listed)}</div>
 <h3 class="q-group">Reinvested to save tax? (long-term only)</h3><div class="form-grid">${input('new_house','Spent on a new residential house',v('new_house')||'0','number','Bought 1 year before to 2 years after the sale, or built within 3 years. Include a Capital Gains Account Scheme deposit.','min="0" step="0.01"')}<span data-for="house land">${input('bonds_54ec','Put into 54EC bonds',v('bonds_54ec')||'0','number','REC, PFC, IRFC and similar, within 6 months of the sale. Up to ₹50 lakh a year.','min="0" step="0.01"')}</span></div>
 <div data-for="land listed_equity debt_fund other_fund other" class="final-checks">${check('owns_other_houses','On the sale date I owned more than one house (not counting the new one).',x?.owns_other_houses)}</div>
 ${input('source','Where these figures come from',x?.source&&x.source!=='typed by me'?x.source:'','text','For example: sale deed dated 10 Sep 2025, CAMS statement.','maxlength="240"')}
 <div class="form-actions">${x?`<button type="button" class="btn danger" data-guide="delete-sale" data-id="${esc(x.id)}">Remove this sale</button>`:''}<button class="btn primary" type="submit">Save sale</button></div></form>`);
 const form=dialog.querySelector('#sale-form');
 const sync=()=>{const asset=form.asset.value,bought=form.bought.value;form.querySelectorAll('[data-for]').forEach(el=>el.hidden=!el.dataset.for.split(' ').includes(asset));const fmv=form.querySelector('label[for=fmv]'),box=form.fmv.closest('.field'),hint=box.querySelector('small')||box.appendChild(document.createElement('small'));const equity=asset==='listed_equity';const show=bought&&(equity?bought<='2018-01-31'&&form.stt_paid.checked:bought<'2001-04-01');box.hidden=!show;fmv.textContent=equity?'Value on 31 January 2018':'Value on 1 April 2001';hint.textContent=equity?'Highest traded price on 31 Jan 2018 × units (NAV for funds). Needed for grandfathering.':'From a registered valuer. For property it cannot be more than the stamp-duty value on that date.';};
 form.asset.addEventListener('change',sync);form.bought.addEventListener('change',sync);form.stt_paid.addEventListener('change',sync);sync();
 form.addEventListener('submit',async e=>{e.preventDefault();await dialogTask(async()=>{const f=new FormData(form),asset=f.get('asset'),num=k=>(f.get(k)||'0').trim()||'0',opt=k=>(f.get(k)||'').trim()||null,show=k=>!form.elements[k].closest('[hidden]');
  const item={id:x?.id||crypto.randomUUID(),asset,description:f.get('description').trim(),bought:f.get('bought'),sold:f.get('sold'),sale_value:num('sale_value'),cost:num('cost'),expenses:num('expenses'),
   improvement:asset==='other'?num('improvement_o'):['house','land'].includes(asset)?num('improvement'):'0',improvement_date:['house','land'].includes(asset)?opt('improvement_date'):null,
   fmv:show('fmv')?opt('fmv'):null,stamp_value:['house','land'].includes(asset)?opt('stamp_value'):null,stt_paid:asset==='listed_equity'?f.has('stt_paid'):true,listed:['other_fund','other'].includes(asset)&&f.has('listed'),
   new_house:num('new_house'),bonds_54ec:['house','land'].includes(asset)?num('bonds_54ec'):'0',owns_other_houses:asset!=='house'&&f.has('owns_other_houses'),source:f.get('source').trim()||'typed by me'};
  if(item.sold<item.bought)throw Error('The sale date is before the purchase date.');
  const data=structuredClone(state.data);data.sales=[...data.sales.filter(y=>y.id!==item.id),item].sort((a,b)=>a.sold.localeCompare(b.sold));if(!data.guide.sources.includes('sales'))data.guide.sources=[...data.guide.sources,'sales'];data.guide.completed=data.guide.completed.filter(k=>!['sales','finish'].includes(k));data.profile.income_complete=false;await persistData(data);dialog.close();render();});});
}
function auditHint(){
 const au=state.result?.audit;if(!au)return '';
 if(au.applies)return `<div class="explain-verdict no"><strong>A tax audit applies:</strong> ${esc(auditReasons(au))}. The return is then due by ${fmtDate(au.return_due)}, after a chartered accountant’s audit report (due by ${fmtDate(au.report_due)}). Everything else here still works, and File it gives you a CA hand-off pack.</div>`;
 if((au.missing||[]).length)return '';
 return au.turnover&&Number(au.turnover)?`<p class="field-note">Turnover ${inr(au.turnover)}: no tax audit needed${au.books?', but you must keep books of account (income or turnover above the 44AA limits)':''}.</p>`:'';
}
function residencyWizard(){
 modal('Work out your residency',`<p class="small muted">Count every day you were in India for any part of the day, from your passport stamps. The financial year is ${esc(yr().fy_label||'1 April to 31 March')}.</p><form id="res-form"><div class="form-grid">
 ${input('days_this_year','Days in India this financial year','','number','','required min="0" max="366"')}${input('days_prev4','Days in India in the 4 years before it (total)','','number','Only needed if this year is 60 days or more.','min="0" max="1461"')}
 ${select('nationality','Your nationality',[['citizen','Indian citizen'],['pio','Person of Indian origin (OCI / PIO), not a citizen'],['other','Neither']],'citizen')}
 ${select('why','If you were away this year',[['none','I live in India / none of these'],['employment','I left India this year for a job abroad (or as ship crew)'],['visit','I live abroad and came on a visit']],'none')}
 ${select('income15','Income in India (excluding foreign income) this year',[['no','₹15 lakh or less'],['yes','More than ₹15 lakh']],'no')}
 ${select('taxed','Are you taxed as a resident of another country?',[['yes','Yes'],['no','No, I am not a tax resident anywhere else']],'yes')}
 ${select('nr9','Were you a non-resident in 9 of the 10 years before this one?',[['no','No'],['yes','Yes']],'no')}
 ${input('days_prev7','Days in India in the 7 years before (total)','','number','Leave blank if you lived in India most of those years.','min="0" max="2557"')}
 </div><div id="res-out" role="status"></div><div class="form-actions"><button class="btn primary" type="submit">Work it out</button></div></form>`);
 const form=dialog.querySelector('#res-form');
 form.addEventListener('submit',async e=>{e.preventDefault();await dialogTask(async()=>{const f=new FormData(form),num=k=>String(f.get(k)||'').trim()===''?undefined:Number(f.get(k));
  const facts={days_this_year:num('days_this_year'),days_prev4:num('days_prev4')??0,citizen:f.get('nationality')==='citizen',pio:f.get('nationality')==='pio',left_for_employment:f.get('why')==='employment',visiting:f.get('why')==='visit',indian_income_over_15l:f.get('income15')==='yes',taxed_elsewhere:f.get('taxed')==='yes',nr_9_of_10:f.get('nr9')==='yes',days_prev7:num('days_prev7')??2557};
  if(!(facts.days_this_year>=0&&facts.days_this_year<=366))throw Error('Enter the days in India this year, from 0 to 366.');
  const out=await json('/api/residency',{method:'POST',body:JSON.stringify(facts)});
  const label={ROR:'Resident and ordinarily resident (ROR)',RNOR:'Resident but not ordinarily resident (RNOR)',NR:'Non-resident'}[out.status];
  dialog.querySelector('#res-out').innerHTML=`<div class="explain-verdict yes"><strong>${esc(label)}</strong><ul>${out.reasons.map(r=>`<li>${esc(r)}</li>`).join('')}</ul><button type="button" class="btn primary" id="res-use">Use this</button></div>`;
  dialog.querySelector('#res-use').addEventListener('click',()=>{const pick=document.querySelector(`#answer-residency [value="${out.status}"]`);if(pick){pick.checked=true;pick.dispatchEvent(new Event('input',{bubbles:true}));pick.dispatchEvent(new Event('change',{bubbles:true}));state.unsaved=true;}dialog.close();});});});
}
function updBlock(){
 if(state.data.profile.return_kind!=='updated')return '';
 const u=state.data.updated,up=state.result?.updated_return;
 return `<section class="explain-box" id="upd-block"><h3>Updated return (ITR-U)</h3><p>An updated return lets you add income you missed, up to 48 months after the assessment year, but it costs an extra 25% to 70% of the tax and interest (section 140B), and it can only increase your tax.</p>
 ${up&&u.reviewed?`<p><strong>To pay before filing: ${inr(up.payable)}</strong>: tax ${inr(up.tax)} + interest ${inr(up.interest)}${Number(up.fee)?` + fee ${inr(up.fee)}`:''} + additional tax ${inr(up.additional)} (${Math.round(Number(up.rate)*100)}%)${Number(up.paid)?` − already paid ${inr(up.paid)}`:''}.</p>`:'<p class="field-note">Answer a few questions first.</p>'}
 <button type="button" class="btn ${u.reviewed?'':'primary'}" data-guide="updated">${u.reviewed?'Edit ITR-U details':'Fill ITR-U details'}</button></section>`;
}
function manualUpdated(){
 const u=state.data.updated,m=k=>u[k]&&Number(u[k])?u[k]:'';
 const money=(k,label,help='')=>input('u-'+k,label,m(k),'text',help,'inputmode="decimal" placeholder="0"');
 modal('Updated return (ITR-U) details',`<form id="upd-form"><div class="form-grid">
 ${select('u-earlier','Did you file a return for this year before?',[['unknown','Choose'],['yes','Yes: original, belated or revised'],['no','No, never']],u.earlier_return)}
 </div><div id="u-earlier-box" ${u.earlier_return==='yes'?'':'hidden'}><p class="small muted">From that return’s acknowledgement / computation and your 143(1) intimation.</p><div class="form-grid">
 ${money('earlier_tax','Tax liability in it','Total tax after rebate, with cess')}${money('earlier_tax_paid','Self-assessment tax you paid with it','Not TDS or advance tax: those are entered as usual')}${money('earlier_interest_paid','Interest you paid with it')}${money('refund_received','Refund you received for it','Including the interest on the refund')}</div></div>
 <div class="form-grid">${select('u-barred','Has the department started a search, survey, assessment, reassessment or prosecution for this year, or told you it has information about you (Black Money, Benami, money-laundering laws, or from another country)?',[['unknown','Choose'],['no','No'],['yes','Yes']],u.barred)}
 ${select('u-148','Are you filing this in reply to a notice under section 148?',[['no','No'],['yes','Yes, within the time the notice gives']],u.notice_148?'yes':'no','Adds a further 10% additional tax (section 140B(3A)).')}
 ${select('u-already','Have you already filed an updated return for this year?',[['no','No'],['yes','Yes']],u.already_updated?'yes':'no')}</div>
 <p class="small muted">Self-assessment tax you have already paid towards this updated return goes under Taxes already paid, as usual.</p>
 <div class="form-actions"><button class="btn primary" type="submit">Save</button></div></form>`);
 const form=dialog.querySelector('#upd-form');
 form.querySelector('#u-earlier').addEventListener('change',e=>form.querySelector('#u-earlier-box').hidden=e.target.value!=='yes');
 form.addEventListener('submit',async e=>{e.preventDefault();await dialogTask(async()=>{const f=new FormData(form),data=structuredClone(state.data),out=data.updated;
  out.earlier_return=f.get('u-earlier');out.barred=f.get('u-barred');out.notice_148=f.get('u-148')==='yes';out.already_updated=f.get('u-already')==='yes';
  if(out.earlier_return==='unknown')throw Error('Say whether you filed a return for this year before.');if(out.barred==='unknown')throw Error('Answer the question about searches, assessments and notices.');
  for(const k of ['earlier_tax','earlier_tax_paid','earlier_interest_paid','refund_received']){const raw=out.earlier_return==='yes'?String(f.get('u-'+k)||'').trim():'';const v=raw?uiAmount(raw):0;if(!(v>=0))throw Error('Enter amounts in rupees, like 25,000.');out[k]=String(v);}
  out.reviewed=true;await persistData(data);dialog.close();render();});});
}
function alBlock(){
 const al=state.result?.schedule_al,d=state.data.al;if(!al||!(al.needed||d.reviewed))return '';
 const nr=['NR','RNOR'].includes(state.data.profile.residency);
 const fa=state.data.foreign_assets.reduce((t,x)=>t+Number(x.initial_value||0),0);
 const hints=[fa&&!nr?`Your foreign holdings (initial value in Schedule FA): ${inr(fa)}, under shares and securities.`:'',state.data.vehicles.length?`Your ${state.data.vehicles.length} goods vehicle${state.data.vehicles.length>1?'s':''}: their purchase cost goes under vehicles.`:'',state.data.profile.house_count?'Each house you own goes in as land or building, at what you paid for it including stamp duty.':''].filter(Boolean);
 return `<section class="explain-box" id="al-block"><h3>Schedule AL: what you own and owe</h3><p>Your total income is above ${inr(al.limit)}, so the return lists your assets and the loans against them on 31 March, at what you paid for them (cost), not today’s value.${nr?' As a non-resident, list only assets in India.':''}</p>
 ${d.reviewed?`<p><strong>Filled:</strong> assets ${inr(al.assets)}, liabilities ${inr(al.liabilities)}${d.properties.length?`, ${d.properties.length} land or building${d.properties.length>1?'s':''}`:''}.</p>`:'<p class="field-note">Not filled yet.</p>'}
 ${hints.length?`<ul class="small">${hints.map(h=>`<li>${esc(h)}</li>`).join('')}</ul>`:''}
 <button type="button" class="btn ${d.reviewed?'':'primary'}" data-guide="al">${d.reviewed?'Edit Schedule AL':'Fill Schedule AL'}</button></section>`;
}
function manualAl(){
 const d=state.data.al,m=k=>d[k]&&Number(d[k])?d[k]:'';
 const money=(k,label,help='')=>input('al-'+k,label,m(k),'text',help,'inputmode="decimal" placeholder="0"');
 modal('Schedule AL: assets and liabilities on 31 March',`<p class="small muted">At cost: what you paid, including stamp duty and registration for property. Leave blank what you don’t have.</p><form id="al-form">
 <h3 class="sub-question">Land and buildings</h3><div class="record-list">${d.properties.map((x,i)=>`<div><span><strong>${esc(x.description)}: ${inr(x.cost)}</strong><small>${esc([x.address,x.pin].filter(Boolean).join(' ')||'No address yet')}</small></span><button type="button" class="btn compact" data-al-prop="${esc(x.id)}">Remove</button></div>`).join('')||'<p class="muted small">None added.</p>'}</div>
 <div class="form-grid">${input('prop-desc','Add a property: what it is','','text','Like “Flat, Pune” or “Agricultural land”','maxlength="100"')}${input('prop-cost','Its cost (₹)','','text','','inputmode="decimal"')}${input('prop-address','Address','','text','Flat / house number, area, city, state','maxlength="250"')}${input('prop-pin','PIN code','','text','','inputmode="numeric" maxlength="6"')}</div>
 <h3 class="sub-question">Movable assets</h3><div class="form-grid">${money('jewellery','Jewellery, gold, silver, bullion')}${money('art','Paintings, sculptures, collections, art')}${money('vehicles','Cars, bikes, other vehicles, boats')}</div>
 <h3 class="sub-question">Money and investments</h3><div class="form-grid">${money('bank','Bank balances and all deposits','Savings, current, FDs, RDs on 31 March')}${money('shares','Shares, mutual funds, bonds, other securities','At cost, not market value')}${money('insurance','Insurance policies','Premiums paid so far, or surrender value')}${money('loans_given','Loans and advances you gave')}${money('cash','Cash in hand')}${money('firm_interest','Your share in a firm or AOP’s assets')}</div>
 <h3 class="sub-question">Liabilities</h3><div class="form-grid">${money('liabilities','Loans against these assets','Home loan, car loan, loan against shares: balance on 31 March')}</div>
 <div class="form-actions"><button class="btn primary" type="submit">Save Schedule AL</button></div></form>`);
 const form=dialog.querySelector('#al-form');
 const collect=()=>{const f=new FormData(form),data=structuredClone(state.data),out=data.al;
  for(const k of ['jewellery','art','vehicles','bank','shares','insurance','loans_given','cash','firm_interest','liabilities']){const raw=String(f.get('al-'+k)||'').trim(),v=raw?uiAmount(raw):0;if(!(v>=0))throw Error('Enter amounts in rupees, like 5,00,000.');out[k]=String(v);}
  const desc=String(f.get('prop-desc')||'').trim(),pin=String(f.get('prop-pin')||'').trim();
  if(desc||String(f.get('prop-cost')||'').trim()){const cost=uiAmount(f.get('prop-cost'));if(!desc)throw Error('Say what the property is.');if(!(cost>=0))throw Error('Enter the property’s cost.');if(pin&&!/^\d{6}$/.test(pin))throw Error('A PIN code has 6 digits.');out.properties=[...out.properties,{id:crypto.randomUUID(),description:desc,address:String(f.get('prop-address')||'').trim(),pin,cost:String(cost)}];}
  return data;};
 form.querySelectorAll('[data-al-prop]').forEach(b=>b.addEventListener('click',()=>dialogTask(async()=>{const data=collect();data.al.properties=data.al.properties.filter(x=>x.id!==b.dataset.alProp);await persistData(data);manualAl();render();})));
 form.addEventListener('submit',async e=>{e.preventDefault();await dialogTask(async()=>{const data=collect();data.al.reviewed=true;await persistData(data);dialog.close();render();});});
}
function vehiclesBlock(){
 const v=state.result?.vehicles,rows=state.data.vehicles;
 return `<h2 class="sub-question">Goods vehicles (44AE)</h2><p class="field-note">Profit is fixed per vehicle, whatever you earned: ₹1,000 per ton of gross vehicle weight a month for vehicles above 12 tons, ₹7,500 a month for the others. A part month counts as a full month. Diesel, driver, tolls, repairs and depreciation are treated as already allowed.</p>
 <div class="record-list">${rows.map((x,i)=>{const r=v?.rows?.find(y=>y.id===x.id);return `<div><span><strong>${esc(x.reg_no||'Vehicle '+(i+1))}: ${esc(String(Number(x.tons)))} tons, ${x.months} month${x.months>1?'s':''}</strong><small>${Number(x.tons)>12?'Heavy goods vehicle: ₹1,000 per ton a month':'₹7,500 a month'} · ${esc(x.holding)}${r?' · profit '+inr(r.amount):''}</small></span><button type="button" class="btn compact" data-guide="vehicle" data-id="${esc(x.id)}">Edit</button></div>`;}).join('')||'<p class="muted small">No vehicles added yet. Each vehicle’s registration certificate (RC) shows its gross vehicle weight.</p>'}</div>
 <button type="button" class="btn" data-guide="vehicle">+ Add a vehicle</button>
 ${rows.length>10?'<div class="explain-verdict no"><strong>More than 10 vehicles.</strong> 44AE is only for owners of up to 10 goods vehicles at any time in the year. Above that, profit comes from books of account (ITR-3), usually with a CA.</div>':''}
 ${v&&Number(v.deemed)?`<div class="explain-verdict ${v.lower?'no':'yes'}"><strong>Profit from your vehicles: ${inr(v.income)}.</strong> ${v.lower?`That is below the 44AE amount of ${inr(v.deemed)}, so you must keep books of account and get a tax audit (section 44AB(c)), and file ITR-3.`:`44AE amount ${inr(v.deemed)}${Number(v.income)>Number(v.deemed)?', and you declared more':''}. No books or audit needed for this part.`}</div>`:''}
 <details class="quiet-details"><summary>My real profit is different from this</summary>${amount('vehicle_profit_offered',true)}</details>`;
}
function manualVehicle(id){
 const x=state.data.vehicles.find(y=>y.id===id);
 modal(x?'Edit vehicle':'Add a goods vehicle',`<p class="small muted">One row per truck, tempo or other goods carriage you ran for hire this year. The registration certificate (RC) shows the gross vehicle weight.</p><form id="vehicle-form"><div class="form-grid">${input('reg_no','Registration number (optional)',x?.reg_no||'','text','Like MH12AB1234. The return asks for it.','maxlength="16" autocomplete="off"')}${input('tons','Gross vehicle weight, in tons',x?.tons??'','text','RC → “Gross vehicle weight” in kg ÷ 1,000. Above 12 tons is a heavy goods vehicle.','required inputmode="decimal"')}${input('months','Months you had it this year',x?.months??12,'number','Count a part month as a full month.','required min="1" max="12"')}${select('holding','How you had it',[['owned','Owned (including on a loan or hire purchase)'],['leased','Taken on lease'],['hired','Taken on hire']],x?.holding||'owned')}</div>
 <div class="form-actions">${x?`<button type="button" class="btn danger" data-guide="delete-vehicle" data-id="${esc(x.id)}">Remove this vehicle</button>`:''}<button class="btn primary" type="submit">Save</button></div></form>`);
 const form=dialog.querySelector('#vehicle-form');
 form.addEventListener('submit',async e=>{e.preventDefault();await dialogTask(async()=>{const f=new FormData(form),tons=uiAmount(f.get('tons')),months=Number(f.get('months')),reg=String(f.get('reg_no')||'').trim().toUpperCase();
  if(!(tons>0&&tons<=100))throw Error('Enter the gross vehicle weight in tons, like 16.2 (16,200 kg on the RC).');
  if(!(months>=1&&months<=12&&Number.isInteger(months)))throw Error('Enter the months, from 1 to 12.');
  if(!/^[A-Z0-9 -]*$/.test(reg))throw Error('Use only letters, numbers, spaces and hyphens in the registration number.');
  const item={id:x?.id||crypto.randomUUID(),reg_no:reg,tons:String(Math.round(tons*100)/100),months,holding:f.get('holding')};
  const data=structuredClone(state.data);data.vehicles=[...data.vehicles.filter(y=>y.id!==item.id),item];data.guide.answers.biz_kind=data.guide.answers.biz_kind==='both'?'both':(data.entries.some(e=>['business_turnover','business_cash_turnover'].includes(e.category)&&Number(e.amount))?'both':'vehicles');data.guide.completed=data.guide.completed.filter(k=>!['business','finish'].includes(k));data.profile.income_complete=false;await persistData(data);dialog.close();render();});});
}
function arrearsBlock(){
 const a=state.data.guide.answers,has=a.arrears||(state.data.arrears.length?'yes':'no'),rel=state.result?.relief_89;
 const fy=y=>`FY ${y}-${String(y+1).slice(2)}`;
 return `${answer('arrears','Did this year’s salary include arrears for earlier years?',[['no','No'],['yes','Yes: for example DA or pay-revision arrears, or a delayed increment']],has,'Arrears are pay for earlier years that reached you this year. If they pushed your tax up, you can get the extra back.')}
 <div id="arrears-details" ${has==='yes'?'':'hidden'}>
  <div class="record-list">${state.data.arrears.map(x=>`<div><span><strong>${fy(x.fy0)}: ${inr(x.amount)} of arrears</strong><small>That year’s income without them ${inr(x.income)} · ${x.regime==='new'?'new':'old'} regime</small></span><button type="button" class="btn compact" data-guide="arrear" data-id="${esc(x.id)}">Edit</button></div>`).join('')||'<p class="muted small">No years added yet. Your employer’s arrears statement says which years the arrears belong to.</p>'}</div>
  <button type="button" class="btn" data-guide="arrear">+ Add a year</button>
  ${rel&&Number(rel.computed)?`<div class="explain-verdict yes"><strong>Relief worked out: ${inr(rel.computed)}.</strong> The arrears add ${inr(Number(state.result.regimes[rel.regime].trace.find(l=>l.id==='relief_89').inputs.tax_this_year_with_arrears)-Number(state.result.regimes[rel.regime].trace.find(l=>l.id==='relief_89').inputs.tax_this_year_without_arrears))} to this year’s tax, but would have added only ${inr(rel.years.reduce((t,y)=>t+Number(y.extra),0))} in their own years.</div>`:''}
  <div class="explain-box"><h3>Form 10E, and how the relief works</h3><p>The tax law works out what the arrears would have cost in the years they belong to, and gives back the difference (section 89, Rule 21A). You claim it in the return, but <strong>only after filing Form 10E</strong> on the portal (e-File → Income Tax Forms → Form 10E). Without it the department disallows the relief.</p></div>
  ${answer('form10e','Will you file Form 10E before the return?',[['unknown','I need to decide'],['yes','Yes: I filed it or will file it first (claim the relief)'],['no','No: don’t claim the relief']],a.form10e||'unknown')}
 </div>`;
}
function manualArrear(id){
 const x=state.data.arrears.find(y=>y.id===id),now=yr().fy0,years=[];for(let y=now-1;y>=2015;y--)years.push([String(y),`FY ${y}-${String(y+1).slice(2)}`]);
 modal(x?'Edit arrears for a year':'Arrears for an earlier year',`<p class="small muted">One row per year the arrears belong to. Your employer’s arrears statement shows the split; that year’s total income is in its ITR or Form 16.</p><form id="arrear-form"><div class="form-grid">${select('fy0','Year the arrears belong to',years,String(x?.fy0||now-1))}${input('amount','Arrears for that year (₹)',x?.amount??'','text','Already included in this year’s salary.','required inputmode="decimal"')}${input('income','That year’s total income, without these arrears (₹)',x?.income??'','text','From that year’s ITR (total income) or Form 16. Use 0 if you had no taxable income.','required inputmode="decimal"')}${select('regime','Regime you used that year',[['old','Old regime'],['new','New regime (from FY 2020-21)']],x?.regime||'old')}${select('age','Your age that year',[['under60','Below 60'],['senior','60 to 79'],['super_senior','80 or above']],x?.age||state.data.profile.age||'under60')}</div>
 <div class="form-actions">${x?`<button type="button" class="btn danger" data-guide="delete-arrear" data-id="${esc(x.id)}">Remove this year</button>`:''}<button class="btn primary" type="submit">Save</button></div></form>`);
 const form=dialog.querySelector('#arrear-form');
 form.addEventListener('submit',async e=>{e.preventDefault();await dialogTask(async()=>{const f=new FormData(form),amt=uiAmount(f.get('amount')),inc=uiAmount(f.get('income'));
  if(!(amt>0))throw Error('Enter the arrears amount, like 2,00,000.');if(!(inc>=0))throw Error('Enter that year’s total income, or 0.');
  const fy0=Number(f.get('fy0'));if(f.get('regime')==='new'&&fy0<2020)throw Error('The new regime started in FY 2020-21. Choose the old regime for earlier years.');
  const item={id:x?.id||crypto.randomUUID(),fy0,amount:String(amt),income:String(inc),regime:f.get('regime'),age:f.get('age')};
  const data=structuredClone(state.data);data.arrears=[...data.arrears.filter(y=>y.id!==item.id),item].sort((a,b)=>a.fy0-b.fy0);data.guide.answers.arrears='yes';data.guide.completed=data.guide.completed.filter(k=>!['salary','finish'].includes(k));data.profile.income_complete=false;await persistData(data);dialog.close();render();});});
}
function paymentList(){return `<div class="record-list">${state.data.entries.filter(e=>['advance_tax','self_assessment'].includes(e.category)).map(e=>`<div><span><strong>${inr(e.amount)}</strong><small>${e.category==='advance_tax'?'Advance tax':'Self-assessment'} · ${e.date?fmtDate(e.date):'date missing'}</small></span><button type="button" class="btn compact" data-guide="payment" data-id="${esc(e.id)}">Edit</button></div>`).join('')}</div>`;}
function paymentAnswer(key,category){
 const saved=state.data.guide.answers[key], value=state.guide.fields[category].value;
 return saved||(value===''?'unknown':/^0(?:\.0+)?$/.test(value)?'no':'yes');
}
// A late return must use the new regime, where rent, PPF and insurance change nothing.
const lateNew=()=>state.result?.plan?.regimes?.eligible===false&&!state.data.profile.old_election_confirmed;
function parkedNotice(ticked=[]){
 const keys=Object.keys(state.data.guide.parked||{}).filter(k=>!ticked.includes(k));
 const paid=Number(state.guide.fields.tds?.value||0),took=keys.some(k=>['salary','freelance','interest','crypto','trading','india','other','property'].includes(k));
 return keys.length?`<div class="gentle-note"><strong>Set aside, excluded from this estimate:</strong> ${keys.map(k=>{const rows=(state.data.guide.parked[k].entries||[]).filter(x=>Number(x.amount));return esc(names[k])+(rows.length?` (${rows.map(x=>`${esc(state.guide.fields[x.category]?.label||x.label||x.category).replace(/ \(.*\)$/,'')} ${Number(x.amount)<0?'− ':''}${inr(Math.abs(Number(x.amount)))}`).join('; ')})`:'');}).join(', ')}. Tick the income type again to bring them back. <button type="button" class="text-button" data-guide="jump" data-key="sources" data-to="income-list">Change income types</button>${paid&&took?`<br><strong>Check the tax deducted.</strong> It is still ${inr(paid)}. If part of it was taken from the income you set aside, take that part out too. <button type="button" class="text-button" data-guide="jump" data-key="payments">Taxes already paid</button>`:''}</div>`:'';
}
function form67Explainer(){
 const f=state.result?.plan?.ftc;
 return `<div class="explain-box"><h3>What is Form 67, and do I need it?</h3><p>When a US company pays you a dividend, the US keeps about 25% as tax. India taxes the same dividend again. <strong>Form 67</strong> is how you ask India to count the US tax, so the same income is not taxed twice.</p><ul><li><strong>Who files it:</strong> you, on incometax.gov.in → e-File → Income Tax Forms → File Income Tax Forms → Form 67. Your broker does not file it for you.</li><li><strong>When:</strong> before you submit the ITR if you can.${yr().act==='2025'?'':` The last date is 31 March ${Number(yr().fy1)+1}, if the return itself was filed by 31 December ${yr().fy1}. If you have already filed, file the form now and then revise the return to claim the credit.`}</li><li><strong>What goes in it:</strong> the dividend and the US tax, in rupees. INDmoney’s consolidated tax report has a ready “Form 67” sheet. Otherwise use <strong>Form 1042-S</strong>, the US tax slip from your US broker (box 2: dividend, box 7a: US tax); you attach it as proof.</li><li><strong>How much you get back:</strong> at most the Indian tax on that same dividend. If India taxes it at nothing (for example because the ₹12 lakh rebate covers your income), there is nothing to get back.</li></ul>${f?`<p class="explain-verdict ${f.worth_it?'yes':'no'}"><strong>On your figures:</strong> ${esc(f.advice)}</p>`:''}</div>`;
}
function foreignCreditHint(){
 const tax=state.result.regimes.new.annual_tax;
 return /^0(?:\.0+)?$/.test(String(tax))?'Your estimated Indian income tax is ₹0, so there is no Indian tax to reduce with an overseas-tax credit. India does not refund tax paid to another country.':'You don’t have to calculate foreign-tax relief to continue. Tax taken abroad is kept separately; the estimate subtracts only an already-reviewed credit. Until that review is done, the balance may be higher than the final amount.';
}
function stepsKey(){return 'itr-steps-'+state.data.profile.id;}
function doneSteps(){try{return JSON.parse(localStorage.getItem(stepsKey())||'[]');}catch{return [];}}
function fmtDate(iso){return iso?new Date(iso+'T00:00:00').toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'}):'';}
function auditReasons(au){const t=(au.reasons||[]).join('; ');return t.charAt(0).toUpperCase()+t.slice(1);}
function linkify(text){return text.replace(/(https:\/\/www\.incometax\.gov\.in\/iec\/foportal\/)/g,'<a href="$1" target="_blank" rel="noreferrer">incometax.gov.in ↗</a>');}
function deadlineCard(compact){
 const d=state.result?.plan?.deadline;if(!d)return '';
 const tone=d.stage==='on_time'||d.stage==='filed'?'ok':['belated','revised'].includes(d.stage)?'warn':'danger',t=d.if_filed_today;
 const days=d.days_left===null?'':`<span class="deadline-days">${d.days_left} day${d.days_left===1?'':'s'} left</span>`;
 const today=t?`<p>If you file today (${fmtDate(t.filing_date)}): late fee <strong>${inr(t.fees)}</strong>, interest <strong>${inr(t.interest)}</strong>. ${String(t.estimated_balance).startsWith('-')?'Estimated refund':'Estimated amount to pay'}: <strong>${inr(String(t.estimated_balance).replace(/^-/,''))}</strong>.</p>`:'';
 const body=`${today}${d.consequences.length?`<ul>${d.consequences.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`:''}${d.notes.map(x=>`<p class="deadline-note">${esc(x)}</p>`).join('')}`;
 const more=today||d.consequences.length||d.notes.length;
 if(compact)return `<details class="deadline-card compact ${tone}" ${tone==='danger'?'open':''}><summary><span class="deadline-dot" aria-hidden="true"></span><strong>${esc(d.headline)}</strong>${days}</summary>${more?`<div class="deadline-body">${body}<button class="text-button" data-guide="file">What this means and how to file</button></div>`:''}</details>`;
 return `<section class="deadline-card ${tone}" aria-label="Filing deadline"><div class="deadline-top"><strong>${esc(d.headline)}</strong>${days}</div>${body}</section>`;
}
function advanceView(compact){
 const a=state.result?.plan?.advance;if(!a)return '';
 if(!a.needed)return compact?'':`<section class="advance-plan calm" aria-labelledby="adv-title"><h2 id="adv-title">Advance tax for ${esc(a.year)}</h2><p>${esc(a.reason)}</p></section>`;
 const nx=a.next,days=d=>d===0?'today':`${d} day${d===1?'':'s'} left`;
 const head=nx?`<div class="advance-next"><span>Pay by <strong>${fmtDate(nx.due)}</strong> · ${days(nx.days_left)}</span><b>${inr(nx.pay)}</b>${Number(nx.interest)?`<small>Paying on time avoids about ${inr(nx.interest)} of interest (section ${esc(a.sections.c)}).</small>`:''}</div>`:`<div class="advance-next"><b>All instalments paid</b></div>`;
 if(compact)return `<section class="advance-plan compact" aria-label="Advance tax"><div><p class="eyebrow">Advance tax · ${esc(a.year)}</p>${head}</div><button class="btn compact" data-guide="advance">See the plan</button></section>`;
 const pct=Number(a.assessed)?Math.min(100,Math.round(Number(a.paid_total)/Number(a.assessed)*100)):0,label={done:'Paid',missed:'Missed',next:'Pay next',later:'Later'};
 return `<section class="advance-plan" id="advance-plan" aria-labelledby="adv-title"><div class="section-head"><h2 id="adv-title">Advance tax for ${esc(a.year)}</h2><span class="muted small">${inr(a.paid_total)} of ${inr(a.assessed)} paid</span></div>
 <p class="field-note">Tax for the year ${inr(a.annual_tax)}${Number(a.foreign_credit)?` − foreign-tax credit ${inr(a.foreign_credit)}`:''} − TDS / TCS ${inr(a.tds_tcs)} = <strong>${inr(a.assessed)}</strong>, paid in instalments during the year${a.presumptive?' (one instalment for presumptive income)':''}.</p>
 ${head}
 <div class="progress-track" role="progressbar" aria-label="Advance tax paid" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}"><i style="width:${pct}%"></i></div>
 <div class="table-wrap"><table class="advance-table"><thead><tr><th>Due by</th><th class="numeric">Share of the year</th><th class="numeric">Total due by then</th><th class="numeric">Left to pay by then</th><th>Status</th></tr></thead><tbody>${a.instalments.map(r=>`<tr class="adv-${r.status}"><td>${fmtDate(r.due)}</td><td class="numeric">${Math.round(Number(r.share)*100)}%</td><td class="numeric">${inr(r.target)}</td><td class="numeric">${r.status==='missed'||r.status==='done'?'—':inr(r.pay)}</td><td><span class="adv-pill ${r.status}">${label[r.status]}</span>${Number(r.interest)?`<small>${r.status==='missed'?'Interest charged':'Interest if missed'}: ${inr(r.interest)}</small>`:''}</td></tr>`).join('')}</tbody></table></div>
 ${Number(a.missed_interest)?`<p class="field-note">Interest for the missed instalment${a.instalments.filter(r=>r.status==='missed').length>1?'s':''} (about ${inr(a.missed_interest)}) is fixed now. Paying the rest on time keeps it from growing.</p>`:''}
 ${Number(a.interest_234b)?`<p class="field-note">If less than 90% is paid by 31 March, section ${esc(a.sections.b)} adds about <strong>${inr(a.interest_234b)}</strong> (1% a month from April until you file by ${fmtDate(a.due_date)}).</p>`:''}
 <div class="gentle-note"><strong>How to pay:</strong> ${esc(a.pay_how)} <button type="button" class="text-button" data-guide="jump" data-key="payments">Add a payment</button></div>
 <ul class="advance-notes">${a.notes.map(n=>`<li>${esc(n)}</li>`).join('')}</ul></section>`;
}
function savingsView(){
 const ideas=state.result?.plan?.savings||[];if(!ideas.length)return '';
 const groups=[['this_return','For this return'],['next_year','For next time: too late for this return'],['info','Good to know']];
 const now=ideas.filter(i=>i.horizon==='this_return'&&Number(i.saving||0)>0).reduce((t,i)=>t+Number(i.saving),0);
 return `<section class="savings" aria-labelledby="savings-title"><div class="section-head"><h2 id="savings-title">Ways to save tax</h2><span class="muted small">${ideas.length} idea${ideas.length===1?'':'s'}${now?`. ${inr(now)} of it for this return`:''}</span></div>${groups.map(([k,label])=>{const list=ideas.filter(i=>i.horizon===k);return list.length?`<h3>${label}</h3>${list.map(i=>`<details class="idea"><summary><span class="idea-title">${esc(i.title)}</span>${i.saving&&Number(i.saving)>0?`<span class="idea-saving">${k==='next_year'?'up to ':''}${inr(i.saving)}</span>`:''}</summary><p>${esc(i.detail)}</p>${i.caution?`<p class="idea-caution">${esc(i.caution)}</p>`:''}</details>`).join('')}`:'';}).join('')}<p class="field-note">Each amount comes from re-running this app’s calculation with that one change. Check the idea applies to you before acting. This is not investment advice.</p></section>`;
}
// to-do text → [step, field to land on]
const todoTargets=[
 [/foreign-account\/equity records|Schedule FA/,'assets','#answer-assets_reviewed'],
 [/INR conversion of foreign/,'foreign','#answer-fx_reviewed'],
 [/foreign withholding|Form 67|Foreign tax was withheld|foreign-tax credit|claim it back/,'foreign','#answer-form67'],
 [/Brought-forward losses count only/,'losses','#answer-bf_on_time'],
 [/^Say where you lived/,'sources','#answer-residency'],
 [/^(Tick that all|Do the final checks)/,'finish','[name=income_complete]'],
 [/^Tick that you checked/,'finish','[name=income_complete]'],
 [/^Check the tax deducted/,'payments','#amount-tds'],
 [/^Confirm audit/,'finish','#answer-audit'],
 [/Schedule AL/,'finish','#al-block .btn'],
 [/updated-return \(ITR-U\) details|updated return for this year can only|updated return must increase|cannot reduce the tax/,'finish','#upd-block .btn'],
 [/goods vehicles|goods-vehicle profit/,'business','#vehicle-box .btn'],
 [/^Say whether you have to file/,'finish','#answer-filing_required'],
 [/The filing date|calculation date|original-return date|belated-return window|revised-return window/,'finish','#answer-filing_date'],
 [/old regime, but it can only/,'finish','#answer-regime'],
 [/advance-tax \/ self-assessment challans|self-assessment payments must be split/,'payments','#answer-extra_payments'],
 [/44ADA requires|selected 44ADA eligibility|Cash receipts cannot exceed/,'freelance','#answer-eligible'],
 [/Review expenses, depreciation/,'freelance','#answer-expenses_reviewed'],
 [/HRA, salary and rent must cover/,'deductions','#answer-hra_same_period'],
 [/landlord relationship/,'deductions','#answer-landlord'],
 [/does not calculate, so check it/,'other','#answer-other_description'],
 [/outside this income year|31 Jan 2018|improvement was made|54EC bonds are limited/,'sales','.sale-list'],
];
function todoKey(text){
 const named=text.match(/^Finish the questions in: (.+)\.$/);
 let key=named?Object.keys(names).find(k=>names[k]===named[1]||state.guide.sources.find(x=>x.id===k)?.label===named[1]):null;
 if(!key)key=todoTargets.find(([re])=>re.test(text))?.[1]||null;
 return key&&state.guide.steps.includes(key)?key:null;
}
let focusTodo=null;
function applyFocus(){
 if(!focusTodo||screen!=='questions')return;
 const form=document.querySelector('#guide-form');if(!form)return;
 const visible=el=>el&&!el.closest('[hidden]');
 let el=null;const hit=todoTargets.find(([re])=>re.test(focusTodo));
 if(hit)el=form.querySelector(hit[2]);
 if(!visible(el))el=[...form.querySelectorAll('fieldset[data-open]')].find(x=>visible(x)&&!x.querySelector('input:checked'))?.querySelector('input')||[...form.querySelectorAll('select,input[type=radio]:checked')].find(x=>visible(x)&&['unknown','unconfirmed','UNCONFIRMED'].includes(x.value))||[...form.querySelectorAll('.amount-input input:not([readonly])')].find(x=>visible(x)&&!x.value.trim())||[...form.querySelectorAll('.final-checks input[type=checkbox]')].find(x=>!x.checked)||null;
 if(!el)return;
 let d=el.closest('details');while(d){d.open=true;d=d.parentElement?.closest('details');}
 document.querySelectorAll('[id^=holdings-followup],#bf-details,#tds-details,#tcs-details,#payment-records,#credit-working').forEach(x=>{if(x.contains(el))x.hidden=false;});
 const box=el.closest('.question-field,.amount-field,.final-checks,.check,.record-list')||el;
 box.classList.add('focus-pulse');
 setTimeout(()=>{box.scrollIntoView({block:'center',behavior:'smooth'});(el.matches('fieldset')?el.querySelector(':checked,input'):el)?.focus({preventScroll:true});},60);
}
function todoJump(text){const key=todoKey(text);return key?` <button type="button" class="text-button" data-guide="jump" data-key="${key}" data-todo="${esc(text)}">Go there</button>`:'';}
function regimeView(){
 const c=state.result?.plan?.regimes;if(!c)return '';
 const chosen=c.chosen,card=(k,label)=>`<div class="regime-card ${c.cheaper===k?'win':''} ${chosen===k?'chosen':''}"><span class="regime-name">${label}</span><strong style="--len:${inr(k==='new'?c.new_tax:c.old_tax).length}">${inr(k==='new'?c.new_tax:c.old_tax)}</strong><small>tax for the year</small>${c.cheaper===k&&c.eligible?`<em class="regime-tag win">Saves ${inr(c.difference)}</em>`:''}${chosen===k?'<em class="regime-tag chosen">Your return</em>':''}</div>`;
 let verdict;
 if(c.cheaper==='same')verdict='Both regimes cost the same on your figures. The new regime needs no proofs, so it is the simpler choice.';
 else if(c.cheaper==='new')verdict=`The <strong>new regime</strong> is cheaper by <strong>${inr(c.difference)}</strong>. `+(c.impossible?'Even with more deductions, the old regime would not catch up.':c.break_even?`The old regime would only win with about <strong>${inr(c.break_even)}</strong> more in deductions than you entered.`:'');
 else verdict=`The <strong>old regime</strong> is cheaper by <strong>${inr(c.difference)}</strong>. `+(c.eligible?(chosen==='old'?'Your return already uses it.':`To use it: ${esc(c.how)}`):esc(c.how));
 if(!c.eligible&&chosen==='new')return `<section class="regime-compare" aria-labelledby="regime-title"><h2 id="regime-title">You file under the new regime</h2><p>${lateReturn()?'A return filed after the due date cannot use the old one. So the rent you pay, PPF and health insurance do not change your tax this year.':esc(c.how)}</p><p>${c.cheaper==='old'?`Filed on time, the old regime would have cost ${inr(c.difference)} less on these figures.`:c.impossible?'You lose nothing by this: the new regime is cheaper for you whatever deductions you have.':c.break_even?`You probably lose nothing by this: the old regime would be cheaper only with about ${inr(c.break_even)} more in deductions than you entered.`:''}</p><details class="quiet-details" ${c.deductions_entered?'open':''}><summary>See what the old regime would have cost</summary><div class="regime-cards">${card('new','New regime')}${card('old','Old regime')}</div>${c.deductions_entered?rentNote(c)+oldItems(c):'<p>This uses none of your deductions yet, so it is a rough guide. <button class="text-button" data-guide="compare">Add my deductions</button></p>'}</details></section>`;
 return `<section class="regime-compare" aria-labelledby="regime-title"><div class="section-head"><h2 id="regime-title">Old vs new regime</h2>${chosen!==c.cheaper&&c.cheaper!=='same'&&c.eligible?`<button class="text-button" data-guide="jump" data-key="finish">Switch to the ${c.cheaper} regime</button>`:''}</div>
 <div class="regime-cards">${card('new','New regime')}${card('old','Old regime')}</div>
 <p class="regime-verdict">${verdict}</p>
 ${!c.deductions_entered?`<div class="gentle-note">The old-regime figure uses no deductions yet, so it is only a rough guide. <button class="text-button" data-guide="compare">Add my deductions (HRA, 80C, home loan…)</button></div>`:''}
 ${rentNote(c)}${oldItems(c)}
 </section>`;
}
const lateReturn=()=>['belated','updated_only'].includes(state.result?.plan?.deadline?.stage)||state.data.profile.return_kind==='belated';
const rentNote=c=>c.rent_note?`<div class="gentle-note warn"><strong>${esc(c.rent_note.split('. ')[0])}.</strong> ${esc(c.rent_note.split('. ').slice(1).join('. '))} <button class="text-button" data-guide="jump" data-key="deductions">Go to my deductions</button></div>`:'';
function oldItems(c){
 return `${c.old_items.length?`<details class="quiet-details"><summary>What the old regime gives you (${inr(c.old_total)})</summary><ul class="regime-items">${c.old_items.map(i=>`<li><span>${esc(i.label)}${i.note?`<small>${esc(i.note)}</small>`:''}</span><b>${inr(i.amount)}</b></li>`).join('')}</ul><p class="field-note">In return the new regime gives a bigger standard deduction (₹75,000 vs ₹50,000) and lower slab rates${Number(state.result.regimes.new.total_income)<=1200000?', and no tax at all up to ₹12 lakh of income (₹5 lakh in the old regime)':''}.</p></details>`:''}`;
}
function checksView(){
 const r=state.result,actions=r.actions||r.blockers,cautions=r.cautions||[];
 return `${actions.length?`<section class="checks-todo" id="todo" aria-labelledby="todo-title"><h2 id="todo-title">To do before filing (${actions.length})</h2><p class="field-note">Each of these can change your figures.</p><ol>${actions.map(x=>`<li><span>${esc(x)}</span>${todoJump(x)}</li>`).join('')}</ol></section>`:''}${cautions.length?`<details class="quiet-details review-details"><summary>Good to know (${cautions.length})</summary><p>These are limits of this app or of the tax rules’ review status, not something you did wrong. The portal’s own computation is the final word.</p><ul>${cautions.map(x=>`<li>${esc(x)}</li>`).join('')}</ul></details>`:''}`;
}
async function copyText(text){
 try{await navigator.clipboard.writeText(text);return true;}catch{}
 // Fallback for browsers that block the clipboard API: copy from a hidden text box.
 const t=document.createElement('textarea');t.value=text;t.setAttribute('readonly','');t.style.position='fixed';t.style.opacity='0';document.body.appendChild(t);t.select();
 let ok=false;try{ok=document.execCommand('copy');}catch{}t.remove();return ok;
}
function portalTicks(){try{return new Set(JSON.parse(localStorage.getItem('itr-portal-'+state.data.profile.id)||'[]'));}catch{return new Set();}}
function draftFileCard(){
 const d=state.result?.plan?.draft_file;if(!d?.ready)return '';
 return `<section class="draft-file" aria-labelledby="df-title"><div><h2 id="df-title">Quicker on a computer: let a file do the typing</h2><p>On a phone, or if you would rather type, go on to “Fill the portal” below.</p><ol><li>Make a file of this return here.</li><li>Open it in the department’s free program for Windows and Mac, the <strong>Common Offline Utility</strong>. <a href="https://www.incometax.gov.in/iec/foportal/downloads/income-tax-returns" target="_blank" rel="noreferrer">Get it here</a>.</li><li>It fills in the form. You check it and file from there.</li></ol></div><button class="btn primary" data-guide="draft-file">Make my return file</button></section>`;
}
function openDraftFile(){
 const d=state.result.plan.draft_file;
 modal('Make my return file',`<p>The department’s tool needs these three details inside the file. They are used once, for this file only, and are not saved.</p><form id="draft-file-form"><div class="form-grid">${input('first_name','First name','','text','As on your PAN card. Leave blank if you have only one name.','maxlength="25" autocomplete="off"')}${input('middle_name','Middle name (optional)','','text','','maxlength="25" autocomplete="off"')}${input('last_name','Last name','','text','As on your PAN card.','required maxlength="75" autocomplete="off"')}${input('pan','PAN','','text','Ten letters and numbers.','required maxlength="10" autocomplete="off" autocapitalize="characters" spellcheck="false"')}${input('dob','Date of birth','','date','','required min="1900-01-01" max="2026-03-31"')}</div>
 ${d.gain?`<h3>Your share and fund sales</h3><p class="small muted">Your long-term gain is ${inr(d.gain)}. The return also asks for the sale value.</p><div class="form-grid">${input('ltcg_sale_value','Total sale value (₹)',d.sale_value?moneyInput(String(d.sale_value)):'','text','From your broker’s tax report: the long-term sales total.','required inputmode="decimal"')}</div>`:''}
 ${d.salary&&d.tds?`<h3>Your employer’s TDS (optional)</h3><p class="small muted">Fill all three and the tool shows this tax as paid. Otherwise you add it there. All three are on Form 16.</p><div class="form-grid">${input('employer_name','Employer’s name','','text','','maxlength="125" autocomplete="off"')}${input('employer_tan','Employer’s TAN','','text','Four letters, five numbers, one letter.','maxlength="10" autocomplete="off" spellcheck="false"')}${input('employer_tds','Tax this employer deducted (₹)','','text',`Up to ${inr(d.tds)}, the TDS you entered.`,'inputmode="decimal"')}</div>`:''}
 <div class="form-actions"><button type="button" class="btn" data-action="close">Cancel</button><button class="btn primary">Make the file</button></div></form>`);
 dialog.querySelector('form').addEventListener('submit',async e=>{e.preventDefault();await dialogTask(async()=>{
  const f=new FormData(e.target),filer={};for(const [k,v] of f)if(String(v).trim())filer[k]=/_value$|_tds$/.test(k)?String(v).replace(/[₹,\s]/g,''):String(v).trim();
  const some=['employer_name','employer_tan','employer_tds'].filter(k=>filer[k]);if(some.length&&some.length<3)throw Error('Fill all three employer boxes, or leave all three blank.');
  if(!/^[a-z]{3}p[a-z]\d{4}[a-z]$/i.test(filer.pan||''))throw Error('Check the PAN. A person’s PAN looks like ABCPD1234E: the fourth letter is P.');
  if(filer.employer_tan&&!/^[a-z]{4}\d{5}[a-z]$/i.test(filer.employer_tan))throw Error('Check the TAN. It looks like DELA12345B.');
  const made=await json('/api/draft-file',{method:'POST',body:JSON.stringify({data:state.data,filer})});
  const url=URL.createObjectURL(new Blob([JSON.stringify(made.file)],{type:'application/json'})),a=document.createElement('a');a.href=url;a.download=made.filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
  draftFileNext(made);
 });});
}
function draftFileNext(made){
 const x=made.expect;
 modal('Your file is downloaded',`<p><strong>${esc(made.filename)}</strong> is in your downloads. It holds your PAN and income, so delete it once you have filed.</p>
 <ol class="draft-steps"><li>On a Windows or Mac computer, get the <strong>Common Offline Utility (ITR-1 to ITR-4)</strong> for AY 2026-27 from <a href="https://www.incometax.gov.in/iec/foportal/downloads/income-tax-returns" target="_blank" rel="noreferrer">the department’s downloads page</a>, open it and press Continue.</li><li>Choose <strong>File Return</strong>, then <strong>Import draft ITR filled in Online mode or import JSON…</strong>, and attach the file. This replaces any draft the tool has saved for your PAN.</li><li>Add what the file cannot carry:<ul>${made.todo.map(t=>`<li><strong>${esc(t.title)}${t.amount?` · ${inr(t.amount)}`:''}</strong><small>${esc(t.where)}</small></li>`).join('')}</ul></li><li>Open each section, check it and press Confirm. Then compare:<ul><li>Total income <strong>${inr(x.total_income)}</strong></li><li>Tax with cess <strong>${inr(x.tax)}</strong></li><li>${Number(x.balance)<0?'Refund':'Amount to pay'} <strong>${inr(String(x.balance).replace('-',''))}</strong> once all tax paid is added</li></ul></li></ol>
 <p class="field-note">Interest can differ by a few rupees. If anything else differs, go by the tool and check your entries. The file can’t be uploaded to the portal directly.</p><div class="form-actions"><button class="btn primary" data-action="close">Done</button></div>`);
}
// What the portal wants that is on paper and not in this app. Better known before starting than half-way through.
function gatherList(){
 const list=state.result?.plan?.gather||[];
 return list.length?`<div class="gather"><h3>Have these open first</h3><ul>${list.map(x=>`<li>${esc(x)}</li>`).join('')}</ul></div>`:'';
}
// One line of the portal's own table: each figure is a button that copies it. A figure with nothing to copy is only shown.
const cellView=(name,c)=>c.show===''?'':c.copy===''?`<span class="pf-cell"><small>${esc(name)}</small><b>${esc(c.show)}</b></span>`:`<button type="button" class="pf-cell" data-cell="${esc(c.copy)}" aria-label="Copy ${esc(name)}: ${esc(c.show)}"><small>${esc(name)}</small><b>${esc(c.show)}</b></button>`;
function linesView(t){
 const line=(r,i)=>`<li>${t.rows.length>1?`<span class="pf-n">${i+1}</span>`:''}<div class="pf-cells">${r.map((c,k)=>cellView(t.columns[k],c)).join('')}</div></li>`,first=6;
 const cls=`class="pf-lines ${t.rows.length>1?'many':''}" style="--n:${t.columns.length}"`;
 return `<ol ${cls}>${t.rows.slice(0,first).map(line).join('')}</ol>${t.rows.length>first?`<details class="quiet-details"><summary>The other ${t.rows.length-first}</summary><ol ${cls}>${t.rows.slice(first).map((r,i)=>line(r,i+first)).join('')}</ol></details>`:''}`;
}
const YEAR_END={cash:['Cash in hand','Notes and coins you kept for this work.'],bank:['Bank balance','In the accounts you use for this work.'],debtors:['Money customers still owed you','Bills you had sent that were not paid yet.'],creditors:['Money you still owed','Bills for this work that you had not paid yet.'],stock:['Goods not yet sold','At what they cost you.']};
const yearEndLink=()=>state.result?.plan?.year_end?.length?`<p class="gentle-note"><strong>The form also asks how things stood on 31 March:</strong> cash, money owed to you, and money you owed. It changes no tax. <button type="button" class="text-button" data-guide="year-end">${Object.values(state.data.year_end||{}).some(v=>v!==null)?'Change these figures':'Add them now'}</button> or later, in File it.</p>`:'';
function openYearEnd(){
 const ask=state.result.plan.year_end,have=state.data.year_end||{};
 modal(`On 31 March ${esc(yr().fy1)}`,`<p>The return asks for these. Your tax does not change. Type 0 where there was nothing.</p><form id="year-end-form"><div class="form-grid">${ask.map(k=>input(k,YEAR_END[k][0]+' (₹)',have[k]===null||have[k]===undefined?'':moneyInput(String(have[k]).replace(/\.0+$/,'')),'text',YEAR_END[k][1],'inputmode="decimal" autocomplete="off"')).join('')}</div><div class="form-actions"><button type="button" class="btn" data-action="close">Cancel</button><button class="btn primary">Save these figures</button></div></form>`);
 dialog.querySelector('form').addEventListener('submit',async e=>{e.preventDefault();await dialogTask(async()=>{
  const f=new FormData(e.target),data=structuredClone(state.data);data.year_end={...(data.year_end||{})};
  for(const k of ask){const raw=String(f.get(k)||'').trim(),v=uiAmount(raw);if(raw&&!(v>=0))throw Error(`${YEAR_END[k][0]}: type a number, like 25,000, or 0.`);data.year_end[k]=raw?String(v):null;}
  await persistData(data);dialog.close();const y=window.scrollY;render();window.scrollTo({top:y,behavior:'instant'});
 });});
}
function portalValues(){
 const rows=state.result?.plan?.portal_values||[];if(!rows.length)return '';
 const form=String(state.result.form).replace(' candidate',''),ticks=portalTicks();
 const sections=[...new Set(rows.map(r=>r.section))];
 const todo=rows.filter(r=>r.source!=='check'),done=todo.filter(r=>ticks.has(r.key)).length;
 const choice=r=>!!r.text&&/^(Yes|No)\b/.test(r.text);
 const badge={prefilled:['pre','Already filled: check it'],type:['type','Type this'],check:['chk','Worked out by the portal: compare']};
 const value=r=>r.text?esc(r.text):(String(r.amount).startsWith('-')?'−'+inr(String(r.amount).slice(1)):inr(r.amount));
 const plain=r=>r.text?r.text.split(' ')[0]:String(r.amount).replace(/\.0+$/,'');
 return `<section class="portal-fill" aria-labelledby="pf-title"><div class="section-head"><h2 id="pf-title">Fill the portal (${esc(form)})</h2><span class="muted small">${done} of ${todo.length} ticked</span></div>
 <p class="field-note">In the order the portal asks. Copy each number and tick it once it is there.${rows.some(r=>r.table)?' In a line of figures, press a figure to copy it.':''} ${rows.length>todo.length?`The ${rows.length-todo.length===1?'one line':(rows.length-todo.length)+' lines'} without a box ${rows.length-todo.length===1?'is':'are'} worked out by the portal: only compare ${rows.length-todo.length===1?'it':'them'}.`:''}</p>${gatherList()}
 <div class="progress-track pf-track" role="progressbar" aria-label="Values entered" aria-valuemin="0" aria-valuemax="${todo.length}" aria-valuenow="${done}"><i style="width:${todo.length?Math.round(done/todo.length*100):0}%"></i></div>
 ${sections.map((sec,i)=>`<div class="pf-section"><h3><span class="pf-num">${i+1}</span>${esc(sec)}</h3><ul class="pf-rows">${rows.filter(r=>r.section===sec).map(r=>`<li class="pf-row ${r.source} ${r.table?'lines':''} ${ticks.has(r.key)?'ticked':''}">${r.source==='check'?'<span class="pf-tick-spacer"></span>':`<input type="checkbox" class="pf-tick" id="pf-${esc(r.key)}" data-pf="${esc(r.key)}" ${ticks.has(r.key)?'checked':''} aria-label="Entered: ${esc(r.item)}">`}<${r.source==='check'?'div':'label'} class="pf-what" ${r.source==='check'?'':`for="pf-${esc(r.key)}"`}><strong>${esc(r.item)}</strong><small>${esc(r.schedule)}${r.note?' · '+esc(r.note):''}</small><span class="pf-badge ${badge[r.source][0]}">${choice(r)?'Choose this':badge[r.source][1]}</span></${r.source==='check'?'div':'label'}>${r.table?`<div class="pf-table">${linesView(r.table)}${r.action==='year-end'?'<button type="button" class="text-button" data-guide="year-end">Change these figures</button>':''}</div>`:r.action==='year-end'?'<div class="pf-value"><button type="button" class="btn compact" data-guide="year-end">Enter these figures</button></div>':`<div class="pf-value"><span>${value(r)}</span>${r.text?'':`<button type="button" class="pf-copy" data-copy="${esc(plain(r))}" aria-label="Copy ${esc(r.item)}" >Copy</button>`}</div>`}</li>`).join('')}</ul></div>`).join('')}
 </section>`;
}
const dueRules=[['nonbusiness_due','Due date · no business income (ITR-1/2)'],['business_due','Due date · business / profession, no audit (ITR-3/4)'],['audit_due','Due date · tax audit cases'],['belated_end','Last date for belated return'],['revised_end','Last date for revised return']];
function rulesValue(v){return Array.isArray(v)?v.map(r=>Array.isArray(r)?r.map(x=>x??'above').join(' @ '):r).join('; '):String(v);}
async function openRulesUpdate(){
 const period=state.data.profile.period,info=await json('/api/rules-update/'+period);
 const current=Object.fromEntries(info.rules.map(r=>[r.id,r]));
 const applied=info.history.filter(h=>h.action==='apply'&&!info.history.some(u=>u.action==='undo'&&u.backup===h.backup));
 modal('Tax rules & updates',`<p>This return uses the rules for <strong>${esc(info.label)}</strong>, last checked on ${fmtDate(info.last_source_review)}. You don’t need to do anything here.</p>
 <p class="field-note">A new version of KhudTaxBharo brings new rules with it. If the government changes something in between, you can add the change yourself.</p>
 <details class="quiet-details"><summary>Add a change myself</summary><p class="field-note">When the government changes something (for example, extends a due date or changes a limit), load the update here. You see exactly what changes and how it affects the test cases before anything is saved. Every change is backed up and can be undone.</p>
 <h3>Quick update: a due-date extension</h3>
 <form id="rules-quick"><div class="field"><label for="rq-rule">Which date</label><select id="rq-rule" name="rule">${dueRules.map(([k,l])=>`<option value="${k}">${esc(l)} — now ${esc(current[k]?.value||'')}</option>`).join('')}</select></div>
 <div class="field"><label for="rq-date">New date</label><input id="rq-date" name="value" type="date" required></div>
 <div class="field"><label for="rq-title">What changed</label><input id="rq-title" name="title" required maxlength="200" placeholder="For example: CBDT Circular 12/2026 extends ITR-3 due date"></div>
 <div class="field"><label for="rq-src">Link to the official notification / circular</label><input id="rq-src" name="source" type="url" required placeholder="https://incometaxindia.gov.in/..."></div>
 <div class="form-actions"><button class="btn primary" type="submit">Preview this change</button></div></form>
 <h3>Load an update file</h3><p class="field-note">An update file (format ${esc(info.format)}) can change any rule: slabs, rebate, limits, rates. See rules/updates/EXAMPLE-due-date-extension.json. The rules here are version ${esc(info.version)} (${esc(info.status)}).</p>
 <input type="file" id="rules-file" accept=".json,application/json">
 <div id="rules-preview"></div></details>
 <details class="quiet-details"><summary>Update history (${info.history.length})</summary>${info.history.length?`<ul>${info.history.slice().reverse().map(h=>`<li>${esc(h.applied_at)} · ${esc(h.title)}${h.changes?` <small>(${h.changes.map(c=>esc(c.id)).join(', ')})</small>`:''}</li>`).join('')}</ul>`:'<p>No updates applied yet.</p>'}${applied.length?`<button class="btn" type="button" id="rules-undo">Undo “${esc(applied[applied.length-1].title)}”</button>`:''}</details>
 <details class="quiet-details"><summary>All current rule values (${info.rules.length})</summary><div class="table-wrap"><table><tbody>${info.rules.map(r=>`<tr><td><code>${esc(r.id)}</code><br><small>${esc(r.legal_1961)}</small></td><td>${esc(rulesValue(r.value))}</td><td><small>${esc(r.status)}</small></td></tr>`).join('')}</tbody></table></div></details>`);
 const box=dialog.querySelector('#rules-preview');
 const show=async upd=>{
  const pv=await json('/api/rules-update/preview',{method:'POST',body:JSON.stringify(upd)});
  box.innerHTML=`<div class="rules-preview"><h3>Preview: ${esc(pv.title)}</h3><p class="field-note">Source: <a href="${esc(pv.source_url)}" target="_blank" rel="noreferrer">${esc(pv.source_url)}</a>${pv.official_source?'':' <strong>— not an official government site</strong>'}</p><div class="table-wrap"><table><thead><tr><th>Rule</th><th>Now</th><th>After</th></tr></thead><tbody>${pv.changes.map(c=>`<tr><td><code>${esc(c.id)}</code><br><small>${esc(c.legal_1961)}</small></td><td>${esc(rulesValue(c.before))}</td><td><strong>${esc(rulesValue(c.after))}</strong></td></tr>`).join('')}</tbody></table></div>${pv.warnings.concat(pv.errors).map(w=>`<p class="question-error">${esc(w)}</p>`).join('')}<p>${pv.golden_changed.length} of ${pv.golden_cases} test cases change their tax${pv.golden_changed.length?':':'.'}</p>${pv.golden_changed.length?`<ul>${pv.golden_changed.map(g=>`<li><code>${esc(g.case)}</code>: new regime ${inr(g.new_before)} → ${inr(g.new_after)}</li>`).join('')}</ul>`:''}<p class="field-note">Applying saves the new values marked “unverified”, keeps a backup, and recalculates your return.</p>${pv.can_apply?'<button class="btn primary" type="button" id="rules-apply">Apply this update</button>':''}</div>`;
  box.querySelector('#rules-apply')?.addEventListener('click',()=>dialogTask(async()=>{const out=await json('/api/rules-update/apply',{method:'POST',body:JSON.stringify(upd)});dialog.close();await loadReturn(state.data.profile.id);notice('Rules updated to version '+out.version+'. Your estimate was recalculated.');}));
  box.scrollIntoView({block:'nearest'});
 };
 dialog.querySelector('#rules-quick').addEventListener('submit',e=>{e.preventDefault();const f=new FormData(e.target);dialogTask(()=>show({format:info.format,pack:period,title:f.get('title'),source_url:f.get('source'),changes:{[f.get('rule')]:{value:f.get('value')}}}));});
 dialog.querySelector('#rules-file').addEventListener('change',e=>dialogTask(async()=>{const file=e.target.files[0];if(!file)return;if(file.size>200000)throw Error('That file is too large for a rules update.');let upd;try{upd=JSON.parse(await file.text());}catch{throw Error('That file is not valid JSON.');}await show(upd);}));
 dialog.querySelector('#rules-undo')?.addEventListener('click',()=>dialogTask(async()=>{await json('/api/rules-update/undo',{method:'POST',body:JSON.stringify({pack:period})});dialog.close();await loadReturn(state.data.profile.id);notice('The last rules update was undone.');}));
}
let preferredPeriod=null;
function docSource(f){return `<details class="doc-source"><summary>Where we found it${f.entries?.length>1?` (${f.entries.length} entries)`:''}</summary>${f.entries?.length?`<ul class="doc-entries">${f.entries.map(e=>`<li><span>${esc(e.name)}</span><span>${inr(e.amount)}</span></li>`).join('')}</ul>`:`<code>${esc(f.source)}</code>`}</details>`;}
function docCard(kind,text){return `<div class="doc-card">${ic('doc')}<span>${esc(text)}</span><button type="button" class="btn compact" data-guide="doc" data-kind="${kind}">${kind==='form16'?'Read my Form 16':kind==='ais'?'Read my AIS':kind==='broker'?'Read my broker reports':'Read a document'}</button></div>`;}
// One inbox for every document: PDFs (Form 16, AIS) and broker / exchange reports (Excel, CSV).
// Each locked PDF gets its own password box; passwords that worked are retried on the next locked
// file and are kept only in this dialog's memory. All documents meet in one combined table.
function docLabel(d,docs){const base=d.broker||(d.kind==='ais'?'AIS':d.kind==='form16'?'Form 16':'Document');const same=docs.filter(x=>(x.broker||x.kind)===(d.broker||d.kind));return same.length>1?`${base} ${same.indexOf(d)+1}`:base;}
function openDocumentReader(kind){
 const broker=kind==='broker';
 modal(broker?'Read your broker reports':'Read your tax documents',`<p>Files are read <strong>on this device</strong> and are not stored. You check every amount before it is used. Pick everything at once: Form 16, AIS and broker reports are added up in one table, and nothing is counted twice.</p>
 <form id="doc-form"><div class="field"><label for="doc-file">Choose your files (you can pick several)</label><input id="doc-file" type="file" name="file" multiple accept=".pdf,.xlsx,.xls,.csv,.tsv,.txt,.htm,.html,application/pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv"><small>PDF: Form 16, AIS (scanned copies too: they take longer and you check each figure). Excel (.xlsx or old .xls, with or without a password) / CSV: Groww “Capital gains (Stocks)”, Lemonn “Tax statement for stocks”, INDmoney “Consolidated tax report”, CoinSwitch crypto P&L. <strong>Any other broker:</strong> add its Excel or CSV and match the columns yourself.</small></div>
 <div class="field"><label for="doc-password">A PDF password to try first (optional)</label><input id="doc-password" type="password" name="password" autocomplete="off" spellcheck="false"><small>AIS: your PAN in lowercase followed by your date of birth as DDMMYYYY. If a file needs a different password, you’ll be asked for that file alone.</small></div>
 <div class="form-actions"><button class="btn primary" type="submit">Read files</button></div>
 <p class="field-note">Nothing handy? Try samples with made-up figures: ${broker?'':'<button type="button" class="text-button" data-sample="form16-sample.pdf">Form 16</button> · <button type="button" class="text-button" data-sample="ais-locked-sample.pdf" title="Password: abcde1234f01011990">AIS (locked; password abcde1234f01011990)</button> · '}<button type="button" class="text-button" data-sample="groww-sample.xlsx">Groww</button> · <button type="button" class="text-button" data-sample="lemonn-sample.xlsx">Lemonn</button> · <button type="button" class="text-button" data-sample="zerodha-sample.xlsx">Zerodha</button> · <button type="button" class="text-button" data-sample="indmoney-sample.xlsx">INDmoney</button> · <button type="button" class="text-button" data-sample="coinswitch-sample.xlsx">CoinSwitch</button></p></form>
 <div id="doc-files" aria-live="polite"></div><div id="doc-review" aria-live="polite"></div>`);
 const form=dialog.querySelector('#doc-form'),list=dialog.querySelector('#doc-files'),review=dialog.querySelector('#doc-review');
 const st={items:[],docs:[],passwords:[]};
 dialog.addEventListener('close',()=>{st.passwords.length=0;st.items.forEach(i=>{i.bytes=null;});},{once:true});
 const isPdf=b=>{const u=new Uint8Array(b.slice(0,4));return u[0]===0x25&&u[1]===0x50&&u[2]===0x44&&u[3]===0x46;};
 const extract=(item,pw)=>json('/api/documents/extract',{method:'POST',body:item.bytes,headers:{'X-File-Name':encodeURIComponent(item.name),'X-PDF-Password':pw||'','Content-Type':'application/octet-stream'}});
 async function readItem(item){
  item.status='reading';item.message=isPdf(item.bytes)?'Reading… a scanned PDF can take a minute':'Reading…';drawList();
  const tries=[...new Set([item.password||'','',...st.passwords])];
  for(const pw of tries){
   try{const doc=await extract(item,pw);if(pw&&!st.passwords.includes(pw))st.passwords.push(pw);item.password='';
    if(st.docs.some(d=>d.sha256===doc.sha256)){item.status='duplicate';item.message='Already read above.';}
    else{item.status='read';item.doc=doc;st.docs.push(doc);}
    return;}
   catch(e){if(e.code==='password_required'||e.code==='password_wrong'){item.status='locked';item.message=item.password?'That password did not open it.':isPdf(item.bytes)?'This PDF has a password.':'This Excel file has a password.';continue;}
    if(e.code==='unknown_report'){item.status='columns';item.password=pw;item.message='New to KhudTaxBharo. Show it which column is which.';return;}
    item.status='failed';item.message=e.message;return;}
  }
  item.password='';
 }
 function drawList(){
  const icon={reading:'…',read:ic('check'),duplicate:'=',locked:ic('lock'),columns:'?',failed:'!',skipped:'–'};
  list.innerHTML=st.items.length?`<ul class="file-list">${st.items.map((it,i)=>`<li class="file-${it.status}"><span class="file-icon" aria-hidden="true">${icon[it.status]||''}</span><span class="file-name"><strong>${esc(it.name)}</strong><small>${it.status==='read'?esc(it.doc.title)+(it.doc.meta?.ocr?' · scanned: check each figure':''):esc(it.message||'')}</small></span>${it.status==='columns'||it.more?`<button type="button" class="btn compact" data-columns="${i}">${it.more?'Read another list in it':'Match the columns'}</button>`:''}${it.status==='locked'?`<span class="file-pw"><input type="password" data-pw="${i}" placeholder="Password for this file" autocomplete="off" aria-label="Password for ${esc(it.name)}"><button type="button" class="btn compact" data-unlock="${i}">Open</button><button type="button" class="text-button" data-skip="${i}">Skip</button></span>`:''}</li>`).join('')}</ul>`:'';
  list.querySelectorAll('[data-unlock]').forEach(b=>b.addEventListener('click',()=>dialogTask(async()=>{const it=st.items[+b.dataset.unlock],input=list.querySelector(`[data-pw="${b.dataset.unlock}"]`);it.password=input.value;input.value='';await readItem(it);drawList();await refresh();})));
  list.querySelectorAll('[data-pw]').forEach(inp=>inp.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();list.querySelector(`[data-unlock="${inp.dataset.pw}"]`).click();}}));
  list.querySelectorAll('[data-columns]').forEach(b=>b.addEventListener('click',()=>dialogTask(()=>matchColumns(st,st.items[+b.dataset.columns],review,async()=>{drawList();await refresh();}))));
  list.querySelectorAll('[data-skip]').forEach(b=>b.addEventListener('click',()=>{const it=st.items[+b.dataset.skip];it.status='skipped';it.message='Skipped';it.bytes=null;drawList();}));
 }
 async function refresh(){if(st.docs.length)await showCombinedReview(st,review,form);else review.innerHTML='';}
 async function addFiles(files){
  for(const file of files){if(file.size>15*1024*1024){st.items.push({name:file.name,status:'failed',message:'Larger than 15 MB.'});continue;}st.items.push({name:file.name,bytes:await file.arrayBuffer(),status:'waiting',password:''});}
  const typed=form.password.value;form.password.value='';if(typed&&!st.passwords.includes(typed))st.passwords.unshift(typed);
  for(const it of st.items.filter(x=>x.status==='waiting'))await readItem(it);
  // a password that opened a later file may open an earlier locked one
  for(const it of st.items.filter(x=>x.status==='locked'))await readItem(it);
  drawList();await refresh();
 }
 form.addEventListener('submit',e=>{e.preventDefault();dialogTask(async()=>{const files=[...form.file.files];if(!files.length)throw Error('Choose at least one file.');form.file.value='';await addFiles(files);});});
 dialog.querySelectorAll('[data-sample]').forEach(b=>b.addEventListener('click',()=>dialogTask(async()=>{const res=await api('/api/examples/'+b.dataset.sample);const blob=await res.blob();await addFiles([new File([blob],b.dataset.sample)]);})));
}
// A file KhudTaxBharo has never seen: the person checks which column is which, and the server adds it up.
const COLUMN_ROLES={name:'Name of the share, fund or coin',bought:'Buy date',sold:'Sell date',cost:'Total cost',sale_value:'Total sale value',gain:'Gain or loss',gain_short:'Short-term gain',gain_long:'Long-term gain',term:'Short or long term (a word)',tds:'TDS',isin:'ISIN',quantity:'Quantity'};
const COLUMN_LISTS={equity:['Shares and equity funds',['name','bought','sold','cost','sale_value','gain','gain_short','gain_long','term','isin','quantity']],fno:['F&O (futures and options)',['name','gain']],intraday:['Intraday (bought and sold the same day)',['name','gain']],crypto:['Crypto',['name','bought','sold','cost','sale_value','gain','tds']],dividends:['Dividends',['name','sold','gain']]};
async function matchColumns(st,item,box,done){
 const call=choice=>json('/api/documents/columns',{method:'POST',body:item.bytes,headers:{'X-File-Name':encodeURIComponent(item.name),'X-PDF-Password':item.password||'','Content-Type':'application/octet-stream',...(choice?{'X-Columns':encodeURIComponent(JSON.stringify(choice))}:{})}});
 const {tables}=await call();
 if(!tables.length){item.status='failed';item.message='No list of sales was found in this file. Type the totals from it instead.';await done();return;}
 dialog.classList.add('wide');
 const draw=(at,what,note='')=>{
  const t=tables[at],roles=COLUMN_LISTS[what][1],label=r=>r==='gain'&&what==='dividends'?'Dividend amount':r==='sold'&&what==='dividends'?'Date received':COLUMN_ROLES[r];
  box.innerHTML=`<section class="col-match" aria-labelledby="col-title"><h3 id="col-title" tabindex="-1">Match the columns: ${esc(item.name)}</h3><p>We guessed from the titles. Please check each one against your file, then press <strong>Read it</strong>.</p>
  <div class="form-grid">${tables.length>1?select('col-table','Which list in the file?',tables.map((x,i)=>[String(i),`${x.sheet} · ${x.rows} rows · ${x.columns.slice(0,3).map(c=>c.title).join(', ')}…`]),String(at)):''}${select('col-what','What does it list?',Object.entries(COLUMN_LISTS).map(([k,v])=>[k,v[0]]),what)}${input('col-broker','Broker’s name',item.broker||'','text','Optional. Shown beside the amounts.','maxlength="40"')}</div>
  <div class="col-roles">${roles.map(r=>`<div class="field"><label for="col-${r}">${label(r)}</label><select id="col-${r}" data-role="${r}"><option value="">Not in this file</option>${t.columns.map(c=>`<option value="${c.index}" ${t.guess[r]===c.index?'selected':''}>${esc(c.title)}${c.samples[0]?` (${esc(c.samples[0])})`:''}</option>`).join('')}</select></div>`).join('')}</div>
  ${what==='equity'?'<p class="field-note">Only listed shares and equity funds. Debt, gold, international and foreign holdings are taxed differently: add those in their own questions.</p>':''}<p id="col-note" class="question-error" role="alert">${esc(note)}</p>
  <div class="form-actions"><button type="button" class="btn primary" id="col-read">Read it</button><button type="button" class="text-button" id="col-cancel">Skip this file</button></div></section>`;
  const keep=()=>{item.broker=box.querySelector('#col-broker').value.trim();box.querySelectorAll('[data-role]').forEach(s=>{if(s.value==='')delete t.guess[s.dataset.role];else t.guess[s.dataset.role]=+s.value;});};
  box.querySelector('#col-table')?.addEventListener('change',e=>{keep();draw(+e.target.value,what);});
  box.querySelector('#col-what').addEventListener('change',e=>{keep();draw(at,e.target.value);});
  box.querySelector('#col-cancel').addEventListener('click',()=>{if(!item.doc){item.status='skipped';item.message='Skipped';item.bytes=null;}done();});
  box.querySelector('#col-read').addEventListener('click',async()=>{keep();const columns=Object.fromEntries(roles.filter(r=>r in t.guess).map(r=>[r,t.guess[r]])),note=box.querySelector('#col-note');note.textContent='';
   try{const doc=await call({table:t.id,what,columns,period:state.data.profile.period,broker:item.broker||item.name.replace(/\.[^.]+$/,'').slice(0,40)});
    if(st.docs.some(d=>d.sha256===doc.sha256&&d.title===doc.title)){item.status='duplicate';item.message='Already read above.';}
    else{const c=doc.check;doc.title+=` · ${c.read} row${c.read===1?'':'s'}${c.file_total?c.agrees?', matches the file’s total':', does not match the file’s total':''}`;item.status='read';item.doc=doc;item.more=tables.length>1;st.docs.push(doc);}
    await done();}catch(e){note.textContent=e.message;note.scrollIntoView({block:'nearest'});}});
  box.querySelector('#col-title').focus();
 };
 const g=tables[0].guess,words=tables[0].columns.map(c=>c.title).join(' ');
 draw(0,/contract|strike|expiry|option/i.test(words)?'fno':/coin|token|crypto/i.test(words)||'tds' in g?'crypto':/dividend/i.test(words)?'dividends':'equity');
}
async function showCombinedReview(st,box,form){
 dialog.classList.add('wide');dialog.addEventListener('close',()=>dialog.classList.remove('wide'),{once:true});
 const docs=st.docs,labels=docs.map(d=>docLabel(d,docs));
 const rows=await json('/api/documents/combine',{method:'POST',body:JSON.stringify({docs:docs.map((d,i)=>({broker:labels[i],kind:d.kind,fields:d.fields}))})});
 const fields=state.guide.fields,period=state.data.profile.period;
 const yearName=id=>(state.session.years||[]).find(y=>y.id===id)?.year_line||String(id).replace(/^ay/,'AY ').replace(/^ty/,'Tax year ');
 const wrong=docs.filter(d=>d.meta?.period&&d.meta.period!==period);
 const holdings=docs.filter(d=>!wrong.includes(d)).flatMap(d=>d.holdings||[]);
 const sold=docs.flatMap((d,i)=>wrong.includes(d)?[]:(d.sold||[]).map(x=>({...x,broker:labels[i]})));
 const money=v=>v===undefined||v===null?'—':Number(v)<0?'− '+inr(String(v).slice(1)):inr(v);
 const label=r=>fields[r.key]?.label||r.label;
 const hasAis=docs.some(d=>d.kind==='ais');
 box.innerHTML=`<div class="doc-review reports-review"><h3>${docs.length} document${docs.length>1?'s':''} read · how they add up</h3>
 ${wrong.length?`<ul class="doc-warnings">${wrong.map(d=>`<li>${esc(labels[docs.indexOf(d)])} is for ${esc(yearName(d.meta.period))}, but this return is for ${esc(yearName(period))}. Its amounts are not ticked.${(state.session.years||[]).some(y=>y.id===d.meta.period)?` <button type="button" class="text-button" data-new-year="${esc(d.meta.period)}">Start a ${esc(yearName(d.meta.period))} return</button>`:''}</li>`).join('')}</ul>`:''}
 ${hasAis&&docs.length>1?'<p class="field-note">Your AIS is the complete record for dividends, interest and TDS, so those come from the AIS; the same amounts in other documents are shown greyed and not added again.</p>':''}
 <div class="table-wrap"><table class="doc-table combine-table"><thead><tr><th><span class="sr-only">Use</span></th><th>Amount</th>${labels.map(l=>`<th class="numeric">${esc(l)}</th>`).join('')}<th class="numeric">Total</th><th class="numeric">Entered now</th></tr></thead><tbody>
 ${rows.map(r=>{const locked=fields[r.key]?.locked,bad=r.parts.some(p=>wrong.includes(docs[p.doc]));const note=r.parts.some(p=>p.covered)?'Your AIS already includes the amounts shown struck through in the other documents, so they are not added again.':[...new Set(r.parts.filter(p=>p.use||!r.use).map(p=>p.note).filter(Boolean))][0];
  return `<tr class="${locked?'locked':''}"><td><input type="checkbox" data-combine="${esc(r.key)}" data-total="${esc(r.total)}" ${r.use&&!locked&&!bad?'checked':''} ${locked?'disabled':''} aria-label="Use ${esc(label(r))}"></td><td><strong>${esc(label(r))}</strong>${note?`<small class="doc-note">${esc(note)}</small>`:''}${locked?'<small class="doc-note">Detailed records already exist for this amount, so it is not changed here.</small>':''}<details class="doc-source"><summary>Where we found it</summary><ul class="doc-entries">${r.parts.map(p=>`<li><span>${esc(p.broker)} · ${esc(p.source)}${p.covered?' (already in AIS)':''}</span><span>${money(p.value)}</span></li>`).join('')}</ul></details></td>${docs.map((d,i)=>{const p=r.parts.find(x=>x.doc===i);return `<td class="numeric ${p&&!p.use&&r.use?'muted-part':''}" ${p?.covered?'title="Already included in the AIS figure"':''}>${p?money(p.value):'<span class="muted">—</span>'}</td>`;}).join('')}<td class="numeric"><strong>${money(r.total)}</strong></td><td class="numeric">${fields[r.key]&&fields[r.key].value!==''?money(fields[r.key].value):'—'}</td></tr>`;}).join('')}
 </tbody></table></div>
 ${holdings.length?`<label class="check holdings-check"><input type="checkbox" id="use-holdings" checked><span>Also add <strong>${holdings.length} foreign holding rows</strong> (the US account and each share purchase) to Foreign holdings, for Schedule FA.</span></label>`:''}
 ${docs.map((d,i)=>`<details class="quiet-details report-notes"><summary>${esc(labels[i])}: ${esc(d.title)}${d.warnings?.length?` · ${d.warnings.length} note${d.warnings.length>1?'s':''}`:''}</summary>${d.warnings?.length?`<ul class="doc-warnings">${d.warnings.map(w=>`<li>${esc(w)}</li>`).join('')}</ul>`:''}${(d.info||[]).filter(x=>!x.count).length?`<ul>${d.info.filter(x=>!x.count).map(x=>`<li>${esc(x.label)}${x.value!==null&&x.value!==undefined?`: <strong>${money(x.value)}</strong>`:''}</li>`).join('')}</ul>`:''}<button type="button" class="text-button" data-remove-doc="${i}">Remove this document</button></details>`).join('')}
 ${sold.length?'<p class="field-note">The sale values, costs and dates come along too, so File it can list them the way the portal asks.</p>':''}<p class="field-note">Ticked totals replace what is in each box now, so read all your documents together. You can still change any amount afterwards in its question.</p>
 <div class="form-actions"><button class="btn" type="button" id="add-doc">+ Add more files</button><button class="btn primary" type="button" id="use-docs">Use ticked amounts</button></div></div>`;
 box.scrollIntoView({block:'nearest'});
 box.querySelector('#add-doc').addEventListener('click',()=>form.file.click());
 box.querySelectorAll('[data-new-year]').forEach(b=>b.addEventListener('click',()=>{dialog.close();preferredPeriod=b.dataset.newYear;openNewProfile();}));
 box.querySelectorAll('[data-remove-doc]').forEach(b=>b.addEventListener('click',()=>dialogTask(async()=>{const d=st.docs.splice(Number(b.dataset.removeDoc),1)[0];const it=st.items.find(x=>x.doc===d);if(it){it.status='skipped';it.message='Removed';}if(st.docs.length)await showCombinedReview(st,box,form);else box.innerHTML='';})));
 box.querySelector('#use-docs').addEventListener('click',()=>dialogTask(async()=>{
  const values={};box.querySelectorAll('[data-combine]:checked').forEach(c=>{values[c.dataset.combine]=c.dataset.total;});
  const useH=box.querySelector('#use-holdings')?.checked;
  if(!Object.keys(values).length&&!useH)throw Error('Tick at least one amount to use.');
  const source=`${labels.join(' + ')} (reviewed)`.slice(0,200);
  const payload=await json('/api/documents/apply',{method:'POST',body:JSON.stringify({data:state.data,values,source,holdings:useH?holdings:[],sold:sold.filter(x=>x.key in values)})});
  const before=structuredClone(state.data);await persistGuided(payload);state.undo={id:state.data.profile.id,data:before,text:`${Object.keys(values).length} amount${Object.keys(values).length===1?'':'s'} added from ${labels.join(', ')}.`};dialog.close();render();
  notice(`${Object.keys(values).length} amount${Object.keys(values).length===1?'':'s'}${useH?` and ${holdings.length} holdings`:''} added from ${labels.join(', ')}. Check them in each question.`);
 }));
}
// ------------------------------------------------ Check my return
function checkView(){
 const c=state.check,r=c?.review,own=!isSample(state.data.profile.id)&&state.result.confirmed_count>0;
 const picker=`<form id="check-form" class="check-pick"><div class="field"><label for="check-file">${r?'Check another file':'Choose the file'}</label><input id="check-file" name="file" type="file" accept=".pdf,.json,application/pdf,application/json"><small>PDF or JSON. Read here on your device and not kept.</small></div>
  <div class="field" id="check-password-field" ${c?.locked?'':'hidden'}><label for="check-password">Password for this PDF</label><input id="check-password" name="password" type="password" autocomplete="off" spellcheck="false"><small>For a tax notice: your PAN in small letters, then your birth date. For example abcde1234f01011990.</small></div>
  <div class="form-actions"><button class="btn primary" ${c?.busy?'disabled':''}>${c?.busy?'Reading…':'Check it'}</button><button type="button" class="text-button" data-guide="check-sample">Try a made-up notice</button></div>
  <p class="check-status" role="status">${c?.busy?'Reading the tax pages. A long return can take up to a minute.':''}</p>${c?.error?`<p class="dialog-error" role="alert">${esc(c.error)}</p>`:''}</form>`;
 if(!r)return `<h1>Check my return</h1><p class="question-subtitle">Already filed, or got a tax notice? See what changed and why, in plain words. It works for AY 2026-27.</p>
 <div class="check-files"><div><strong>The return you filed</strong><p>On the portal: e-File → Income Tax Returns → View Filed Returns → Download Form (or Download JSON).</p></div><div><strong>The notice after processing</strong><p>“Intimation u/s 143(1)”, the PDF emailed to you. It is also on the same portal page. It shows what you filed next to what the department worked out.</p></div></div>
 ${picker}<p class="field-note">${own?'Your figures here are compared too.':'Add your income here as well, and the app’s own figures are compared too.'} No file? <button type="button" class="text-button" data-guide="portal">Type the totals instead</button></p>`;
 const money=v=>v===null?'':Number(v)<0?'− '+inr(String(v).slice(1)):inr(v),two=r.kind==='notice',mine=r.compared>0;
 const off=x=>x.status==='differs'||two&&Math.abs(Number(x.filed)-Number(x.computed))>10,shown=r.rows.filter(x=>off(x)||['total_income','annual_tax','payments','balance'].includes(x.key)),used=r.rows.filter(x=>[x.filed,x.computed,x.app].some(v=>Number(v)));
 const table=rows=>`<div class="table-wrap"><table class="check-table"><thead><tr><th>Line</th><th class="numeric">You filed</th>${two?'<th class="numeric">Department</th>':''}${mine?'<th class="numeric">This app</th>':''}</tr></thead><tbody>${rows.map(x=>`<tr class="${off(x)?'off':''}"><td>${esc(x.label)}${off(x)?'<span class="sr-only"> (differs)</span>':''}</td><td class="numeric">${money(x.filed)}</td>${two?`<td class="numeric">${money(x.computed)}</td>`:''}${mine?`<td class="numeric">${money(x.app)}</td>`:''}</tr>`).join('')}</tbody></table></div>`;
 const step=k=>state.guide.steps.includes(k)?k:'sources',clean=!r.findings.length;
 return `<h1>Check my return</h1>${c.sample?'<div class="sample-strip"><span><strong>This is a made-up notice.</strong> It is not about you or your tax.</span></div>':''}<section class="check-head ${clean?'good':'look'}"><h2>${esc(r.headline)}</h2><p>${esc(r.summary)}</p>${mine?`<p class="muted small">${r.matched} of ${r.compared} lines match this app${r.filed_on?`, worked out as of the day you filed`:''}.</p>`:''}</section>
 ${r.findings.length?`<ol class="check-findings">${r.findings.map(f=>`<li class="${f.from}"><div><span class="check-from">${f.from==='department'?'Changed by the department':'Different in this app'}</span><strong>${esc(f.title)}</strong><p>${esc(f.text)}</p></div>${f.jump?`<button class="btn compact" data-guide="jump" data-key="${step(f.jump)}">Check it here</button>`:''}</li>`).join('')}</ol>`:''}
 ${r.next.length?`<section class="check-next"><h3>What to do</h3><ul>${r.next.map(x=>`<li>${esc(x)}</li>`).join('')}</ul></section>`:''}
 ${table(shown)}<details class="quiet-details"><summary>Every line (${used.length})</summary>${table(used)}</details>
 ${mine?'':`<p class="field-note">${own?'':'Add your income in this app and open the file again to compare a third, independent set of figures.'}</p>`}
 <p class="field-note">A match means the tax was worked out the same way. It does not prove that every income was reported.</p>${picker}`;
}
async function runCheck(blob,password,sample=false){
 const c=state.check={...(state.check||{}),blob,sample,busy:true,error:'',review:null};render();
 try{
  c.doc=await json('/api/filed-return',{method:'POST',body:await blob.arrayBuffer(),headers:{'X-PDF-Password':password||'','Content-Type':'application/octet-stream'}});
  await compareCheck();c.locked=false;c.blob=null;
 }catch(e){c.error=e.code==='password_required'?'':e.message;c.locked=e.code==='password_required'||e.code==='password_wrong';}
 c.busy=false;if(screen==='check'){render();(c.locked?document.querySelector('#check-password'):document.querySelector('.check-head,.dialog-error'))?.focus?.();}
}
async function compareCheck(){
 const c=state.check,compare=!c.sample&&!isSample(state.data.profile.id)&&state.result.confirmed_count>0&&state.data.profile.period===c.doc.period;
 c.for=state.data.profile.id+':'+state.revision;c.review=await json('/api/check-return',{method:'POST',body:JSON.stringify({data:compare?state.data:{...state.data,profile:{...state.data.profile,period:c.doc.period}},filed:c.doc,compare_app:compare})});
}
document.addEventListener('submit',e=>{
 if(e.target.id!=='check-form')return;e.preventDefault();
 const file=e.target.elements.file.files[0]||state.check?.blob;if(!file){state.check={...(state.check||{}),error:'Choose a file first.'};render();return;}
 runCheck(file,e.target.elements.password.value);
});
let openStep=null;   // the step a person opened by hand; otherwise the first one not done
function filingView(){
 const plan=state.result?.plan;
 if(!plan)return '<h1>File your return</h1><p>The filing guide is not available for this return’s year.</p>';
 const done=new Set(doneSteps()),steps=plan.filing_steps,count=steps.filter(x=>done.has(x.id)).length,open=(state.result.actions||state.result.blockers).length;
 const au=state.result?.audit;
 const auditCard=au?.applies?`<section class="explain-box audit-card"><h3>Your return needs a tax audit first</h3><p>${esc(auditReasons(au))}. A chartered accountant audits your accounts and files Form 3CA/3CB with 3CD by ${fmtDate(au.report_due)}; your return follows by ${fmtDate(au.return_due)}. You can still use everything here to check the figures.</p><p><strong>Give your CA the hand-off pack:</strong> the computation, every portal value, turnover workings, losses and the audit facts, in one Excel file.</p>${exportButton('xlsx','Download CA hand-off pack','primary')||'<p class="field-note">Start your own return to download it.</p>'}</section>`:'';
 const now=steps.find(x=>!done.has(x.id))?.id,hasFill=steps.some(x=>x.id==='fill');
 return `<h1>File your return</h1><p class="question-subtitle">Work down the list and tick each step as you finish it.${hasFill?' <button class="text-button" data-guide="to-values">Go straight to the values to copy</button>':''}</p>${deadlineCard(true)}${auditCard}${open?`<div class="next-question"><span><strong>${open} thing${open===1?'':'s'} to finish before filing.</strong> Your figures can still change.</span><button class="btn compact" data-guide="result">Show me</button></div>`:''}${rebateNote()}
 <div class="steps-progress"><span>${count} of ${steps.length} done</span><div class="bar" role="progressbar" aria-label="Filing steps done" aria-valuemin="0" aria-valuemax="${steps.length}" aria-valuenow="${count}"><i style="width:${Math.round(count/steps.length*100)}%"></i></div></div>
 <ol class="fsteps">${steps.map((x,i)=>`<li class="fstep ${done.has(x.id)?'done':''}"><input type="checkbox" data-step="${esc(x.id)}" aria-label="Done: ${esc(x.title)}" ${done.has(x.id)?'checked':''}><details data-fstep="${esc(x.id)}" ${(openStep??now)===x.id?'open':''}><summary><strong>${i+1}. ${esc(x.title)}</strong></summary><div class="fstep-body">${x.when?`<p class="when">${esc(x.when)}</p>`:''}${x.id==='fill'?draftFileCard():''}<ul>${x.items.map(item=>`<li>${linkify(esc(item))}</li>`).join('')}</ul>${x.id==='fill'?portalValues():''}</div></details></li>`).join('')}</ol>${hasFill?'':draftFileCard()+portalValues()}${stampCard()}${afterFiling()}
 <p class="field-note">Menu names follow the e-filing portal as of 2026 and may move. Check for a due-date extension before you rely on a date here. Your ticks stay in this browser.</p><div class="question-actions"><button class="btn" data-guide="result">Back to the estimate</button>${exportButton('pdf','Download worksheet (PDF)')}</div>`;
}
function yr(){return state.guide?.period||{};}
function lineValue(id,regime='new'){return state.result.regimes[regime].trace.find(x=>x.id===id)?.amount;}
function lateWhy(r=state.result){const due=r?.plan?.deadline?.due_date;return due?`The late fee is because the last date to file on time was ${fmtDate(due)}. It applies even when no tax is due.`:'';}
function sumView(n){
 const paid=Number(n.payments)+Number(n.foreign_credit),relief=Number(n.relief_89||0),extra=Number(n.interest)+Number(n.fees);
 const more=extra?[Number(n.fees)&&Number(n.interest)?'Interest and late fee':Number(n.fees)?'Late fee':'Interest',extra]:null,why=[Number(n.fees)?lateWhy():'',Number(n.interest)?`The interest, ${inr(n.interest)}, is because part of the tax was not paid in time. It grows each month until you pay.`:''].filter(Boolean).join(' '),bal=Number(n.estimated_balance);
 // A refund reads from what was paid; money due reads from the tax.
 const parts=bal<0?[['You already paid',paid,''],['Tax for the year',Number(n.annual_tax),'−'],...(relief?[['Arrears relief',relief,'+']]:[]),...(more?[[...more,'−']]:[]),['Refund',-bal,'=']]
  :[['Tax for the year',Number(n.annual_tax),''],...(relief?[['Arrears relief',relief,'−']]:[]),['You already paid',paid,'−'],...(more?[[...more,'+']]:[]),['To pay',bal,'=']];
 // An updated return has more parts than this line shows, so the signs appear only when the line adds up.
 const gap=Math.abs(Number(n.annual_tax)-relief-paid+extra-Number(n.estimated_balance)),adds=gap<=10,off=gap>=1;
 return `<dl class="sum">${parts.map(([l,v,op])=>`<div data-op="${adds?op:''}"><span><dt>${l}</dt><dd>${inr(v)}</dd></span></div>`).join('')}</dl>${why?`<p class="sum-why">${why}</p>`:''}${adds&&off?'<p class="sum-why">The total is rounded to the nearest ₹10, as the tax rules ask.</p>':''}`;
}
function exportButton(format,label,style=''){
 if(isSample(state.data.profile.id))return '';
 return isDraft()?'<button class="btn" data-action="vault">Save, then download the worksheet</button>':`<button class="btn ${style}" data-action="export" data-format="${format}">${label}</button>`;
}
function resultView(){
 const who=state.data.profile,seenNow=String(state.result.regimes[state.result.comparison_choice||'new'].estimated_balance);
 if(state.seen?.id!==who.id)state.seen={id:who.id,bal:seenNow,was:null};else if(state.seen.bal!==seenNow)state.seen={id:who.id,bal:seenNow,was:state.seen.bal};
 const was=state.seen.was,wasText=was===null?'':`${state.seen.what?`Before you changed ${esc(state.seen.what)}`:'Before your last change'}: ${Number(was)<0?inr(-Number(was))+' refund':Number(was)>0?inr(was)+' to pay':'nothing to pay'}.`;
 const r=state.result,reg=r.comparison_choice||'new',n=r.regimes[reg],a=state.data.guide.answers;
 const keys=['salary','business','hp_allowed','other_sources','capital_gains','deductions','total_income','normal_tax','special_tax','rebate','surcharge','cess','annual_tax','foreign_credit','relief_89','payments','interest_234a','interest_234b','interest_234c','fees','balance'];
 const actions=r.actions||r.blockers,cautions=r.cautions||[];
 const bal=Number(n.estimated_balance),refund=bal<0,amt=String(n.estimated_balance).replace(/^-/,'');
 const final=n.final_payable_or_refund!==null&&n.final_payable_or_refund!==undefined;
 const status=actions.length?['todo',`${actions.length} thing${actions.length===1?'':'s'} to finish`]:cautions.length?['draft','All answers in, still a draft']:['ready','Ready to file'];
 const firstText=actions.find(x=>todoKey(x)),first=firstText?todoKey(firstText):null;
 const again=!!state.data.guide.recheck&&actions.length===1&&/^Do the final checks/.test(actions[0]);      // only the last tick is missing
 const extra=state.data.entries.filter(e=>e.role==='input'&&!Object.keys(state.guide.fields).includes(e.category)&&!['advance_tax','self_assessment'].includes(e.category));
 const story=`${state.guide.selected.includes('freelance')&&state.data.profile.business_mode==='44ada'?`<p>Professional receipts of <strong>${inr(r.input_totals.freelance_receipts||0)}</strong> give <strong>${inr(lineValue('business'))}</strong> of income under the 44ADA 50% method.</p>`:''}<p>Tax at slab rates is <strong>${inr(lineValue('normal_tax'))}</strong> and the rebate is <strong>${inr(lineValue('rebate'))}</strong>.${Number(lineValue('special_tax'))?` Tax on share profits, crypto and winnings is <strong>${inr(lineValue('special_tax'))}</strong>. The rebate never covers that part.`:''} Press <strong>?</strong> beside any line to see how it was worked out.</p>${state.guide.selected.includes('foreign')?`<p class="small muted">${foreignCreditHint()}</p>`:''}`;
 const table=`<div class="table-wrap"><table><thead><tr><th>Line</th><th class="numeric">New regime${reg==='new'?' ✓':''}</th><th class="numeric">Old regime${reg==='old'?' ✓':''}</th><th><span class="sr-only">Explain</span></th></tr></thead><tbody>${keys.map(k=>{const ln=r.regimes.new.trace.find(x=>x.id===k),lo=r.regimes.old.trace.find(x=>x.id===k);if(!ln)return '';if(Number(ln.amount)===0&&Number(lo?.amount||0)===0&&!['total_income','annual_tax','balance'].includes(k))return '';return `<tr class="${['total_income','annual_tax','balance'].includes(k)?'strong-row':''}"><td>${esc(lineName(k,ln))}</td><td class="numeric">${inr(ln.amount)}</td><td class="numeric">${inr(lo?.amount)}</td><td><button class="help-button" data-action="why" data-id="${k}" aria-label="Explain ${esc(lineName(k,ln))}">?</button></td></tr>`;}).join('')}</tbody></table></div><p class="field-note">✓ marks the regime this return is filed under. Change it in Final checks.</p>`;
 return `<div class="result-head"><div><h1>Your estimate</h1><p class="result-who">${esc(who.name)}, ${esc(yr().fy_label)}. Your form is <strong>${esc((r.form||'').replace(' candidate',''))}</strong>${formWhy()}.</p></div><span class="status-pill ${status[0]}">${status[1]}</span></div>
 ${parkedNotice()}<section class="result-hero ${tdsOdd(r)?'due':refund?'refund':bal>0?'due':'zero'}" aria-label="Result">${RINGS}
  <p class="result-label">${tdsOdd(r)?'Check the tax deducted first. This is only right if that amount is':bal===0?'Nothing more to pay':refund?'Your estimated refund':'You still need to pay'}</p>
  <p class="result-amount" style="--len:${inr(amt).length}"><span data-roll="result" data-to="${Number(amt)}">${inr(amt)}</span></p>
  ${wasText?`<p class="result-was">${wasText}</p>`:''}<p class="result-note">On taxable income of ${inr(n.total_income)}. ${final?'Worked out from your answers and this year’s rules. Compare it with the portal before you submit.':actions.length?'An estimate until the items below are done.':'Compare with the portal’s computation before you submit.'}</p>
  ${sumView(n)}
  ${again?`<p class="result-again"><strong>You changed ${esc(names[state.data.guide.recheck]||'an answer')}.</strong> Is everything here, and checked against your papers?</p>`:''}<div class="result-actions">${again?`<button class="btn primary" data-guide="checked-again">Yes, everything is right</button>`:first?`<button class="btn primary" data-guide="jump" data-key="${first}" data-todo="${esc(firstText)}">${/^(Tick that|Do the final checks)/.test(firstText)?'Do the final checks':'Finish: '+esc(names[first]||'next question')}</button>`:`<button class="btn primary" data-guide="file">How to file</button>`}<button class="btn" data-guide="questions">Edit my answers</button></div>
 </section>
 ${isDraft()?'<div class="next-question"><span><strong>This return is not saved.</strong> Your answers are only in this page and go when you close it.</span><button class="btn compact primary" data-action="vault">Save my return</button></div>':''}
 ${deadlineCard(true)}${checksView()}${rebateNote()}${advanceView(false)}
 ${statementView()}
 ${regimeView()}
 <details class="quiet-details"><summary>Line by line: new regime next to old</summary><div class="calculation-story">${story}</div>${table}</details>
 ${savingsView()}
 ${extra.length?`<div class="gentle-note">${extra.length} detailed income / deduction record(s) are also included where confirmed. <button class="text-button" data-guide="records">Review these records</button></div>`:''}
 <div class="gentle-note">Filed already, or got a tax notice? <button class="text-button" data-guide="check">Check my return</button></div>
 <details class="quiet-details portal-next"><summary>Optional: compare with the portal’s computation</summary><p>Copy totals from <strong>Part B-TI / Part B-TTI</strong> of the portal’s draft or a filed return. This is a cross-check only.</p><button class="btn" data-guide="portal">Enter portal totals</button>${portalComparison()}</details>
 <div class="question-actions"><button class="btn" data-guide="questions">Edit my answers</button><span class="action-group">${exportButton('xlsx','Download worksheet')}<button class="btn primary" data-guide="file">How to file</button></span></div>`;
}
const tdsOdd=r=>(r.actions||r.blockers||[]).some(x=>/^Check the tax deducted/.test(x));
// Why this form, in a few words: the income that decides it.
function formWhy(){
 const t=state.result.input_totals||{},has=(...k)=>k.some(x=>Number(t[x]||0)),form=state.result.form||'';
 if(/ITR-3/.test(form))return has('fno_profit','intraday_profit')?', because you traded F&O or intraday':has('freelance_receipts','business_turnover')||state.data.vehicles.length?', because you have business income and other income the shorter form does not cover':'';
 if(/ITR-4/.test(form))return ', the short form for freelancers and small businesses';
 if(/ITR-1/.test(form))return ', the shortest one';
 return has('vda_profit')?', because you sold crypto':state.guide.selected.includes('foreign')?', because of your foreign investments':state.data.sales.length||has('stcg_111a','ltcg_112a','stcg_other')?', because of your share, fund or property sales':'';
}
function rebateNote(){
 const n=state.result?.plan?.rebate_note;
 return n?`<section class="explain-verdict no rebate-risk"><strong>File with these figures. One rule behind them is disputed.</strong><p>They follow the department’s own calculator, so this is the amount to file. To be safe, keep about ${esc(n.more)} aside until its notice arrives after you file: the notice shows whether it agreed.${n.after?` If it did not, ${esc(n.after)}`:''}</p><details class="quiet-details"><summary>What is disputed</summary><p>${esc(n.text)}</p></details></section>`:'';
}
function statementView(){
 const rows=state.result?.plan?.statement;if(!rows?.length)return '';
 const head={income:'Your income',tax:'Tax on it',credits:'Already paid, credits and interest'},last=rows[rows.length-1];
 const money=v=>v===null?'':Number(v)<0?'− '+inr(String(v).slice(1)):inr(v);
 let sec='',body='';
 for(const r of rows){if(r.section!==sec){sec=r.section;body+=`<tr class="st-head"><th colspan="2">${head[sec]}</th></tr>`;}body+=`<tr class="st-${r.kind}"><td>${esc(r.label)}${r.note?`<small>${esc(r.note)}</small>`:''}</td><td class="numeric">${money(r.amount)}</td></tr>`;}
 return `<section class="statement" aria-labelledby="st-title"><div class="section-head"><h2 id="st-title">How we got to ${inr(last.amount)}${last.label==='Refund due'?' refund':''}</h2><span class="muted small">${state.result.comparison_choice==='old'?'Old':'New'} regime</span></div><div class="table-wrap"><table class="statement-table"><tbody>${body}</tbody></table></div><p class="field-note">Each line comes from the same calculation as the total. Change an answer and this updates.</p></section>`;
}
function portalComparison(){return(state.result.portal_comparisons||[]).map(c=>`<div class="comparison"><p><strong>${c.matched} of ${c.compared} entered totals match</strong> · ${esc(c.regime)} regime</p><div class="table-wrap"><table><thead><tr><th>Amount</th><th class="numeric">App</th><th class="numeric">Portal</th><th>Check</th></tr></thead><tbody>${c.rows.filter(x=>x.portal!==null).map(x=>`<tr><td>${esc(x.label)}</td><td class="numeric">${inr(x.app)}</td><td class="numeric">${inr(x.portal)}</td><td>${x.status==='match'?'Match':`Difference ${inr(x.difference)}`}</td></tr>`).join('')}</tbody></table></div><p class="field-note">${esc(c.notice)}</p></div>`).join('');}
async function persistGuided(payload){
 if(isTemp(state.data.profile.id)){adopt(payload);return;}
 const revision=state.revision;
 adopt(await json('/api/returns/'+state.data.profile.id,{method:'PUT',body:JSON.stringify({data:payload.data,revision})}));
}
// Locked: nothing of the person's may stay in the page, a checked tax notice included.
function forgetReturn(){state.returns=[];state.lastImport=null;state.undo=null;state.seen=null;state.check=null;}
async function persistData(data){
 if(isTemp(data.profile.id))adopt(await json('/api/preview',{method:'POST',body:JSON.stringify(data)}));
 else await persistGuided({data});
}
// Every question is answered, and the final check was given at least once. From then on a change goes to the estimate, not through the steps.
const answeredBefore=()=>state.guide.steps.every(k=>state.data.guide.completed.includes(k)||k==='finish'&&!!state.data.guide.recheck);
function questionBody(form){
 const f=new FormData(form),values={},answers={};
 for(const [key,value] of f){if(key.startsWith('amount-')&&!state.guide.fields[key.slice(7)].locked&&!form.elements.namedItem(key)?.closest('[hidden]'))values[key.slice(7)]=plainAmount(value);if(key.startsWith('answer-')&&value!=='')answers[key.slice(7)]=value;}
 form.querySelectorAll('fieldset[data-open]').forEach(x=>{if(!x.querySelector('input:checked')&&x.id!=='answer-residency')answers[x.id.slice(7)]=x.dataset.open;});      // left for later
 if(question==='finish'){answers.income_complete=f.has('income_complete')?'yes':'no';answers.reconciled=answers.income_complete;}
 const body={data:state.data,step:question,values,answers};if(question==='sources')body.sources=f.getAll('source');
 return body;
}
async function saveQuestion(){
 const form=document.querySelector('#guide-form');if(!form)return;
 const payload=await json('/api/guided/apply',{method:'POST',body:JSON.stringify(questionBody(form))});
 await persistGuided(payload);state.unsaved=false;
}
async function runQuestionAction(fn){
 if(saving)return;saving=true;document.querySelectorAll('#guide-form button').forEach(b=>b.disabled=true);const submit=document.querySelector('#guide-form button[type=submit]');if(submit){submit.dataset.label=submit.textContent;submit.textContent='Saving…';}
 try{await fn();render();document.querySelector('#main')?.focus({preventScroll:true});window.scrollTo({top:0,behavior:'instant'});applyFocus();}catch(e){const el=document.querySelector('#question-error');if(el){el.className='question-error';el.textContent=e.message;el.scrollIntoView({block:'nearest'});}else notice(e.message);}finally{saving=false;document.querySelectorAll('#guide-form button').forEach(b=>b.disabled=false);const submit=document.querySelector('#guide-form button[type=submit]');if(submit?.dataset.label)submit.textContent=submit.dataset.label;}
}
function bindGuide(){
 document.querySelectorAll('.where-chip').forEach(b=>b.addEventListener('click',()=>{const box=b.closest('.where'),group=box.dataset.group,p=b.dataset.where;try{localStorage.setItem('itr-where-'+group,p);}catch{}document.querySelectorAll(`.where[data-group="${group}"]`).forEach(w=>{if(!w.querySelector(`[data-panel="${p}"]`))return;w.querySelectorAll('.where-chip').forEach(c=>{const on=c.dataset.where===p;c.classList.toggle('on',on);c.setAttribute('aria-selected',on);});w.querySelectorAll('.where-panel').forEach(x=>x.hidden=x.dataset.panel!==p);});}));
 document.querySelectorAll('.pf-copy').forEach(b=>b.addEventListener('click',async()=>{if(await copyText(b.dataset.copy)){b.textContent='Copied';b.classList.add('copied');setTimeout(()=>{b.textContent='Copy';b.classList.remove('copied');},1400);}else notice('Copy failed. Select the number and copy it instead.');}));
 document.querySelectorAll('[data-cell]').forEach(b=>b.addEventListener('click',async()=>{const name=b.querySelector('small');if(await copyText(b.dataset.cell)){const was=name.textContent;b.classList.add('copied');name.textContent='Copied';setTimeout(()=>{b.classList.remove('copied');name.textContent=was;},1400);}else notice('Copy failed. Select the number and copy it instead.');}));
 document.querySelectorAll('.pf-tick').forEach(c=>c.addEventListener('change',()=>{const t=portalTicks();c.checked?t.add(c.dataset.pf):t.delete(c.dataset.pf);try{localStorage.setItem('itr-portal-'+state.data.profile.id,JSON.stringify([...t]));}catch{}const y=window.scrollY;render();window.scrollTo({top:y,behavior:'instant'});}));
 document.querySelectorAll('.amount-input input:not([readonly])').forEach(input=>{
  const key=input.id.replace('amount-',''),words=document.querySelector('#words-'+key);
  const none=input.parentElement.querySelector('[data-guide=zero]');
  input.addEventListener('input',()=>{if(words)words.textContent=amountWords(input.value);if(none)none.hidden=!!input.value.trim();const month=input.closest('.amount-field')?.querySelector('[data-guide=monthly]:disabled');if(month&&document.activeElement===input){month.disabled=false;month.textContent='This is for one month: × 12';}});
  input.addEventListener('blur',()=>{const v=uiAmount(input.value);if(isFinite(v)&&String(input.value).trim()){const abs=String(Math.abs(v)).replace(/\.(\d)$/,'.$10');input.value=(v<0?'-':'')+moneyInput(abs);if(words)words.textContent=amountWords(input.value);}});
 });
 document.querySelectorAll('[data-fstep]>summary').forEach(s=>s.addEventListener('click',()=>{const d=s.parentElement;if(d.open){openStep='';return;}openStep=d.dataset.fstep;document.querySelectorAll('[data-fstep][open]').forEach(x=>{x.open=false;});}));
 document.querySelectorAll('[data-step]').forEach(box=>box.addEventListener('change',()=>{const key=stepsKey(),done=new Set(doneSteps());box.checked?done.add(box.dataset.step):done.delete(box.dataset.step);openStep=null;try{localStorage.setItem(key,JSON.stringify([...done]));}catch{}const y=window.scrollY;render();window.scrollTo({top:y,behavior:'instant'});}));
 for(const [key,id] of [['arrears','arrears-details'],['deducted','tds-details'],['collected','tcs-details'],['holdings_2025','holdings-followup'],['has_bf_losses','bf-details']])document.querySelector('#answer-'+key)?.addEventListener('change',e=>document.querySelector('#'+id).hidden=e.target.value!=='yes');
 document.querySelector('#amount-self_interest')?.addEventListener('input',e=>{document.querySelector('#loan-box').hidden=!(uiAmount(e.target.value)>0);});
 for(const k of ['hra_received','hra_salary'])document.querySelector('#amount-'+k)?.addEventListener('blur',()=>showBoxProblem(document.querySelector('#amount-rent_paid')));
 document.querySelectorAll('[name=source]').forEach(x=>x.addEventListener('change',()=>{const box=document.querySelector('#parked');if(box)box.innerHTML=parkedNotice([...document.querySelectorAll('[name=source]:checked')].map(y=>y.value));document.querySelector('#source-message').hidden=true;}));
 document.querySelector('#answer-biz_kind')?.addEventListener('change',e=>{document.querySelector('#vehicle-box').hidden=e.target.value==='shop';document.querySelector('#shop-box').hidden=e.target.value==='vehicles';});
 document.querySelector('#answer-withholding')?.addEventListener('change',e=>document.querySelector('#credit-working').hidden=e.target.value!=='yes');
 document.querySelector('#guide-form')?.addEventListener('input',()=>{state.unsaved=true;const said=document.querySelector('#question-error');if(said)said.textContent='';});
 document.querySelector('#guide-form')?.addEventListener('submit',event=>{event.preventDefault();if(!readyToContinue(event.target))return;const back=!!focusTodo;runQuestionAction(async()=>{
  const old=question,was=answeredBefore(),bal=()=>String(state.result.regimes[state.result.comparison_choice||'new'].estimated_balance),before=bal();
  focusTodo=null;await saveQuestion();const steps=state.guide.steps,done=k=>state.data.guide.completed.includes(k);
  if(was&&bal()!==before)state.seen={id:state.data.profile.id,bal:bal(),was:before,what:names[old]};
  if(steps.includes('deductions')&&!done('deductions')&&old==='finish')question='deductions';
  else{      // straight to the next question still open; steps already answered are not walked through again
   const at=steps.indexOf(old),open=[...steps.slice(at+1),...steps.slice(0,Math.max(at,0))].find(k=>!done(k));
   if(old==='finish'||back||!open||was&&open==='finish')screen='result';else question=open;
  }
 });});
 document.querySelectorAll('#answer-compare_old').forEach(x=>{const say=()=>{const yes=x.querySelector(':checked')?.value==='yes';document.querySelector('#guide-form button[type=submit]').textContent=yes&&!state.data.guide.completed.includes('deductions')?'Next: deductions':'See estimate';};x.addEventListener('change',say);say();});
 document.querySelectorAll('.choices input').forEach(x=>x.addEventListener('change',()=>{const m=x.closest('fieldset').querySelector('.box-message');if(m)m.hidden=true;}));
 document.querySelectorAll('.amount-input input:not([readonly])').forEach(x=>{x.addEventListener('blur',()=>afterPress(()=>{if(x.isConnected&&(x.value.trim()||!x.form?.dataset.asked))showBoxProblem(x);}));x.addEventListener('input',()=>{if(x.hasAttribute('aria-invalid')||!document.querySelector('#msg-'+x.id.replace('amount-',''))?.hidden)showBoxProblem(x);});if(x.value)showBoxProblem(x);});
 document.querySelector('#answer-return_kind')?.addEventListener('change',e=>document.querySelector('#first-return-box').hidden=!['revised','updated'].includes(e.target.value));
 document.querySelector('#answer-method')?.addEventListener('change',e=>document.querySelector('#actual-expenses').hidden=e.target.value!=='actual');
 document.querySelector('#answer-extra_payments')?.addEventListener('change',e=>document.querySelector('#payment-records').hidden=e.target.value!=='yes');
}
navigate=async function(view){screen=view==='overview'||view==='worksheet'||view==='reconcile'?'result':'questions';question=view==='foreign'?'assets':view==='profile'?'sources':question;render();};
openNewProfile=function(){
 if(!state.session.unlocked){openVault();return;}
 const years=(state.session.years||[]).slice().reverse(),pick=preferredPeriod||(isSample(state.data.profile.id)?state.session.suggested:state.data.profile.period);preferredPeriod=null;
 modal('Start your return',`<p>It is saved on this device, locked with your passphrase.</p><form id="simple-new">${input('name','A name for this return','','text','For example: My return or a family member’s name','required maxlength="80"')}<div class="field"><label for="new-period">Which year’s income?</label><select id="new-period" name="period">${years.map(y=>`<option value="${esc(y.id)}" ${y.id===pick?'selected':''}>${esc(y.year_line)} — income ${esc(y.range)}${y.provisional?' (new Act)':''}</option>`).join('')}</select><small>Pick the year the income was earned in. Returns for different years are kept separately. For a year still running, enter what you expect to earn: you get an estimate and an advance-tax plan.</small></div><div class="form-actions"><button class="btn primary" type="submit">Start with my income</button></div></form>`);
 dialog.querySelector('form').addEventListener('submit',async e=>{e.preventDefault();await dialogTask(async()=>{const form=new FormData(e.target),name=form.get('name'),period=form.get('period')||'ay2026-27';adopt(await json('/api/returns',{method:'POST',body:JSON.stringify({name,period,business_mode:'none',foreign_assets:false,income_types:[]})}));await refreshReturns();question='sources';screen='questions';dialog.close();render();});});
};
function manageReturns(){modal('My returns',`<p class="small muted">Separate numbers for each person. Saved returns stay encrypted on this device.</p>${state.session.unlocked?`<div class="record-list">${state.returns.map(p=>`<div><strong>${esc(p.name)}</strong><button class="btn compact" data-guide="load" data-id="${esc(p.id)}">Open</button></div>`).join('')}</div><div class="form-actions"><button class="btn" data-action="backup">Encrypted backup</button><button class="btn primary" data-action="new-profile">New return</button></div>`:'<button class="btn primary" data-action="vault">Open / create my vault</button>'}<details class="quiet-details"><summary>Try an example</summary>${samples.map(([id,label])=>`<p><button class="btn" data-guide="load" data-id="${id}">${esc(label)}</button></p>`).join('')}</details>`);}
function openManualPortal(){
 const saved=state.data.portal_snapshots?.find(x=>x.regime==='new');
 const primary=['business','total_income','normal_tax','special_tax','rebate','cess','annual_tax','foreign_credit','payments','balance'];const keys=Object.keys(state.session.comparison_fields);
 modal('Check your portal computation',`<p class="small muted">Same AY and regime. Leave a box blank if you do not have that total; use 0 only when the portal shows zero.</p><form id="manual-portal">${select('regime','Regime in the portal',[['new','New'],['old','Old']],saved?.regime||'new')}${input('source','Where these totals came from',saved?.source||'Portal Part B-TI / Part B-TTI','text','','required maxlength="240"')}<div class="form-grid portal-fields">${primary.map(k=>input(k,state.session.comparison_fields[k],saved?.values[k]??'','number','','step="0.01"')).join('')}</div><details class="quiet-details"><summary>More totals: salary, surcharge, interest and fees</summary><div class="form-grid">${keys.filter(k=>!primary.includes(k)).map(k=>input(k,state.session.comparison_fields[k],saved?.values[k]??'','number','','step="0.01"')).join('')}</div></details><div class="form-actions"><button type="submit" class="btn primary">Compare totals</button></div></form>`);
 dialog.querySelector('#regime').addEventListener('change',e=>{const s=state.data.portal_snapshots?.find(x=>x.regime===e.target.value);for(const k of keys)dialog.querySelector('#'+k).value=s?.values[k]??'';dialog.querySelector('#source').value=s?.source||'Portal Part B-TI / Part B-TTI';});
 dialog.querySelector('form').addEventListener('submit',async e=>{e.preventDefault();await dialogTask(async()=>{const f=new FormData(e.target),values={};for(const k of keys)if(f.get(k)!=='')values[k]=f.get(k);if(!Object.keys(values).length)throw Error('Enter at least one portal amount.');const data=structuredClone(state.data),regime=f.get('regime');data.portal_snapshots=[...(data.portal_snapshots||[]).filter(s=>s.regime!==regime),{period:data.profile.period,regime,source:f.get('source'),captured_on:state.session.today,values}];await persistData(data);dialog.close();screen='result';render();});});
}
function manualAsset(id){
 const a=state.data.foreign_assets.find(x=>x.id===id);
 modal(a?'Edit holding record':'Add an account or holding',`<p class="small muted">Use your broker’s calendar-year ${yr().fa_year} statement. This is a local working record, not a complete portal FA row.</p><form id="manual-asset"><div class="form-grid">${input('name','Broker / bank / company name',a?.name||'','text','','required maxlength="200"')}${select('kind','What are you adding?',[['custodial','Broker / custody account → A2'],['equity','Company shares → A3'],['depository','Bank / deposit account → A1'],['other','Other foreign asset — review table']],a?.kind||'custodial')}${input('country','Country (two-letter code)',a?.country||'US','text','','required maxlength="2"')}${input('opened','Account opened / shares acquired',a?.opened||'','date','','required')}${input('account_last4','Account last 4 characters (optional)',a?.account_last4||'','text','','maxlength="4"')}${input('calendar_year','Calendar year',a?.calendar_year||yr().fa_year,'number','','required min="2000" max="2100"')}${input('initial_value','Initial investment / acquisition value (₹)',a?.initial_value??'','number','For equity; enter 0 for an account-only working record.','required min="0" step="0.01"')}${input('peak_value','Highest value during the calendar year (₹)',a?.peak_value??'','number','Find the peak balance / holding value in the statement.','required min="0" step="0.01"')}${input('closing_value','Value on 31 December (₹)',a?.closing_value??'','number','Use 0 if closed / fully sold before year-end.','required min="0" step="0.01"')}${input('gross_income','Gross income during the calendar year (₹)',a?.gross_income??'','number','Calendar-year dividends / interest; not an extra income input.','required min="0" step="0.01"')}${input('gross_proceeds','Gross sale / redemption proceeds (₹)',a?.gross_proceeds??'','number','Sale value, not gain. Use 0 if none.','required min="0" step="0.01"')}${input('source','Where you found these values',a?.evidence.source||'','text','Example: broker annual statement, pages 2–4.','required maxlength="240"')}${input('fx_evidence','How you converted the values to INR',a?.fx_evidence||'','text','Record SBI TT buying rates and applicable dates: acquisition, peak and year-end. Keep the detailed working.','required maxlength="300"')}</div><div class="final-checks">${check('confirmed','I checked the values, calendar year and conversion working.',a?.evidence.confirmed)}</div><div class="form-actions">${a?`<button type="button" class="btn danger" data-guide="delete-asset" data-id="${esc(a.id)}">Remove this record</button>`:''}<button class="btn primary" type="submit">Save record</button></div></form>`);
 dialog.querySelector('form').addEventListener('submit',async e=>{e.preventDefault();await dialogTask(async()=>{const f=new FormData(e.target),data=structuredClone(state.data),item={...(a||{id:crypto.randomUUID()}),name:f.get('name'),country:f.get('country').toUpperCase(),kind:f.get('kind'),opened:f.get('opened'),calendar_year:Number(f.get('calendar_year')),account_last4:f.get('account_last4'),fx_evidence:f.get('fx_evidence'),evidence:{source:f.get('source'),location:'Calendar-year foreign holding working',confirmed:f.has('confirmed')}};for(const key of ['initial_value','peak_value','closing_value','gross_income','gross_proceeds'])item[key]=f.get(key);data.foreign_assets=[...data.foreign_assets.filter(x=>x.id!==item.id),item];data.profile.foreign_assets=true;data.guide.completed=data.guide.completed.filter(k=>!['assets','finish'].includes(k));data.profile.income_complete=false;await persistData(data);dialog.close();render();});});
}
function manualPayment(id){
 const e=state.data.entries.find(x=>x.id===id);
 modal('Tax payment you made',`<p class="small muted">Use the challan receipt. Enter each payment separately so its date is preserved.</p><form>${select('category','Payment type',[['advance_tax','Advance tax'],['self_assessment','Self-assessment tax']],e?.category||'advance_tax')}${input('amount','Amount paid (₹)',e?.amount??'','number','','required min="0" step="0.01"')}${input('date','Payment date',e?.date||'','date','','required')}${input('source','BSR code and challan number (optional)',/^Challan receipt$/.test(e?.evidence.source||'')?'':e?.evidence.source||'','text','Both are on the receipt. The portal asks for them, so noting them here saves looking again.','maxlength="240"')}<div class="form-actions">${e?`<button type="button" class="btn danger" data-guide="delete-payment" data-id="${esc(e.id)}">Remove this payment</button>`:''}<button class="btn primary" type="submit">Save this payment</button></div></form>`);
 dialog.querySelector('form').addEventListener('submit',async ev=>{ev.preventDefault();await dialogTask(async()=>{const f=new FormData(ev.target),data=structuredClone(state.data);const item={...(e||{id:crypto.randomUUID()}),category:f.get('category'),amount:f.get('amount'),date:f.get('date'),label:'Tax payment',evidence:{source:f.get('source').trim()||'Challan receipt',location:'Challan receipt',confirmed:true}};data.entries=[...data.entries.filter(x=>x.id!==item.id),item];data.guide.completed=data.guide.completed.filter(k=>k!=='finish');await persistData(data);dialog.close();render();});});
}
function freelanceExample(){const v=Number(state.guide.fields.freelance_receipts.value||0);return v?`<p>Your clients paid ${inr(v)}, so the profit is ${inr(v/2)}.</p>`:'<p>For example, ₹14 lakh from clients gives a profit of ₹7 lakh.</p>';}
function creditWorking(){
 return `<details class="quiet-details"><summary>Advanced: use an already-reviewed Form 67 credit</summary><p>You can skip this. The tax taken abroad is recorded above; an Indian credit depends on the tax on that same income, treaty limits and Form 67. Use this section only if you already have that working.</p><div class="record-list">${state.data.foreign_taxes.map(c=>`<div><span><strong>${esc(c.country)} · ${esc(c.income_source)}</strong><small>Foreign tax ${inr(c.foreign_tax_inr)} · ${c.evidence.confirmed?'reviewed':'needs review'}</small></span><button type="button" class="btn compact" data-guide="credit" data-id="${esc(c.id)}">Edit</button></div>`).join('')}</div><button type="button" class="btn" data-guide="credit">Add credit working</button>${answer('credit_reviewed','Have you reviewed all overseas withholding and credit claims?',[['unknown','Not yet'],['yes','Yes']],state.data.guide.answers.credit_reviewed||'unknown')}<p class="field-note">If you do not have the working yet, leave this for later. No credit is invented, and the balance stays incomplete.</p></details>`;
}
function manualCredit(id){
 const c=state.data.foreign_taxes.find(x=>x.id===id);
 modal('Foreign-tax credit working',`<p class="small muted">Use one record per country and income source. Copy the reviewed allocation from your Form 67 / Schedule FSI working. This does not file Form 67.</p><form><div class="form-grid">${input('country','Country code',c?.country||'US','text','','required maxlength="2"')}${input('income_source','Income source',c?.income_source||'','text','For example: dividends from a US broker.','required maxlength="200"')}${input('foreign_tax_inr','Overseas tax paid (₹)',c?.foreign_tax_inr??'','number','Gross foreign withholding / payment, converted with the applicable rate.','required min="0" step="0.01"')}${input('treaty_cap_inr','Maximum foreign tax permitted by the treaty (₹)',c?.treaty_cap_inr??'','number','Use the applicable DTAA article and your taxpayer status; not automatically the withheld amount.','required min="0" step="0.01"')}${input('indian_tax_new','Indian tax attributable to this income — new regime (₹)',c?.indian_tax_new??'','number','Use the reviewed Indian allocation after relevant tax relief. Do not enter total Indian tax for all income.','required min="0" step="0.01"')}${input('indian_tax_old','Indian allocation — old regime (₹)',c?.indian_tax_old??'','number','Enter the separately reviewed old-regime allocation, including 0 if applicable.','required min="0" step="0.01"')}${input('attribution_evidence','Where is the allocation / treaty working?',c?.attribution_evidence||'','text','','required maxlength="500"')}${input('source','Where is the withholding proof?',c?.evidence.source||'','text','Keep the certificate / broker statement for Form 67.','required maxlength="240"')}</div><div class="final-checks">${check('form67_ready','I reviewed Form 67 details, supporting proof and filing timing.',c?.form67_ready)}${check('disputed','This foreign tax is disputed; exclude the credit.',c?.disputed)}${check('confirmed','I checked this source-by-source allocation.',c?.evidence.confirmed)}</div><div class="form-actions">${c?`<button type="button" class="btn danger" data-guide="delete-credit" data-id="${esc(c.id)}">Remove this credit working</button>`:''}<button class="btn primary" type="submit">Save credit working</button></div></form>`);
 dialog.querySelector('form').addEventListener('submit',async event=>{event.preventDefault();await dialogTask(async()=>{const f=new FormData(event.target),data=structuredClone(state.data),item={...(c||{id:crypto.randomUUID()}),country:f.get('country').toUpperCase(),income_source:f.get('income_source'),foreign_tax_inr:f.get('foreign_tax_inr'),treaty_cap_inr:f.get('treaty_cap_inr'),indian_tax_new:f.get('indian_tax_new'),indian_tax_old:f.get('indian_tax_old'),attribution_evidence:f.get('attribution_evidence'),form67_ready:f.has('form67_ready'),disputed:f.has('disputed'),evidence:{source:f.get('source'),location:'Reviewed Form 67 / FSI working',confirmed:f.has('confirmed')}};data.foreign_taxes=[...data.foreign_taxes.filter(x=>x.id!==item.id),item];data.profile.foreign_tax_reviewed=false;data.profile.income_complete=false;data.guide.completed=data.guide.completed.filter(k=>!['foreign','finish'].includes(k));await persistData(data);dialog.close();render();});});
}
function showRecords(key){
 const entries=state.data.entries.filter(e=>e.role==='input'&&(!key||e.category===key));
 modal('Existing detailed records',`<p class="small muted">These records are preserved. Dated, imported or foreign-currency records cannot be replaced by an annual total.</p><div class="record-list">${entries.map(e=>`<div><span><strong>${esc(fieldLabel(e.category))} · ${inr(e.amount)}</strong><small>${esc(e.evidence.source)} · ${e.evidence.confirmed?'confirmed':'not yet counted'}</small></span>${!e.evidence.confirmed?`<button class="btn compact" data-guide="confirm-record" data-id="${esc(e.id)}">Confirm</button>`:''}<button class="btn compact" data-action="entry" data-id="${esc(e.id)}">Edit</button></div>`).join('')}</div>`);
}
document.addEventListener('click',async event=>{
 const target=event.target.closest('[data-guide]');if(!target)return;
 const action=target.dataset.guide;
 if(action==='zero'){const zero=document.querySelector('#amount-'+target.dataset.key);zero.value='0';target.hidden=true;zero.dispatchEvent(new Event('input',{bubbles:true}));const w=document.querySelector('#words-'+target.dataset.key);if(w)w.textContent='';const m=document.querySelector('#msg-'+target.dataset.key);if(m)m.hidden=true;state.unsaved=true;return;}
 if(action==='help'){const f=state.guide.fields[target.dataset.key];modal(f.label,`<h3>Where to find it</h3><p>${esc(f.help)}</p><h3>Where it goes in the ITR</h3><p>${esc(f.destination)}</p><button class="btn primary" data-action="close">Got it</button>`);return;}
 if(action==='manage'){await runQuestionAction(async()=>{if(!isSample(state.data.profile.id))await saveQuestion();manageReturns();});return;}
 if(['start','start-new','start-doc'].includes(action)){dialog.close();await runQuestionAction(async()=>{if(!isSample(state.data.profile.id))await saveQuestion();await openNewProfile();});if(action==='start-doc'&&!isSample(state.data.profile.id))openDocumentReader('any');return;}
 if(action==='asset-help'){modal('Where asset details go',assetInstructions());return;}
 if(action==='rules'){await dialogTask(openRulesUpdate);return;}
 if(action==='undo'){await runQuestionAction(async()=>{const u=state.undo;state.undo=null;await persistData(u.data);});notice('Taken out. Your answers are as they were before.');return;}
 if(action==='undo-keep'){state.undo=null;target.closest('.undo-strip')?.remove();return;}
 if(action==='rename'){renameReturn();return;}
 if(action==='delete-return'){deleteReturn();return;}
 if(action==='support'){supportDialog();return;}
 if(action==='support-copy'){const ok=await copyText(SUPPORT.upi);target.textContent=ok?'Copied':'Select the ID to copy it';setTimeout(()=>{target.textContent='Copy UPI ID';},2500);return;}
 if(action==='support-paid'){supportThanks();return;}
 if(action==='filed-no'){answerFiled('no');target.closest('.support')?.remove();return;}
 if(action==='support-no'){try{localStorage.setItem('taxorax-support','no');}catch{}target.closest('.support')?.remove();return;}
 if(action==='compare'){await runQuestionAction(async()=>{await saveQuestion();const data=structuredClone(state.data);data.guide.answers.compare_old='yes';await persistData(data);question='deductions';screen='questions';});return;}
 if(action==='doc'){await runQuestionAction(async()=>{await saveQuestion();});openDocumentReader(target.dataset.kind);return;}
 if(action==='portal'){openManualPortal();return;}
 if(action==='check-sample'){const res=await api('/api/examples/notice-sample.pdf');await runCheck(await res.blob(),'',true);return;}
 if(action==='draft-file'){openDraftFile();return;}
 if(action==='advance'){await runQuestionAction(async()=>{await saveQuestion();screen='result';});document.querySelector('#advance-plan')?.scrollIntoView({block:'start'});return;}
 if(action==='credit'){await runQuestionAction(async()=>{await saveQuestion();manualCredit(target.dataset.id);});return;}
 if(action==='records'){showRecords(target.dataset.key);return;}
 if(action==='confirm-record'){await dialogTask(async()=>{const data=structuredClone(state.data);data.entries.find(x=>x.id===target.dataset.id).evidence.confirmed=true;await persistData(data);showRecords();render();});return;}
 if(action==='arrear'){await runQuestionAction(async()=>{await saveQuestion();render();manualArrear(target.dataset.id);});return;}
 if(action==='residency'){residencyWizard();return;}
 if(action==='year-end'){if(screen==='questions')await runQuestionAction(async()=>{await saveQuestion();});openYearEnd();return;}
 if(action==='to-values'){openStep='fill';render();document.querySelector('.portal-fill')?.scrollIntoView({block:'start'});return;}
 if(action==='monthly'||action==='another'){
  const box=document.querySelector('#amount-'+target.dataset.key),v=uiAmount(box.value);
  if(!(v>0)){box.focus();const m=document.querySelector('#msg-'+target.dataset.key);m.className='box-message hint';m.textContent=action==='monthly'?'Type the amount for one month first.':'Type the first amount, then press this.';m.hidden=false;return;}
  if(action==='monthly'){box.value=moneyInput(String(Math.round(v*1200)/100));target.disabled=true;target.textContent='Multiplied by 12';}
  else{box.value=box.value.trim().replace(/\+\s*$/,'')+' + ';box.focus();box.setSelectionRange(box.value.length,box.value.length);return;}
  box.dispatchEvent(new Event('input',{bubbles:true}));box.dispatchEvent(new Event('blur'));return;
 }
 if(action==='checked-again'){await runQuestionAction(async()=>{await persistGuided(await json('/api/guided/apply',{method:'POST',body:JSON.stringify({data:state.data,step:'finish',values:{},answers:{income_complete:'yes',reconciled:'yes'}})}));});return;}
 if(action==='updated'){await runQuestionAction(async()=>{await saveQuestion();render();manualUpdated();});return;}
 if(action==='al'){await runQuestionAction(async()=>{await saveQuestion();render();manualAl();});return;}
 if(action==='vehicle'){await runQuestionAction(async()=>{await saveQuestion();render();manualVehicle(target.dataset.id);});return;}
 if(action==='delete-vehicle'){await dialogTask(async()=>{const data=structuredClone(state.data);data.vehicles=data.vehicles.filter(x=>x.id!==target.dataset.id);data.guide.completed=data.guide.completed.filter(k=>!['business','finish'].includes(k));data.profile.income_complete=false;await persistData(data);dialog.close();render();});return;}
 if(action==='delete-arrear'){await dialogTask(async()=>{const data=structuredClone(state.data);data.arrears=data.arrears.filter(x=>x.id!==target.dataset.id);data.guide.completed=data.guide.completed.filter(k=>!['salary','finish'].includes(k));await persistData(data);dialog.close();render();});return;}
 if(action==='sale'){await runQuestionAction(async()=>{await saveQuestion();render();manualSale(target.dataset.id);});return;}
 if(action==='delete-sale'){await dialogTask(async()=>{const data=structuredClone(state.data);data.sales=data.sales.filter(x=>x.id!==target.dataset.id);data.guide.completed=data.guide.completed.filter(k=>!['sales','finish'].includes(k));data.profile.income_complete=false;await persistData(data);dialog.close();render();});return;}
 if(action==='asset'||action==='payment'){await runQuestionAction(async()=>{await saveQuestion();render();if(action==='asset')manualAsset(target.dataset.id);else manualPayment(target.dataset.id);});return;}
 if(action==='delete-asset'||action==='delete-payment'||action==='delete-credit'){await dialogTask(async()=>{const data=structuredClone(state.data),key=action==='delete-asset'?'foreign_assets':action==='delete-credit'?'foreign_taxes':'entries';data[key]=data[key].filter(x=>x.id!==target.dataset.id);data.guide.completed=data.guide.completed.filter(k=>!['assets','foreign','payments','finish'].includes(k));data.profile.foreign_tax_reviewed=false;data.profile.income_complete=false;data.profile.reconciliation_complete=false;await persistData(data);dialog.close();render();});return;}
 await runQuestionAction(async()=>{
  if(action==='lock'){document.body.classList.add('locking');try{if(!isSample(state.data.profile.id))await saveQuestion();await json('/api/lock',{method:'POST'});state.session.unlocked=false;forgetReturn();screen='home';await loadReturn('demo-simple');dialog.close();document.querySelector('#dialog-content').replaceChildren();}finally{document.body.classList.remove('locking');}return;}
  if(action==='load'){if(!leaveDraft())return;question='sources';screen=isSample(target.dataset.id)?'result':'home';await loadReturn(target.dataset.id);dialog.close();return;}
  await saveQuestion();
  if(action==='questions')screen='questions';
  if(action==='result')screen='result';
  if(action==='file')screen='file';
  if(action==='check'){screen='check';if(state.check?.doc&&state.check.for!==state.data.profile.id+':'+state.revision)await compareCheck();}
  if(action==='home')screen='home';
  if(action==='jump'){question=target.dataset.key;screen='questions';focusTodo=target.dataset.todo||null;}else focusTodo=null;
  const to=action==='jump'?target.dataset.to:null;if(to)setTimeout(()=>document.querySelector('#'+to)?.scrollIntoView({block:'start'}),0);
  if(action==='back'){const steps=state.guide.steps;question=steps[Math.max(steps.indexOf(question)-1,0)];}
 });
});
registerTools=function(){
 if(!document.modelContext?.registerTool)return;
 try{
  document.modelContext.registerTool({name:'read_tax_computation_status',description:'Read only the current tax period, form and unresolved-item count. No financial amounts or identifiers.',inputSchema:{type:'object',properties:{},additionalProperties:false},annotations:{readOnlyHint:true},execute(input){if(Object.keys(input||{}).length)throw Error('No parameters accepted.');return{period:state.data.profile.period,form:state.result.form,status:state.result.status,unresolved:state.result.blockers.length};}});
  document.modelContext.registerTool({name:'navigate_tax_workspace',description:'Show the questions or estimate screen, without changing return values. Refuses navigation if the current question has unsaved edits.',inputSchema:{type:'object',properties:{view:{type:'string',enum:['questions','result']}},required:['view'],additionalProperties:false},execute(input){if(!input||!['questions','result'].includes(input.view)||Object.keys(input).some(k=>k!=='view'))throw Error('Invalid view.');if(state.unsaved)throw Error('Save the current question with Continue first.');screen=input.view;render();return{view:screen};}});
 }catch{/* Optional browser standard. */}
};
window.addEventListener('beforeunload',event=>{if((state.unsaved&&!isSample(state.data?.profile.id))||draftStarted()){event.preventDefault();event.returnValue='';}});
start();
function updateBanner(){return `<div class="update-banner" role="status"><strong>KhudTaxBharo has been updated on this computer.</strong> <span>To use the new version, close the KhudTaxBharo window and open <b>Start KhudTaxBharo</b> again (it restarts itself). Your saved returns are not affected.</span></div>`;}
function showUpdateBanner(){if(state.session?.outdated&&!document.querySelector('.update-banner'))document.querySelector('#app')?.insertAdjacentHTML('afterbegin',updateBanner());}
setInterval(async()=>{
 try{const open=state.session?.unlocked,current=await(await fetch('/api/session')).json();if(state.session)state.session.outdated=current.outdated;showUpdateBanner();if(!open||!state.session?.unlocked)return;if(!current.unlocked){state.session.unlocked=false;forgetReturn();dialog.close();document.querySelector('#dialog-content').replaceChildren();screen='home';await loadReturn('demo-simple');notice('Locked after 15 minutes without activity. Enter your passphrase to open it again.');}}catch{/* No background network beyond loopback. */}
},30000);
