'use strict';
const $=id=>document.getElementById(id),modules=[['project_control_center','कार्य केंद्र','Project Control Center'],['projects','पोर्टफोलियो','Portfolio'],['overlay_workstreams','अतिरिक्त दर्ज कार्यक्षेत्र','Additional indexed workstreams'],['conversations','बातचीत','Conversations'],['search','सभी ज्ञान में खोज','Global search'],['context','प्रोजेक्ट संदर्भ','Project context'],['graph','ज्ञान ग्राफ','Knowledge graph'],['hybrid','रूटिंग सुझाव','Routing evidence'],['research','रिसर्च','Research'],['science','वैज्ञानिक खोज','Scientific discovery'],['patents','पेटेंट व आविष्कार','Patent and invention'],['economics','आर्थिक ज्ञान','Economic intelligence'],['revenue_intelligence','रेवेन्यू इंटेलिजेंस','Revenue Intelligence'],['decisions','निर्णय','Decisions'],['tasks','कार्य','Tasks'],['documents','दस्तावेज़','Documents'],['resources','संसाधन','Resources'],['agents','AI एजेंट','AI agents'],['automation','ऑटोमेशन','Automation'],['audit','ऑडिट','Audit'],['recovery','बैकअप','Backup']];
const literalOps=new Set(['search','research','science','patents','economics','hybrid']);
let lang='hi',generation=0,active=false,offset=0,lastPanel='projects',lastRead=null,summaryCounts=null;const t=(hi,en)=>lang==='hi'?hi:en;
function node(tag,text){let n=document.createElement(tag);if(text!=null)n.textContent=String(text);return n}
let controlCenterState=null;
function clear(){controlCenterState=null;revenueClear();generation++;active=false;lastRead=null;summaryCounts=null;$('workspace').hidden=true;$('login').hidden=false;$('logout').hidden=true;$('out').replaceChildren();$('metrics').replaceChildren();$('project').replaceChildren();$('migration').textContent='';$('q').value='';$('project-q').value='';$('password').value='';$('signin-code').value='';$('email').value='';$('authority').textContent='';$('heading').textContent='';$('panel-purpose').textContent='';$('panel-state').textContent=''}
async function api(body){const requestGeneration=generation;const r=await fetch('/api/portfolio',{method:'POST',credentials:'same-origin',cache:'no-store',redirect:'error',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});if(r.status===401){if(requestGeneration===generation)clear();throw Error(t('सत्र समाप्त या अनुमति नहीं।','Session ended or denied.'))}if(!r.ok)throw Error(t('निजी सेवा अभी उपलब्ध नहीं।','Private service unavailable.'));return r.json()}
const purpose={
 project_control_center:['मालिक द्वारा समीक्षित प्रोजेक्ट, कार्य और नवीनतम लिंक; ऐतिहासिक रिकॉर्ड अलग।','Owner-reviewed project, task and latest-link index; historical records remain separate.'],
 overlay_workstreams:['अलग इंडेक्स में दर्ज कार्यक्षेत्र; मंज़ूर प्रोजेक्ट सदस्यता या वर्तमान काम का प्रमाण नहीं।','Separate indexed workstream candidates; not approved project membership or active work.'],
 source_coverage:['मूल आर्काइव में मंज़ूर स्रोतों की जाँच; सदस्यता या अधूरे डेटा की घोषणा नहीं।','Coverage of approved sources in the base archive; not a membership or missing-data claim.'],
 projects:['सभी ऐतिहासिक प्रोजेक्ट और उनके रिकॉर्ड; संदर्भ चुनकर मंज़ूर स्रोत देखें।','Browse historical projects; open context and approved sources.'],
 conversations:['आयातित बातचीत की सूची; मूल संदेश और उसका स्रोत हैश खोलें।','Browse imported conversations and open original message evidence.'],
 search:['पूरे आर्काइव की स्पष्ट शब्द खोज; परियोजना मैपिंग का दावा नहीं।','Literal archive search; results are not project assignments.'],
 context:['चुने प्रोजेक्ट का दर्ज संदर्भ, ऐतिहासिक अगला कदम और मंज़ूर स्रोत।','Selected project registry context, recorded next step and approved sources.'],
 graph:['चुने प्रोजेक्ट से मंज़ूर बातचीत और सत्यापित संदेश का वास्तविक संबंध। यह पूरे ज्ञान का ग्राफ नहीं है।','Actual approved project-to-conversation-to-verified-message edges; not a complete knowledge graph.'],
 hybrid:['दर्ज प्रोजेक्ट और मंज़ूर स्रोतों के आधार पर रूटिंग प्रमाण; वैकल्पिक शब्द खोज अलग। स्वतः असाइनमेंट नहीं।','Recorded projects and approved evidence for routing; optional literal search separately. No automatic assignment.'],
 research:['दर्ज रिसर्च प्रोजेक्ट, मंज़ूर स्रोत और प्रमाण कवरेज; वैकल्पिक शब्द खोज। नई रिसर्च स्वतः नहीं चलती।','Recorded research projects, approved sources and evidence coverage; optional literal search. No new research executes.'],
 science:['दर्ज वैज्ञानिक प्रोजेक्ट और मंज़ूर स्रोत; वैकल्पिक शब्द खोज। वैज्ञानिक सत्यापन अलग है।','Recorded science projects and approved sources; optional literal search. Scientific validation is separate.'],
 patents:['दर्ज आविष्कार/पेटेंट प्रोजेक्ट और मंज़ूर स्रोत; वैकल्पिक शब्द खोज। पंजीकृत पेटेंट का प्रमाण नहीं।','Recorded invention/patent projects and approved sources; optional literal search. Not patent registration proof.'],
 revenue_intelligence:['कमाई के मॉडल, मंज़ूर स्रोतों और संभावित अवसरों की अलग समीक्षा। कोई व्यापार या भुगतान नहीं।','Review revenue models, approved source evidence and potential opportunities separately. No trading or payment.'],
 economics:['दर्ज आर्थिक प्रोजेक्ट और मंज़ूर स्रोत; वैकल्पिक शब्द खोज। लाइव बाजार या वित्तीय सलाह नहीं।','Recorded economic projects and approved sources; optional literal search. Not live markets or advice.'],
 decisions:['दर्ज प्रोजेक्ट स्थिति, स्रोत भरोसा और शासन टिप्पणी; निर्णय अनुमोदन अभी नहीं।','Recorded project status, source confidence and governance notes; no decision approval.'],
 tasks:['ऐतिहासिक अगला कदम; इसे लाइव कार्य या डेडलाइन न मानें।','Recorded next action; not a live task or deadline.'],
 documents:['ऐतिहासिक अटैचमेंट मेटाडेटा और अनसुलझे संदर्भ; फाइल खोलना उपलब्ध नहीं।','Historical attachment metadata and unresolved references; no file download.'],
 typed_graph:['चुने प्रोजेक्ट के अलग से सत्यापित टाइप्ड संबंध; कोई लाइव अनुमोदन नहीं।','Separately reviewed typed relationships in selected project; no live approval.'],
 attachment_summary:['अटैचमेंट मेटाडेटा, सटीक और अनसुलझे संदर्भ; फाइल नहीं।','Attachment metadata, exact and unresolved references; no files.'],
 attachment_page:['चुनी बातचीत के संदर्भ; प्रोजेक्ट मैपिंग नहीं।','Selected conversation references; not project mapping.'],
 capture_status:['कैप्चर स्टेजिंग, संदेश सामग्री और अलग मंजूरी की स्थिति; सत्यापन न हो तो अज्ञात।','Capture staging, body storage and separate admission status; unknown until verified.'],
 increment_summary:['ऐतिहासिक इन्क्रिमेंट 001 मेटाडेटा; v2 रीड नहीं जुड़ा।','Historical increment 001 metadata; v2 reader not bound.'],
 increment_page:['चुनी बातचीत के कैप्चर संस्करण, केवल मेटाडेटा।','Captured versions of selected conversation, metadata only.'],
 resources:['संसाधन सूची, उपलब्धता और लागत अभी जुड़े नहीं।','Resource inventory, availability and costs are not bound.'],
 agents:['लाइव एजेंट रन, स्थिति और नियंत्रण अभी जुड़े नहीं।','Live agent runs, status and controls are not bound.'],
 automation:['लाइव ऑटोमेशन, शेड्यूल और निष्पादन अभी जुड़े नहीं।','Live schedules, automations and executions are not bound.'],
 audit:['वर्तमान सीमित डेटाबेस रीड और गिनती की स्थिति; स्वतंत्र मिलान अभी नहीं।','Current restricted reader and counts; independent reconciliation is not bound.'],
 recovery:['आयात गिनती देख सकते हैं; बैकअप और रिस्टोर ड्रिल का लाइव प्रमाण नहीं।','View import counts; no bound live backup or restore proof.'],
 source_associations:['स्रोत संबंध समीक्षा उम्मीदवार; कोई मंज़ूर सदस्यता, वर्तमान काम या कार्रवाई नहीं।','Evidence-backed source association review candidates; no approved membership, current work or action.'],
 candidate_review_list:['ऐतिहासिक निर्णय या कार्य के उम्मीदवार; अभी कोई अनुमोदन या काम शुरू नहीं।','Historical decision or task candidates; no approval or execution.'],
 candidate_review_detail:['स्रोत, ऐतिहासिक तारीख और सत्यापित संदर्भ; वर्तमान स्थिति अज्ञात।','Source, historical date and verified reference; current status unknown.'],
 project_evidence_browse:['सत्यापित मंज़ूर स्रोत सूची; केवल चुना हुआ प्रोजेक्ट।','Verified approved source list; selected project only.'],
 approved_conversation_index:['चुने प्रोजेक्ट की मंज़ूर स्रोत बातचीत का स्पष्ट समूह; विषय या तथ्य का अनुमान नहीं।','Explicit grouping of approved source conversations for the selected project; no inference of topic or fact.'],
 project_evidence_search:['चुने प्रोजेक्ट के मंज़ूर स्रोतों में शब्द खोज।','Search only approved sources of selected project.'],
 project_evidence:['मूल प्रोजेक्ट स्रोत की स्पष्ट हैश जाँच।','Explicit hash-checked project source reveal.'],
 evidence:['मूल संदेश का स्रोत हैश जाँचें; तथ्य की सत्यता अलग है।','Original message hash check; factual accuracy is separate.']};
const unavailable=new Set(['resources','agents','automation']);
function action(label,fn){const b=node('button',label);b.type='button';b.onclick=fn;return b}
function panel(op){lastPanel=op;$('heading').textContent=modules.find(x=>x[0]===op)?.[lang==='hi'?1:2]||({typed_graph:t('टाइप्ड ज्ञान संबंध','Typed knowledge relationships'),attachment_summary:t('अटैचमेंट मेटाडेटा','Attachment metadata'),attachment_page:t('बातचीत के अटैचमेंट संदर्भ','Conversation attachment references'),capture_status:t('अलग कैप्चर की स्थिति','Separate capture status'),increment_summary:t('ऐतिहासिक इन्क्रिमेंट','Historical increment'),increment_page:t('कैप्चर मेटाडेटा','Capture metadata'),source_coverage:t('मंज़ूर स्रोत कवरेज','Approved source coverage'),source_associations:t('ऐतिहासिक स्रोत संबंध समीक्षा','Historical source association review'),candidate_review_list:t('ऐतिहासिक समीक्षा कतार','Historical review queue'),candidate_review_detail:t('ऐतिहासिक उम्मीदवार विवरण','Historical candidate detail'),approved_conversation_index:t('मंज़ूर बातचीत सूचकांक','Approved conversation index'),project_evidence_browse:t('मंज़ूर स्रोत','Approved sources'),project_evidence_search:t('प्रोजेक्ट स्रोत खोज','Project source search'),project_evidence:t('मूल प्रोजेक्ट स्रोत','Original project evidence'),evidence:t('मूल प्रमाण','Evidence'),conversation:t('बातचीत के संदेश','Conversation messages')})[op]||t('प्रमाण','Evidence');$('panel-purpose').textContent=purpose[op]?t(...purpose[op]):'';$('panel-state').textContent=unavailable.has(op)?t('अभी नहीं जुड़ा','Not connected'):['decisions','tasks','context'].includes(op)?t('ऐतिहासिक रिकॉर्ड','Historical record'):literalOps.has(op)?t('शब्द-स्रोत खोज','Literal evidence search'):t('केवल पढ़ें','Read only');for(const b of $('modules').children)b.setAttribute('aria-pressed',String(b.dataset.op===op))}
function sourceNav(a,p){const g=generation,roster=topicRosterKey();const go=(op,extra={})=>{if(!active||generation!==g||topicRosterKey()!==roster||!sourceProject(p)||(revenueRoster.length&&!revenueHas(p))||(['approved_conversation_index'].includes(op)||extra.order!==undefined)&&!revenueHas(p))return;$('project').value=p;return run(op,{project_id:p,...extra})};a.append(action(t('मंज़ूर बातचीत सूचकांक','Approved conversation index'),()=>go('approved_conversation_index')),action(t('मंज़ूर स्रोत समयरेखा','Approved source timeline'),()=>go('project_evidence_browse',{offset:0,order:'conversation_updated_desc'})),action(t('मंज़ूर स्रोत सूची','Approved source list'),()=>go('project_evidence_browse',{offset:0})),action(t('स्रोत संबंध','Source relationships'),()=>go('graph',{offset:0})),action(t('टाइप्ड ज्ञान संबंध','Typed knowledge relationships'),()=>go('typed_graph',{offset:0})))}
function registryCards(data,op){const g=generation,roster=topicRosterKey(),current=p=>active&&generation===g&&topicRosterKey()===roster&&sourceProject(p)&&(!revenueRoster.length||revenueHas(p));for(const r of data.items||[]){const a=node('article');a.append(node('h3',r.project_id+' · '+(r.name||'')));for(const [key,hi,en] of [['status','दर्ज स्थिति','Recorded status'],['next_action','दर्ज अगला कदम','Recorded next action'],['source_confidence','दर्ज स्रोत भरोसा','Recorded source confidence'],['governance_note','दर्ज शासन टिप्पणी','Recorded governance note'],['cluster','वर्ग','Cluster']]){a.append(node('h4',t(hi,en)),node('p',r[key]||t('रिकॉर्ड में नहीं','Not recorded')))}if(r.project_id){a.append(action(t('प्रोजेक्ट संदर्भ','Project context'),()=>{if(!current(r.project_id))return;$('project').value=r.project_id;return run('context',{project_id:r.project_id})}));sourceNav(a,r.project_id);if(['decisions','tasks'].includes(op))a.append(action(t('ऐतिहासिक समीक्षा कतार','Historical review queue'),()=>{if(current(r.project_id))return run('candidate_review_list',{project_id:r.project_id,kind:op==='decisions'?'DECISION':'TASK',offset:0})}))}$('out').append(a)}}
function inputLabel(root,id,hi,en,type='search'){const label=node('label',t(hi,en));label.htmlFor=id;const input=node('input');input.id=id;input.type=type;input.maxLength=200;root.append(label,input);return input}
function selectLabel(root,id,hi,en,options){const label=node('label',t(hi,en));label.htmlFor=id;const select=node('select');select.id=id;for(const [v,label] of options){const o=node('option',label);o.value=v;select.append(o)}root.append(label,select);return select}
// Generic evidence schematic; not a project photo, scientific illustration or AI-generated account.
// Only already-reviewed metadata counts; no raw body, URL, media request or cross-project inference.
function showcaseVisual(r,m){
 const p=r.id||r.project_id,box=node('div');box.className='showcase-visual';const tone=Array.from(r.cluster||'').reduce((a,c)=>(a+c.codePointAt(0))%3,0);box.dataset.tone=['ocean','indigo','forest'][tone];box.setAttribute('role','group');box.setAttribute('aria-label',t('प्रमाण की सामान्य रूपरेखा, वास्तविक परियोजना चित्र नहीं','Generic evidence schematic, not an actual project image'));
 const small=node('div',t('प्रमाण की रूपरेखा · वास्तविक चित्र नहीं','Evidence schematic · not an actual image'));small.className='showcase-visual-label';const category=node('span',r.cluster||t('वर्ग दर्ज नहीं','Cluster not recorded'));category.className='showcase-category';box.append(small,category);
 const diagram=node('div');diagram.className='showcase-diagram';
 for(const [amount,hi,en] of [[p,'दर्ज प्रोजेक्ट','Recorded project'],[m?String(m.approved_mapping_pairs):'—','मंज़ूर मैपिंग','Approved mappings'],[m?String(m.hash_verified_project_nodes):'—','हैश-जाँचे संदेश','Hash-checked messages']]){
  const item=node('div');item.className='showcase-node';item.append(node('strong',amount),node('span',t(hi,en)));diagram.append(item)
 }
 box.append(diagram,node('p',!m?t('कवरेज अज्ञात है; डैश का मतलब शून्य नहीं।','Coverage unknown; dash does not mean zero.'):m.approved_mapping_pairs===0?t('इस जाँच में मंज़ूर मैपिंग नहीं; डेटा गायब होने का प्रमाण नहीं।','No approved mapping in this check; not proof of missing data.'):t('संख्या इस सत्र की मंज़ूर स्रोत जाँच से; यह परिणाम या कवरेज की पूर्णता का प्रमाण नहीं।','Counts from this session’s approved-source check; not proof of outcomes or full coverage.')));return box
}
function showcaseExcerpt(x){const chars=Array.from(x||'');return chars.length>180?chars.slice(0,180).join('')+'…':chars.join('')}
function showcaseRecorded(card,r){
 const badge=node('span',r.status||t('स्थिति दर्ज नहीं','Status not recorded'));badge.className='history-badge';card.append(badge,node('p',t('दर्ज वर्ग: ','Recorded cluster: ')+(r.cluster||t('रिकॉर्ड में नहीं','Not recorded'))));
 const description=node('p',t('दर्ज अगला कदम: ','Recorded next action: ')+(showcaseExcerpt(r.next_action)||t('रिकॉर्ड में नहीं','Not recorded')));description.className='showcase-excerpt';card.append(description);
 const confidence=node('p',t('दर्ज स्रोत भरोसा: ','Recorded source confidence: ')+(showcaseExcerpt(r.source_confidence)||t('रिकॉर्ड में नहीं','Not recorded')));confidence.className='showcase-excerpt';card.append(confidence);
 const provenance=node('p',t('मूल रिकॉर्ड की भाषा में संक्षिप्त अंश; AI सारांश या अनुवाद नहीं। वर्तमान स्थिति अज्ञात।','Short extracts in the original recorded language; not an AI summary or translation. Current status unknown.'));provenance.className='showcase-provenance';card.append(provenance)
}
function updateProjectSelect(){const select=$('project'),before=select.value;select.replaceChildren();for(const r of revenueRoster){const o=node('option',r.id+' · '+r.label);o.value=r.id;select.append(o)}select.value=revenueHas(before)?before:revenueRoster[0]?.id||''}
function verifiedContext(d,p){const r=d?.items?.[0];return sourceProject(p)&&d?.execution_authorized===false&&Array.isArray(d.items)&&d.items.length===1&&r?.project_id===p&&typeof r.name==='string'&&r.name.length<=1000&&['status','next_action','source_confidence','governance_note','cluster'].every(k=>r[k]===undefined||typeof r[k]==='string'&&r[k].length<=1000)}
// One owner-session view frame only. Never serialize query, selection or return identity.
function portfolioContextFrame(p){const roster=topicRosterKey();return revenueHas(p)&&portfolioViewState?.roster===roster&&portfolioViewState.selected===p?{portfolioContext:true,project_id:p,roster}:null}
function portfolioReturnFrame(args,b){const p=args.project_id,frame=portfolioContextFrame(p);return frame&&b?.portfolioContext===true&&b.project_id===p&&b.roster===frame.roster}
function addPortfolioBack(args,b){const lease=generation,p=args.project_id;const scoped=portfolioReturnFrame(args,b);$('out').prepend(action(t('पोर्टफोलियो पर लौटें','Back to portfolio'),()=>{if(!active||generation!==lease||lastPanel!=='context'||!sourceProject(p))return;const resume=scoped&&portfolioReturnFrame(args,b);return run('projects',{},0,resume?{portfolioFocus:p,roster:b.roster}:null)}))}
// A project-specific decision brief uses only existing validated registry/coverage; review questions are not findings.
const decisionCoverageModes=['','verified','mapped','unmapped','unknown'];
function decisionCoverageKind(m){return !m?'unknown':m.hash_verified_project_nodes>0?'verified':m.approved_mapping_pairs>0?'mapped':'unmapped'}
function decisionDesk(root,r,cov,go,close){
 root.replaceChildren();root.hidden=!r;if(!r)return null;
 const m=cov?.rows[r.id],head=node('h3',t('निर्णय कार्यपत्र · ','Decision brief · ')+r.id+' · '+r.label);head.tabIndex=-1;
 root.append(head,node('p',t('दर्ज ऐतिहासिक रिकॉर्ड और अलग मंज़ूर स्रोत। नीचे के उपयोग-पथ समीक्षा प्रश्न हैं, बिक्री, लाभ, तकनीकी तैयारी या वर्तमान स्थिति का सत्यापन नहीं।','Recorded historical registry and separate approved sources. The paths below are review questions, not verified sales, benefits, readiness or current status.')));
 const meta=node('div');meta.className='decision-desk-meta';
 historicalFields(meta,r,[['cluster','दर्ज वर्ग','Recorded cluster'],['status','दर्ज ऐतिहासिक स्थिति','Recorded historical status'],['next_action','दर्ज अगला कदम','Recorded next action'],['source_confidence','दर्ज स्रोत भरोसा','Recorded source confidence'],['governance_note','दर्ज शासन टिप्पणी','Recorded governance note']]);
 meta.append(node('p',t('मूल रिकॉर्ड की भाषा; स्वतंत्र सारांश या अनुवाद नहीं।','Original recorded language; not an independent summary or translation.')));
 evidenceBadge(r,m,meta);if(m&&sourceHash(cov.mappingManifest))meta.append(node('p',t('इस सत्र का मंज़ूर मैपिंग मैनिफेस्ट हैश: ','Approved mapping manifest hash in this session: ')+cov.mappingManifest));root.append(meta);
 const grid=node('div');grid.className='decision-desk-grid';
 const make=(hi,en,questions,actions)=>{const card=node('section');card.className='decision-desk-lens';card.append(node('h4',t(hi,en)));for(const [a,b] of questions)card.append(node('p',t(a,b)));for(const [a,b,op,extra] of actions)card.append(action(t(a,b),()=>go(op,extra)));grid.append(card)};
 make('रेवेन्यू की व्यवहार्यता','Revenue feasibility',[
  ['संभावित रास्ते जाँचें: अधिकार-साफ ज्ञान/डेटा उत्पाद, लाइसेंस योग्य संपत्ति, या ग्राहक-वित्तपोषित सेवा। इस प्रोजेक्ट पर इनमें से कोई भी स्वतः लागू नहीं माना गया।','Review possible routes: rights-cleared knowledge/data product, licensable asset, or buyer-funded service. None is automatically assigned to this project.'],
  ['पहले भुगतानकर्ता, डिलीवरी, माँग, अधिकार, कीमत/लागत, वैध भुगतान और निपटान का स्वतंत्र प्रमाण जुटाएँ। वास्तविक आय और व्यावसायिक तैयारी अज्ञात हैं।','First verify payer, deliverable, demand, rights, pricing/cost, lawful payout and settlement independently. Actual revenue and commercial readiness are unknown.']
 ],[['इसी प्रोजेक्ट की रेवेन्यू जाँच','Review revenue for this project','revenue_intelligence',{}]]);
 make('कनेक्टेड इंटेलिजेंस','Connected intelligence',[
  ['संबंधों में केवल मंज़ूर मैपिंग और अलग सत्यापित टाइप्ड संबंध देखें। समान वर्ग या नाम अपने-आप संबंध नहीं है।','Inspect only approved mappings and separately reviewed typed edges. Similar names or clusters do not establish relationships.'],
  ['मंज़ूर स्रोत की पहचान तथ्य की सत्यता या पूरी ज्ञान कवरेज का प्रमाण नहीं है।','Approved source identity is not proof of factual accuracy or full knowledge coverage.']
 ],[['इसी प्रोजेक्ट के स्रोत संबंध','Open this project’s source relationships','graph',{offset:0}],['इसी प्रोजेक्ट के टाइप्ड संबंध','Open this project’s typed relationships','typed_graph',{offset:0}],['इसी प्रोजेक्ट की मंज़ूर स्रोत सूची','Open this project’s approved sources','project_evidence_browse',{offset:0}]]);
 make('जन उपयोग और लाभ','Public usability and benefit',[
  ['प्रस्तावित जाँच: वास्तविक उपयोगकर्ता/लाभार्थी कौन, किस समस्या में मदद, अभी का समय/त्रुटि/पहुँच आधार, और मापनीय तुलना क्या है?','Proposed checks: who benefits, what problem is solved, what is the current time/error/access baseline, and what measurable comparison would demonstrate improvement?'],
  ['सुरक्षा, अनुमति, भाषा, पहुँच और उपयोगकर्ता परीक्षण अलग चाहिए। सार्वजनिक उपयोग, प्रभाव या लॉन्च-तैयारी इस रिकॉर्ड से स्थापित नहीं हैं।','Safety, permissions, language, accessibility and user testing require separate evidence. Public use, impact and launch readiness are not established by this record.']
 ],[['पूरा दर्ज प्रोजेक्ट संदर्भ','Open full recorded project context','context',{}],['दर्ज निर्णय और समीक्षा','Open recorded decisions and review','decisions',{}]]);
 make('रिसर्च, IP और AI स्थिति','Research, IP and AI status',[
  ['शोध की नवीनता, शोध परिणाम, पेटेंट/पुरस्कार, तकनीकी परीक्षण और अधिकार: स्वतंत्र प्रमाण आवश्यक, यहाँ अज्ञात।','Research novelty, results, patent/award, technical tests and rights require independent evidence; unknown here.'],
  ['AI निष्कर्ष/सारांश सेवा और वास्तविक फोटो इस पैनल में मंज़ूर रूप से जुड़ी नहीं हैं। सामान्य प्रमाण रूपरेखा वास्तविक चित्र नहीं है।','AI inference/summary service and actual photos are not approved and bound in this panel. Generic evidence schematics are not actual images.']
 ],[['इसी प्रोजेक्ट की मंज़ूर बातचीत','Open this project’s approved conversations','approved_conversation_index',{}],['दर्ज अगला कार्य देखें','Open recorded next tasks','tasks',{}]]);
 root.append(grid,action(t('निर्णय कार्यपत्र बंद करें','Close decision brief'),close));return head
}
function portfolio(data,{initialCoverage=false,returnFrame=null}={}){
 $('authority').textContent=typeof data?.authority==='string'?data.authority:'';const g=generation,roster=topicRosterKey(),current=()=>active&&generation===g&&lastPanel==='projects'&&topicRosterKey()===roster;
 // Use only the validated owner registry projection, not arbitrary response fields.
 const rows=revenueRoster.map(r=>({...r}));const hero=node('div');hero.className='showcase-hero';hero.append(node('h3',t('ज्ञान से प्रमाण, प्रमाण से निर्णय','From knowledge to evidence, from evidence to decisions')),node('p',t('दर्ज प्रोजेक्ट देखें, उनका मूल संदर्भ और अलग मंज़ूर स्रोत खोलें। कोई स्वतः शोध, पेटेंट या कमाई का दावा नहीं।','Explore recorded projects, their original context and separately approved sources. No automatic research, patent or revenue claim.')));const covStatus=node('p');covStatus.setAttribute('role','status');covStatus.setAttribute('aria-live','polite');hero.append(covStatus);$('out').append(hero);
 const topActions=node('div');topActions.className='showcase-top-actions';const tools=node('div');tools.className='filter-tools';const query=inputLabel(tools,'portfolio-filter','प्रोजेक्ट या वर्ग खोजें','Filter project or cluster');const statuses=[...new Set(rows.map(r=>r.status).filter(Boolean))].sort();const status=selectLabel(tools,'portfolio-status','दर्ज स्थिति','Recorded status',[['',t('सभी','All')],...statuses.map(v=>[v,v])]);const coverFilter=selectLabel(tools,'portfolio-coverage-filter','मंज़ूर स्रोत कवरेज','Approved source coverage filter',[['',t('सभी','All')],['verified',t('हैश-जाँचे स्रोत','Hash-verified sources')],['mapped',t('मैपिंग, हैश-जाँचा संदेश नहीं','Mapped, no hash-verified message')],['unmapped',t('इस जाँच में मैपिंग नहीं','No mapping in this check')],['unknown',t('कवरेज अज्ञात','Coverage unknown')]]);const count=node('p');count.setAttribute('aria-live','polite');const results=node('div');results.className='portfolio-cards showcase-grid';const desk=node('section');desk.className='decision-desk';desk.id='portfolio-decision-desk';desk.hidden=true;desk.setAttribute('aria-label',t('चुने प्रोजेक्ट का निर्णय कार्यपत्र','Selected project decision brief'));$('out').append(topActions,tools,count,desk,results);
 let revision=0,checking=false,checkState='UNKNOWN';
 const saved=portfolioViewState?.roster===roster?portfolioViewState:null;
 query.value=safeTopicQuery(saved?.query)?saved.query:'';status.value=statuses.includes(saved?.status)?saved.status:'';coverFilter.value=decisionCoverageModes.includes(saved?.coverage)?saved.coverage:'';let decisionProject=revenueHas(saved?.decision)?saved.decision:'';
 let focusOnce=returnFrame?.roster===roster&&saved?.selected===returnFrame.portfolioFocus&&revenueHas(returnFrame.portfolioFocus)?returnFrame.portfolioFocus:null;
 if(focusOnce)$('project').value=focusOnce;
 function remember(){if(current()&&rows.length)portfolioViewState={roster,query:safeTopicQuery(query.value)?query.value:'',status:statuses.includes(status.value)?status.value:'',coverage:decisionCoverageModes.includes(coverFilter.value)?coverFilter.value:'',decision:revenueHas(decisionProject)?decisionProject:'',selected:revenueHas($('project').value)?$('project').value:''}}

 const refreshBtn=action(t('मंज़ूर कवरेज अभी जाँचें','Check approved coverage now'),checkCoverage);topActions.append(action(t('मंज़ूर स्रोत कवरेज','Approved source coverage'),()=>{if(current())return run('source_coverage',{})}),refreshBtn,action(t('पोर्टफोलियो फिल्टर साफ करें','Clear portfolio filters'),()=>{if(!current())return;portfolioViewState=null;query.value='';status.value='';coverFilter.value='';decisionProject='';focusOnce=null;refresh();query.focus()}));refreshBtn.disabled=rows.length===0;
 function refresh(){if(!current())return;const turn=++revision;const c=!checking&&coverageCache?.ids===roster?coverageCache:null;
  covStatus.textContent=checking?t('मंज़ूर स्रोत कवरेज जाँची जा रही है; पुराने अंक नहीं दिखाए जा रहे।','Checking approved source coverage; previous counts are hidden.'):c?t('इस सत्र की अलग मंज़ूर स्रोत जाँच उपलब्ध; हर प्रोजेक्ट की संख्या अलग है।','Separate approved-source check available in this session; each project has its own counts.'):checkState==='UNBOUND'?t('मंज़ूर स्रोत कवरेज अभी जुड़ी नहीं; अज्ञात।','Approved source coverage is not bound; unknown.'):t('मंज़ूर स्रोत कवरेज अभी सत्यापित नहीं; अज्ञात।','Approved source coverage is not yet verified; unknown.');
  if(!safeTopicQuery(query.value))query.value='';if(status.value&&!statuses.includes(status.value))status.value='';if(!decisionCoverageModes.includes(coverFilter.value))coverFilter.value='';let focusTarget=null;const q=query.value.trim().toLocaleLowerCase();results.replaceChildren();const found=rows.filter(r=>(!status.value||r.status===status.value)&&(!coverFilter.value||decisionCoverageKind(c?.rows[r.id])===coverFilter.value)&&[r.id,r.label,r.cluster].some(v=>String(v||'').toLocaleLowerCase().includes(q)));if(!found.some(r=>r.id===decisionProject))decisionProject='';remember();count.textContent=found.length+' / '+rows.length+' '+t('ऐतिहासिक प्रोजेक्ट','historical projects');
  const briefButtons=new Map();let briefRevision=0;function drawBrief(focus=false){const lease=++briefRevision;const p=decisionProject,r=found.find(x=>x.id===p);const valid=()=>current()&&turn===revision&&lease===briefRevision&&decisionProject===p&&revenueHas(p)&&!!r;const go=(op,extra={})=>{if(!valid())return;$('project').value=p;remember();if(op==='revenue_intelligence'){if(!revenueState)revenueState={project:'',query:'',engine:'',filter:'all',assessments:new Map()};revenueState.project=p;revenueState.query='';revenueState.engine='';return run(op,{})}return run(op,{project_id:p,...extra},0,op==='context'?portfolioContextFrame(p):null)};const close=()=>{if(!valid())return;decisionProject='';remember();drawBrief();briefButtons.get(p)?.focus()};for(const [key,b] of briefButtons)b.setAttribute('aria-expanded',String(key===p));const h=decisionDesk(desk,r,c,go,close);if(focus&&h)h.focus()}
  for(const r of found){const card=node('article');card.className='showcase-card';card.append(showcaseVisual(r,c?.rows[r.id]),node('h3',r.id+' · '+r.label));showcaseRecorded(card,r);
   const go=(op,extra={})=>{if(!current()||turn!==revision||!revenueHas(r.id))return;const args={project_id:r.id,...extra};$('project').value=r.id;remember();return run(op,args,0,op==='context'?portfolioContextFrame(r.id):null)};
   const links=node('div');links.className='showcase-links';const contextBtn=action(t('संदर्भ खोलें','Open context'),()=>go('context'));contextBtn.className='showcase-primary';if(focusOnce===r.id)focusTarget=contextBtn;const brief=action(t('निर्णय कार्यपत्र','Review decision brief'),()=>{if(!current()||turn!==revision||!revenueHas(r.id))return;decisionProject=r.id;$('project').value=r.id;remember();drawBrief(true)});brief.setAttribute('aria-expanded','false');brief.setAttribute('aria-controls','portfolio-decision-desk');briefButtons.set(r.id,brief);links.append(brief,contextBtn,action(t('मंज़ूर स्रोत सूची','Approved source list'),()=>go('project_evidence_browse',{offset:0})),action(t('मंज़ूर बातचीत सूचकांक','Approved conversation index'),()=>go('approved_conversation_index')),action(t('मंज़ूर स्रोत समयरेखा','Approved source timeline'),()=>go('project_evidence_browse',{offset:0,order:'conversation_updated_desc'})),action(t('स्रोत संबंध','Source relationships'),()=>go('graph',{offset:0})),action(t('टाइप्ड ज्ञान संबंध','Typed knowledge relationships'),()=>go('typed_graph',{offset:0})));card.append(links);results.append(card)
  }
  if(!found.length)results.append(node('p',t('इस फिल्टर में कोई प्रोजेक्ट नहीं।','No projects match this filter.')));drawBrief();if(focusOnce){const target=focusTarget||query;focusOnce=null;target.focus()}
 }
 async function checkCoverage(){if(!current()||checking||!rows.length)return;checking=true;refreshBtn.disabled=true;refresh();try{const d=await api({action:'read',operation:'source_coverage',args:{}});if(!current())return;checkState=rememberCoverage(d)}catch{if(!current())return;clearQualificationRefs();coverageCache=null;checkState='UNKNOWN'}finally{if(current()){checking=false;refreshBtn.disabled=false;refresh()}}}
 query.oninput=refresh;status.onchange=refresh;coverFilter.onchange=refresh;refresh();
 // Once on authenticated entry; subsequent Portfolio navigation can use the clearly labelled session snapshot or explicit refresh.
 if(initialCoverage)return checkCoverage()
}

function scopedNodes(d,p){const seen=new Set();return (Array.isArray(d.evidence)?d.evidence:[]).slice(0,20).filter(r=>{if(!r||r.scope!=='approved_project'||r.project_id!==p||r.hash_verified!==true||!['APPROVED_PRIMARY','APPROVED_SECONDARY'].includes(r.decision_status)||typeof r.conversation_id!=='string'||typeof r.node_id!=='string'||!r.conversation_id||!r.node_id||r.conversation_id.length>200||r.node_id.length>200)return false;const key=JSON.stringify([r.conversation_id,r.node_id]);if(seen.has(key))return false;seen.add(key);return true})}
function provenanceGraph(d,p,pageOffset=0,homeBack=null){$('authority').textContent=d.authority||'';if(d.status==='PROJECT_EVIDENCE_NOT_BOUND'){$('panel-state').textContent=t('मैपिंग नहीं जुड़ी','Mapping not connected');$('out').append(node('p',t('इस प्रोजेक्ट का मंज़ूर स्रोत डेटाबेस अभी जुड़ा नहीं।','Approved source mapping is not bound.')));return}
 const root=node('div');root.className='evidence-graph';const rows=scopedNodes(d,p);const center=node('strong',p+' · '+t('मंज़ूर स्रोत संबंध','Approved source relationships'));center.className='graph-project';root.append(center);
 const controls=node('div');controls.className='filter-tools';const q=inputLabel(controls,'graph-filter','इस पेज में बातचीत खोजें','Filter conversations on this page');const state=selectLabel(controls,'graph-mapping-filter','मैपिंग प्रकार','Mapping type',[['',t('सभी','All')],['APPROVED_PRIMARY',t('मुख्य मंज़ूर','Approved primary')],['APPROVED_SECONDARY',t('सहायक मंज़ूर','Approved secondary')]]);root.append(controls);const toolrow=node('div');toolrow.className='graph-actions';const expand=action(t('सब खोलें','Expand all'),()=>tree.querySelectorAll('details').forEach(x=>x.open=true));const collapse=action(t('सब समेटें','Collapse all'),()=>tree.querySelectorAll('details').forEach(x=>x.open=false));toolrow.append(expand,collapse);root.append(toolrow);
 const count=node('p');count.setAttribute('aria-live','polite');root.append(count);const layout=node('div');layout.className='graph-layout';const tree=node('div');tree.className='graph-tree';tree.setAttribute('aria-label',t('प्रोजेक्ट स्रोत संबंध','Project source relationships'));const inspector=node('section');inspector.className='graph-inspector';inspector.setAttribute('aria-label',t('चुना स्रोत विवरण','Selected source provenance'));layout.append(tree,inspector);root.append(layout);$('out').append(root);
 let selected=null;function inspect(r){inspector.replaceChildren();inspector.append(node('h3',t('चुना हुआ प्रमाण','Selected evidence')));if(!r){inspector.append(node('p',t('किसी सत्यापित संदेश को चुनें।','Select a verified message.')));return}inspector.append(node('p',r.title||t('बातचीत','Conversation')),node('p',t('ऐतिहासिक स्रोत · हैश सत्यापित, तथ्य की सत्यता का प्रमाण नहीं','Historical source · hash verified, not proof of factual truth')));for(const [k,hi,en] of [['decision_status','मैपिंग प्रकार','Mapping type'],['ref_occurrences','स्रोत संदर्भ','Source occurrences'],['author_role','लेखक भूमिका','Author role'],['body_sha256','संदेश हैश','Body hash'],['decision_sha256','निर्णय हैश','Decision hash'],['occurrence_sha256','संदर्भ हैश','Occurrence hash'],['source_pack_sha256','पैक हैश','Source pack hash'],['source_shard_sha256','शार्ड हैश','Source shard hash']])if(r[k]!=null){const x=node('p');x.append(node('strong',t(hi,en)+': '),document.createTextNode(String(r[k])));inspector.append(x)}inspector.append(action(t('मूल प्रमाण देखें','Open evidence'),()=>run('project_evidence',{project_id:p,conversation_id:r.conversation_id,node_id:r.node_id},0,{project_id:p,offset:pageOffset,expectedSourceHash:r.body_sha256,...(revenueReturn('graph',{project_id:p},homeBack)?{homeBack}: {})})))}
 function refresh(){selected=null;inspect(null);tree.replaceChildren();const groups=new Map(),needle=q.value.trim().toLocaleLowerCase();for(const r of rows){if(state.value&&r.decision_status!==state.value)continue;if(!String(r.title||'').toLocaleLowerCase().includes(needle))continue;if(!groups.has(r.conversation_id))groups.set(r.conversation_id,[]);groups.get(r.conversation_id).push(r)}let total=0;for(const bucket of groups.values()){const branch=node('details');branch.className='graph-branch';branch.open=true;const summary=node('summary',(bucket[0].title||t('बातचीत','Conversation'))+' · '+bucket.length+' '+t('स्रोत','sources'));branch.append(summary);for(const r of bucket){total++;const b=action(t('सत्यापित संदेश','Verified message')+' '+total+' · '+(r.decision_status==='APPROVED_PRIMARY'?t('मुख्य','Primary'):t('सहायक','Secondary')),()=>{selected=r;tree.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));inspect(selected)});b.setAttribute('aria-pressed','false');branch.append(b)}tree.append(branch)}count.textContent=total+' / '+rows.length+' '+t('इस पेज के सत्यापित स्रोत','verified sources on this page')+' · '+groups.size+' '+t('दिखती बातचीत','visible conversations');if(!groups.size)tree.append(node('p',t('इस पेज/फिल्टर में कोई सत्यापित स्रोत नहीं।','No verified source in this page/filter.')));if(rows.length!==(d.evidence||[]).length)count.append(document.createTextNode(' · '+t('अमान्य या दोहराए स्रोत हटाए गए।','Invalid or duplicate sources omitted.')))}
 q.oninput=refresh;state.onchange=refresh;refresh()}
function candidatePanel(d,op,args,back){$('authority').textContent=d.authority||'';$('panel-state').textContent=d.status==='CANDIDATE_REVIEW_NOT_BOUND'?t('समीक्षा डेटा नहीं जुड़ा','Review data not connected'):t('ऐतिहासिक · लंबित','Historical · pending');const scope=node('p',args.project_id+' · '+(args.kind==='DECISION'?t('निर्णय उम्मीदवार','Decision candidates'):t('कार्य उम्मीदवार','Task candidates')));$('out').append(scope,node('p',t('मंज़ूरी लंबित। वर्तमान स्थिति अज्ञात। कोई लाइव कार्य या कार्रवाई नहीं।','Approval pending. Current status unknown. No live task or execution.')));
 if(d.project_id!==args.project_id||d.kind!==args.kind||d.execution_authorized!==false||d.approval_authorized!==false||d.current_status!=='UNKNOWN'||d.disposition!=='PENDING'){$('out').append(node('p',t('समीक्षा डेटा सत्यापित नहीं।','Review response not verified.')));return}
 if(d.status==='CANDIDATE_REVIEW_NOT_BOUND'){$('out').append(node('p',t('निजी उम्मीदवार प्रोजेक्शन अभी अलग से मंज़ूर/कनेक्ट नहीं है।','Private candidate projection is not separately commissioned.')));return}
 if(d.status==='NO_HISTORICAL_CANDIDATE')$('out').append(node('p',t('इस प्रोजेक्ट और प्रकार में कोई ऐतिहासिक उम्मीदवार नहीं मिला।','No historical candidate in this project and type.')));
 const items=Array.isArray(d.items)?d.items:[];const detail=op==='candidate_review_detail';
 const valid=r=>r&&r.project_id===args.project_id&&r.kind===args.kind&&r.scope==='historical_candidate'&&r.review_state==='CANDIDATE'&&r.disposition==='PENDING'&&r.current_status==='UNKNOWN'&&r.execution_authorized===false&&r.approval_authorized===false&&typeof r.candidate_id==='string'&&/^[A-Za-z0-9_:-]{1,100}$/.test(r.candidate_id)&&(!detail||r.candidate_id===args.candidate_id);
 if((detail&&items.length>1)||items.length>20||items.some(r=>!valid(r))||new Set(items.map(r=>r.candidate_id)).size!==items.length){$('out').append(node('p',t('समीक्षा डेटा सत्यापित नहीं।','Review response not verified.')));return}
 if(d.projection_as_of)$('out').append(node('p',t('ऐतिहासिक प्रोजेक्शन समय: ','Historical projection as of: ')+d.projection_as_of));
 for(const r of items){const card=node('article');card.className='candidate-card';card.append(node('h3',r.title),node('span',t('लंबित · वर्तमान स्थिति अज्ञात','Pending · current status unknown')),node('p',t('ऐतिहासिक स्रोत तारीख: ','Historical source date: ')+String(r.observed_at||t('अज्ञात','Unknown'))));if(detail){for(const [k,hi,en] of [['candidate_id','उम्मीदवार आईडी','Candidate ID'],['evidence_id','स्रोत आईडी','Evidence ID'],['source_class','स्रोत प्रकार','Source class'],['conversation_id','बातचीत संदर्भ','Conversation reference'],['node_id','संदेश संदर्भ','Message reference'],['body_sha256','संदेश हैश','Body hash'],['excerpt_sha256','अंश हैश','Excerpt hash'],['decision_sha256','मैपिंग निर्णय हैश','Mapping decision hash'],['occurrence_sha256','संदर्भ हैश','Occurrence hash'],['source_pack_sha256','पैक हैश','Pack hash'],['source_shard_sha256','शार्ड हैश','Shard hash'],['span_start','अंश आरंभ','Span start'],['span_length','अंश लंबाई','Span length']])if(r[k]!=null){const line=node('p');line.append(node('strong',t(hi,en)+': '),document.createTextNode(String(r[k])));card.append(line)}if(sourceId(r.conversation_id)&&sourceId(r.node_id)&&sourceHash(r.body_sha256))card.append(action(t('मंज़ूर मूल स्रोत देखें','Open approved original source'),()=>run('project_evidence',{project_id:args.project_id,conversation_id:r.conversation_id,node_id:r.node_id},0,{candidateReturn:true,project_id:args.project_id,kind:args.kind,candidate_id:r.candidate_id,reviewOffset:back?.reviewOffset||0,conversation_id:r.conversation_id,node_id:r.node_id,expectedSourceHash:r.body_sha256})));
 }else card.append(action(t('उम्मीदवार विवरण','Candidate detail'),()=>run('candidate_review_detail',{project_id:args.project_id,kind:args.kind,candidate_id:r.candidate_id},0,{reviewOffset:args.offset||0})));$('out').append(card)}
 if(detail)$('out').append(action(t('समीक्षा कतार पर लौटें','Back to review queue'),()=>run('candidate_review_list',{project_id:args.project_id,kind:args.kind,offset:back?.reviewOffset||0})));
 else if(Number.isInteger(d.offset)&&d.offset===args.offset&&d.limit===20){if(d.offset>0)$('out').append(action(t('पिछला','Previous'),()=>run(op,{...args,offset:Math.max(0,d.offset-d.limit)})));if(d.has_more===true)$('out').append(action(t('अगला','Next'),()=>run(op,{...args,offset:d.offset+d.limit})))}
}
function historicalFields(a,r,fields){for(const [key,hi,en] of fields)if(r[key]!==undefined&&r[key]!==null){const p=node('p');p.append(node('strong',t(hi,en)+': '),document.createTextNode(String(r[key])));a.append(p)}}
// Navigation context stays in the current authenticated document only; never in
// API args, URL, history storage, or a resumed session. Exact source is re-read.
const sourceId=x=>typeof x==='string'&&x.length>0&&x.length<=200&&!/[\x00-\x1f]/.test(x);
const sourceProject=x=>typeof x==='string'&&/^P(?:[0-2][0-9]|3[0-4])$/.test(x);
const sourceHash=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
const sourceOffset=x=>Number.isInteger(x)&&x>=0&&x<=100000;
function candidateOrigin(args,b){return b?.candidateReturn===true&&sourceProject(args.project_id)&&b.project_id===args.project_id&&b.conversation_id===args.conversation_id&&b.node_id===args.node_id&&['DECISION','TASK'].includes(b.kind)&&typeof b.candidate_id==='string'&&/^[A-Za-z0-9_:-]{1,100}$/.test(b.candidate_id)&&sourceOffset(b.reviewOffset)&&sourceHash(b.expectedSourceHash)}
function graphOrigin(args,b){return b&&b.candidateReturn!==true&&b.sourceReturn!==true&&sourceProject(args.project_id)&&b.project_id===args.project_id&&sourceOffset(b.offset)}
function timelineOrigin(a,b){return b?.timelineReturn===true&&timelineArgs(b.timelineArgs)&&b.timelineArgs.project_id===a.project_id&&a.conversation_id===b.conversation_id&&a.node_id===b.node_id&&sourceHash(b.expectedSourceHash)&&sourceHash(b.expectedMappingManifest)}
function indexOrigin(a,b){return b?.indexReturn===true&&sourceProject(a.project_id)&&b.project_id===a.project_id&&b.conversation_id===a.conversation_id&&b.node_id===a.node_id&&sourceHash(b.expectedSourceHash)&&sourceHash(b.expectedMappingManifest)&&revenueHas(a.project_id)&&coverageCache?.ids===topicRosterKey()&&coverageCache?.mappingManifest===b.expectedMappingManifest}
function sourceBackButton(args,b){
 if(indexOrigin(args,b)){const lease=generation,cov=coverageCache,roster=topicRosterKey();return action(t('सूचकांक पर लौटें और फिर जाँचें','Return and recheck index'),()=>{if(!active||generation!==lease||coverageCache!==cov||topicRosterKey()!==roster||!indexOrigin(args,b))return;return run('approved_conversation_index',{project_id:b.project_id},0,{recheckIndex:true,homeBack:b.homeBack||null})})}
 if(timelineOrigin(args,b))return action(t('उसी स्रोत समयरेखा पर लौटें','Back to same source timeline'),()=>run('project_evidence_browse',{...b.timelineArgs},0,{timelinePageManifest:b.expectedMappingManifest,homeBack:b.homeBack||null}));
 if(revenueSourceReturn(args,b))return action(b.home&&b.home!=='revenue_intelligence'?t('उसी प्रमाण पेज पर लौटें','Back to same evidence page'):t('उसी रेवेन्यू प्रमाण पेज पर लौटें','Back to same revenue evidence page'),()=>run(b.entryOp,{...b.listArgs},0,revenueMarker(b.entryOp,b.listArgs,b.home)));
 if(candidateOrigin(args,b))return action(t('उसी समीक्षा उम्मीदवार पर लौटें','Back to same review candidate'),()=>run('candidate_review_detail',{project_id:b.project_id,kind:b.kind,candidate_id:b.candidate_id},0,{reviewOffset:b.reviewOffset}));
 if(graphOrigin(args,b))return action(b.typedReturn===true?t('उसी टाइप्ड पेज पर लौटें','Back to same typed page'):t('उसी ग्राफ पेज पर लौटें','Back to same graph page'),()=>run(b.typedReturn===true?'typed_graph':'graph',{project_id:b.project_id,offset:b.offset},0,b.typedReturn!==true&&revenueReturn('graph',{project_id:b.project_id},b.homeBack)?b.homeBack:null));
 return null
}
function metadataBackButton(args,b){
 const a=b?.sourceArgs;
 if(b?.sourceReturn!==true||!bodyArgs(a,true)||a.conversation_id!==args.conversation_id||!sourceHash(b.sourceHash)||(a.expected_body_sha256&&a.expected_body_sha256!==b.sourceHash))return null;
 return action(t('उसी मंज़ूर मूल स्रोत पर लौटें','Back to same approved source'),()=>run('project_evidence',{...a},0,{...b.originBack,expectedSourceHash:b.sourceHash}))
}
// Archive navigation is a bounded, in-memory frame. Neither search query nor
// source identity is placed in URL/storage. Each return repeats the exact read.
const sameKeys=(x,keys)=>x&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
// One explicitly opened archived body; range indexes count Unicode code points.
const bodyPageLimit=16000, bodyMax=1048576;
function bodyArgs(a,project=false){
 const keys=project?['project_id','conversation_id','node_id']:['conversation_id','node_id'];
 return (sameKeys(a,keys)||sameKeys(a,[...keys,'body_offset','expected_body_sha256'])&&Number.isInteger(a.body_offset)&&a.body_offset>=0&&a.body_offset<bodyMax&&a.body_offset%bodyPageLimit===0&&sourceHash(a.expected_body_sha256))&&sourceId(a.conversation_id)&&sourceId(a.node_id)&&(!project||sourceProject(a.project_id))
}
function bodyRange(r,args){
 const start=args.body_offset??0,end=r.body_end,total=r.body_total;
 return r.body_unit==='UNICODE_CODEPOINT'&&r.body_page_limit===bodyPageLimit&&Number.isInteger(total)&&total>=0&&total<=bodyMax&&r.body_offset===start&&(!start||start<total)&&end===Math.min(total,start+bodyPageLimit)&&typeof r.body_text==='string'&&r.body_text.length<=32000&&Array.from(r.body_text).length===end-start&&r.truncated===(total>bodyPageLimit)&&r.body_next_offset===(end<total?end:null)&&r.body_previous_offset===(start?Math.max(0,start-bodyPageLimit):null)&&(!args.expected_body_sha256||r.body_sha256===args.expected_body_sha256)
}
function bodyControls(op,args,r,b){
 const p=node('p',t('दर्ज संदेश का अंश: ','Stored message range: ')+(r.body_total?(r.body_offset+1)+'–'+r.body_end:'0')+' / '+r.body_total+' · '+t('Unicode अक्षर-कोड; मूल बातचीत की पूर्णता का प्रमाण नहीं।','Unicode code points; not proof of original conversation completeness.'));
 p.setAttribute('role','status');const c=node('div');c.className='graph-actions';c.setAttribute('aria-label',t('संदेश सामग्री पेज','Message body pages'));
 const page=offset=>run(op,{...args,body_offset:offset,expected_body_sha256:r.body_sha256},0,b);
 if(r.body_previous_offset!==null){if(r.body_previous_offset!==0)c.append(action(t('पहला सामग्री पेज','First body page'),()=>page(0)));c.append(action(t('पिछला सामग्री पेज','Previous body page'),()=>page(r.body_previous_offset)))}
 if(r.body_next_offset!==null)c.append(action(t('अगला सामग्री पेज','Next body page'),()=>page(r.body_next_offset)));
 $('out').prepend(p,c)
}
const literalCursor=x=>sameKeys(x,['conversation_id','node_id'])&&sourceId(x.conversation_id)&&sourceId(x.node_id);
const literalArgs=x=>(sameKeys(x,['q'])||sameKeys(x,['q','cursor'])&&literalCursor(x.cursor))&&sourceId(x.q);
const conversationArgs=a=>(sameKeys(a,['conversation_id'])||sameKeys(a,['conversation_id','cursor'])&&literalCursor(a.cursor)&&a.cursor.conversation_id===a.conversation_id)&&sourceId(a.conversation_id);
const cursorSame=(a,b)=>a==null&&b==null||literalCursor(a)&&literalCursor(b)&&a.conversation_id===b.conversation_id&&a.node_id===b.node_id;
const scanBefore=x=>Number.isSafeInteger(x)&&x>=0&&x<=1000000000;
function validArchiveFrame(f,depth=0){
 if(!f||depth>3||!scanBefore(f.scannedBefore))return false;
 if(literalOps.has(f.op))return literalArgs(f.args)&&f.back?.literalReplay===true;
 if(f.op==='conversations')return sameKeys(f.args,['offset'])&&sourceOffset(f.args.offset)&&f.scannedBefore===0&&f.back===null;
 if(f.op==='conversation'||f.op==='evidence'){
  const a=f.args,ok=f.op==='conversation'?conversationArgs(a):bodyArgs(a);
  return ok&&sourceId(a.conversation_id)&&f.scannedBefore===0&&(f.back===null||validArchiveReturn(f.op,a,f.back,depth+1))
 }
 return false
}
function validArchiveReturn(op,args,b,depth=0){
 if(depth>3||b?.archiveReturn!==true||b.target!==op||!sourceId(args.conversation_id)||b.conversation_id!==args.conversation_id||op==='evidence'&&(b.node_id!==args.node_id||!sourceHash(b.expectedSourceHash))||!validArchiveFrame(b.parent,depth))return false;
 const parent=b.parent;
 if(op==='conversation')return literalOps.has(parent.op)||parent.op==='conversations';
 if(op==='evidence')return literalOps.has(parent.op)||parent.op==='conversation'&&parent.args.conversation_id===args.conversation_id;
 if(op==='attachment_page'||op==='increment_page')return literalOps.has(parent.op)||parent.op==='conversations'||['conversation','evidence'].includes(parent.op)&&parent.args.conversation_id===args.conversation_id;
 return false
}
function archiveFrame(op,args,scannedBefore=0,back=null){
 let f=null;
 if(literalOps.has(op)&&literalArgs(args))f={op,args:{q:args.q,...(args.cursor?{cursor:{...args.cursor}}:{})},scannedBefore,back:{literalReplay:true,...(revenueReturn(op,args,back)?revenueMarker(op,args,back?.home):{})}};
 else if(op==='conversations')f={op,args:{offset:args.offset},scannedBefore:0,back:null};
 else if(op==='conversation'||op==='evidence')f={op,args:{...args,...(op==='conversation'&&args.cursor?{cursor:{...args.cursor}}:{})},scannedBefore:0,back:validArchiveReturn(op,args,back)?back:null};
 return validArchiveFrame(f)?f:null
}
function archiveLink(op,args,parent,expectedSourceHash){
 if(!parent)return null;
 const b={archiveReturn:true,target:op,conversation_id:args.conversation_id,parent,...(op==='evidence'?{node_id:args.node_id,expectedSourceHash}:{})};
 return validArchiveReturn(op,args,b)?b:null
}
function archiveBackButton(op,args,b){
 if(!validArchiveReturn(op,args,b))return null;
 const f=b.parent,labels=f.op==='conversations'?['उसी बातचीत सूची पर लौटें','Back to same conversation list']:f.op==='conversation'?['उसी बातचीत पर लौटें','Back to same conversation']:f.op==='evidence'?['उसी मूल प्रमाण पर लौटें','Back to same evidence']:['उसी खोज विंडो पर लौटें','Back to same search window'];
 return action(t(...labels),()=>run(f.op,f.args,f.scannedBefore,f.back))
}
const archiveExcerpt=r=>sameKeys(r,['conversation_id','node_id','author_role','body_sha256','title','excerpt'])&&sourceId(r.conversation_id)&&sourceId(r.node_id)&&sourceHash(r.body_sha256)&&typeof r.author_role==='string'&&typeof r.title==='string'&&typeof r.excerpt==='string'&&r.excerpt.length<=1000;
function literalWindow(d,args){
 return d&&d.execution_authorized===false&&Array.isArray(d.evidence)&&d.evidence.length<=30&&d.evidence.every(archiveExcerpt)&&Number.isInteger(d.scanned_nodes)&&d.evidence.length<=d.scanned_nodes&&d.scanned_nodes>=0&&d.scanned_nodes<=4096&&typeof d.has_more==='boolean'&&typeof d.end_of_archive==='boolean'&&d.end_of_archive!==d.has_more&&(!d.has_more?d.next_cursor==null:d.scanned_nodes>0&&literalCursor(d.next_cursor)&&(!args.cursor||args.cursor.conversation_id!==d.next_cursor.conversation_id||args.cursor.node_id!==d.next_cursor.node_id));
}
function archiveConversation(d,args,b){
 const deny=()=>{$('out').append(node('p',t('बातचीत उत्तर सत्यापित नहीं।','Conversation response not verified.')))};
 const count=x=>Number.isSafeInteger(x)&&x>=0&&x<=1000000000;
 if(!conversationArgs(args)||!d||d.conversation_id!==args.conversation_id||!cursorSame(d.cursor,args.cursor??null)||d.execution_authorized!==false||d.order!=='SOURCE_NODE_ID_NOT_CHRONOLOGY'||d.page_limit!==100||!Array.isArray(d.evidence)||d.evidence.length>100)return deny();
 if(d.status==='CONVERSATION_NOT_FOUND'&&!args.cursor&&d.stored_nodes===null&&d.page_nodes===0&&d.position_start===null&&d.position_end===null&&!d.evidence.length&&d.has_more===false&&d.has_previous===false&&d.next_cursor===null&&d.previous_cursor===null){$('out').append(node('p',t('इस आर्काइव में बातचीत नहीं मिली।','Conversation not found in this archive.')));return}
 const ids=new Set();
 if(d.status!=='CONVERSATION_WINDOW'||!count(d.stored_nodes)||!Number.isInteger(d.page_nodes)||d.page_nodes!==d.evidence.length||d.page_nodes>d.stored_nodes||typeof d.has_more!=='boolean'||d.has_previous!==!!args.cursor||d.evidence.some(r=>!archiveExcerpt(r)||r.conversation_id!==args.conversation_id||r.node_id===args.cursor?.node_id||ids.has(r.node_id)||(ids.add(r.node_id),false)))return deny();
 if(d.page_nodes){
  if(!count(d.position_start)||!count(d.position_end)||d.position_start<1||d.position_end>d.stored_nodes||d.position_end-d.position_start+1!==d.page_nodes||(!args.cursor&&d.position_start!==1)||(args.cursor&&d.position_start<2)||d.has_more!==(d.position_end<d.stored_nodes))return deny()
 }else if(d.position_start!==null||d.position_end!==null||d.has_more||(!args.cursor&&d.stored_nodes!==0))return deny();
 if(d.has_more){if(d.page_nodes!==100||!literalCursor(d.next_cursor)||d.next_cursor.conversation_id!==args.conversation_id||d.next_cursor.node_id!==d.evidence[d.page_nodes-1].node_id)return deny()}else if(d.next_cursor!==null)return deny();
 const before=d.page_nodes?d.position_start-1:(args.cursor?d.stored_nodes:0);if((before>100)!==(d.previous_cursor!==null))return deny();
 if(d.previous_cursor!==null&&(!d.has_previous||!literalCursor(d.previous_cursor)||d.previous_cursor.conversation_id!==args.conversation_id||d.previous_cursor.node_id===args.cursor?.node_id||ids.has(d.previous_cursor.node_id)))return deny();
 if(d.page_nodes)describe(d,null,archiveFrame('conversation',args,0,b));else $('authority').textContent=d.authority||'';
 const info=node('p',t('आर्काइव में दर्ज संदेश नोड: ','Stored archive message nodes: ')+d.stored_nodes.toLocaleString()+' · '+(d.page_nodes?t('यह पेज: ','This page: ')+d.position_start.toLocaleString()+'–'+d.position_end.toLocaleString():t('इस पेज में कोई दर्ज नोड नहीं','No stored nodes on this page'))+' · '+(d.has_more?t('और दर्ज नोड उपलब्ध','More stored nodes available'):t('दर्ज क्रम की अंतिम विंडो','End of stored-order window')));
 info.setAttribute('role','status');const explanation=node('p',t('क्रम स्रोत नोड आईडी का है, समय का नहीं। दर्ज नोड की गिनती मूल बातचीत की पूर्णता का प्रमाण नहीं।','Order is by source node ID, not chronology. Stored-node counts do not prove original conversation completeness.'));
 const pageAt=c=>run('conversation',{conversation_id:args.conversation_id,...(c?{cursor:{...c}}:{})},0,b);
 const controls=node('div');controls.className='graph-actions';controls.setAttribute('aria-label',t('संदेश पेज','Message pages'));
 if(d.has_previous){if(d.previous_cursor!==null)controls.append(action(t('पहला संदेश पेज','First message page'),()=>pageAt(null)));controls.append(action(t('पिछला संदेश पेज','Previous message page'),()=>pageAt(d.previous_cursor)))}
 if(d.has_more)controls.append(action(t('अगला संदेश पेज','Next message page'),()=>pageAt(d.next_cursor)));
 $('out').prepend(info,explanation,controls)
}
function archiveEvidence(d,args,b){
 if(!bodyArgs(args)||!d||Object.hasOwn(d,'project_id')||Object.hasOwn(d,'scope')||d.hash_verified!==true||d.conversation_id!==args.conversation_id||d.node_id!==args.node_id||!sourceHash(d.body_sha256)||!bodyRange(d,args)||(b?.expectedSourceHash!==undefined&&d.body_sha256!==b.expectedSourceHash)){
  $('out').append(node('p',t('मूल प्रमाण नहीं मिला या हैश सत्यापित नहीं।','Evidence not found or hash not verified.')));return
 }
 describe(d,null,archiveFrame('evidence',args,0,b));bodyControls('evidence',args,d,b)
}
function appendContextReturn(op,args,b){
 const button=archiveBackButton(op,args,b)||(op==='project_evidence'?sourceBackButton(args,b):op==='attachment_page'||op==='increment_page'?metadataBackButton(args,b):null);
 if(button)$('out').prepend(button)
}
function conversationMetadata(a,c,b=null,archive=null){if(!sourceId(c))return;const attach={conversation_id:c,after_sha:null},inc={conversation_id:c,after_message:null,after_version:null};a.append(action(t('बातचीत अटैचमेंट मेटाडेटा','Conversation attachment metadata'),()=>run('attachment_page',attach,0,b||archiveLink('attachment_page',attach,archive))));if(/^[0-9a-f-]{36}$/.test(c))a.append(action(t('बातचीत इन्क्रिमेंट मेटाडेटा','Conversation increment metadata'),()=>run('increment_page',inc,0,b||archiveLink('increment_page',inc,archive))))}
function approvedSource(d,args,b){
 const deny=()=>{if(b?.expectedMappingManifest!==undefined)clearQualificationRefs();$('out').append(node('p',t('मूल स्रोत का उत्तर सत्यापित नहीं।','Original source response not verified.')))};
 if(!bodyArgs(args,true)||!d||d.execution_authorized!==false)return deny();
 if(d.status==='PROJECT_EVIDENCE_NOT_BOUND'&&(!d.evidence||Array.isArray(d.evidence)&&d.evidence.length===0)){if(b?.expectedMappingManifest!==undefined)clearQualificationRefs();$('out').append(node('p',t('मंज़ूर मूल स्रोत अभी जुड़ा नहीं है।','Approved original source is not connected.')));return}
 if(d.project_id!==args.project_id||!sourceHash(d.mapping_manifest_sha256)||(b?.expectedMappingManifest!==undefined&&b.expectedMappingManifest!==d.mapping_manifest_sha256))return deny();
 if(['NO_APPROVED_MATCH','SOURCE_HASH_OR_SIZE_UNVERIFIED'].includes(d.status)&&(!d.evidence||Array.isArray(d.evidence)&&d.evidence.length===0)){if(b?.expectedMappingManifest!==undefined)clearQualificationRefs();$('out').append(node('p',d.status==='NO_APPROVED_MATCH'?t('इस दायरे में मंज़ूर मूल स्रोत नहीं मिला।','No approved original source in this scope.'):t('मूल स्रोत का हैश या आकार सत्यापित नहीं।','Original source hash or size not verified.')));return}
 if(d.status!=='APPROVED_HISTORICAL_EVIDENCE'||!Array.isArray(d.evidence)||d.evidence.length!==1)return deny();
 const r=d.evidence[0];if(!r||r.scope!=='approved_project'||r.project_id!==args.project_id||r.conversation_id!==args.conversation_id||r.node_id!==args.node_id||r.hash_verified!==true||r.author_role!=='user'||!['APPROVED_PRIMARY','APPROVED_SECONDARY'].includes(r.decision_status)||!sourceHash(r.body_sha256)||!bodyRange(r,args)||(b?.expectedSourceHash!==undefined&&b.expectedSourceHash!==r.body_sha256))return deny();
 describe(d,{sourceReturn:true,sourceArgs:{...args},sourceHash:r.body_sha256,originBack:candidateOrigin(args,b)||graphOrigin(args,b)||revenueSourceReturn(args,b)||timelineOrigin(args,b)||indexOrigin(args,b)?b:null});bodyControls('project_evidence',args,r,b);
}
// SQL counts are cardinalities of actual candidate/verified node sets and their
// distinct conversations. Validate relations before any cache, diagnostic or queue.
function coverageCountRelations(x){
 const p=x.approved_mapping_pairs,n=x.stored_digest_project_nodes,c=x.source_conversations,v=x.hash_verified_project_nodes,h=x.hash_verified_conversations,refs=x.reference_occurrences;
 return c<=p&&(n===0)===(c===0)&&(n===0)===(refs===0)&&(v===0)===(h===0)&&(!p?n===0:true)&&(v!==n||h===c)&&c-h<=n-v;
}
function coverageState(d){
 const num=x=>Number.isInteger(x)&&x>=0&&x<=1000000,keys=['stored_digest_project_nodes','reference_occurrences','source_conversations','hash_verified_project_nodes','hash_verified_conversations'];
 if(d?.scope!=='approved_source_coverage'||d.execution_authorized!==false||!Array.isArray(d.items))return 'INVALID';
 if(d.status==='SOURCE_COVERAGE_NOT_BOUND'){
  if(d.items.length||d.totals!==null)return 'INVALID';return 'UNBOUND'
 }
 const z=d.totals;
 if(d.status!=='SOURCE_COVERAGE_REVIEWED'||d.candidate_limit!==500||!/^[a-f0-9]{64}$/.test(d.mapping_manifest_sha256||'')||!z||Object.keys(z).length!==9||![...keys,'archive_conversations','canonical_projects','approved_mapping_pairs','projects_with_hash_verified_sources'].every(k=>num(z[k]))||d.items.length!==z.canonical_projects||d.items.length<1||d.items.length>35)return 'INVALID';
 const valid=x=>keys.every(k=>num(x[k]))&&x.stored_digest_project_nodes<=500&&x.reference_occurrences>=x.stored_digest_project_nodes&&x.source_conversations<=Math.min(x.stored_digest_project_nodes,z.archive_conversations)&&x.hash_verified_project_nodes<=x.stored_digest_project_nodes&&x.hash_verified_conversations<=Math.min(x.hash_verified_project_nodes,x.source_conversations)&&coverageCountRelations(x);
 const ids=new Set();if(!valid(z))return 'INVALID';
 for(const r of d.items){if(!r||Object.keys(r).length!==7||!/^P(?:[0-2][0-9]|3[0-4])$/.test(r.project_id||'')||ids.has(r.project_id)||!num(r.approved_mapping_pairs)||r.approved_mapping_pairs>z.archive_conversations||!valid(r)||r.source_conversations>r.approved_mapping_pairs)return 'INVALID';ids.add(r.project_id)}
 for(const k of ['stored_digest_project_nodes','reference_occurrences','hash_verified_project_nodes','approved_mapping_pairs'])if(z[k]!==d.items.reduce((a,r)=>a+r[k],0))return 'INVALID';
 for(const k of ['source_conversations','hash_verified_conversations'])if(z[k]<Math.max(...d.items.map(r=>r[k]))||z[k]>d.items.reduce((a,r)=>a+r[k],0))return 'INVALID';
 if(z.source_conversations-z.hash_verified_conversations>d.items.reduce((a,r)=>a+r.source_conversations-r.hash_verified_conversations,0))return 'INVALID';
 if(z.projects_with_hash_verified_sources!==d.items.filter(r=>r.hash_verified_project_nodes>0).length)return 'INVALID';
 return 'REVIEWED'
}
// Read-only triage of the already-validated bounded historical coverage counters.
// Distinct per-project mapping-pair gaps are not missing/archive-unassigned claims.
const coverageReviewOrder=['NODE_CHECK_GAP','MAPPED_NO_CANDIDATES','MAPPED_CONVERSATION_GAP','NO_APPROVED_MAPPING','NO_COUNT_GAP'];
function coverageReviewQueue(d){
 if(coverageState(d)!=='REVIEWED')return null;
 const totals=Object.fromEntries(coverageReviewOrder.map(k=>[k,0])),byId=Object.create(null);
 for(const r of d.items){
  const p=r.approved_mapping_pairs,n=r.stored_digest_project_nodes,v=r.hash_verified_project_nodes,h=r.hash_verified_conversations;
  const group=p===0?'NO_APPROVED_MAPPING':n===0?'MAPPED_NO_CANDIDATES':v<n?'NODE_CHECK_GAP':h<p?'MAPPED_CONVERSATION_GAP':'NO_COUNT_GAP';
  byId[r.project_id]=Object.freeze({group,nodeGap:n-v,mappingGap:p-h});
  totals[group]++;
 }
 if(Object.values(totals).reduce((x,y)=>x+y,0)!==d.items.length)return null;
 return {totals,byId};
}
function coverageReviewLabel(k){return ({
 NODE_CHECK_GAP:t('कुछ दर्ज नोड जाँच में पास नहीं','Some recorded nodes did not verify'),
 MAPPED_NO_CANDIDATES:t('मैपिंग है, इस जाँच में उम्मीदवार नहीं','Mapping recorded, no candidates in this check'),
 MAPPED_CONVERSATION_GAP:t('मंज़ूर जोड़ों में जाँची बातचीत कम','Fewer verified conversations than approved pairs'),
 NO_APPROVED_MAPPING:t('इस जाँच में मंज़ूर मैपिंग नहीं','No approved mapping in this check'),
 NO_COUNT_GAP:t('इस सीमित जाँच में गिनती का अंतर नहीं','No count gap in this bounded check')
 })[k]||''}
function coverageReviewNext(k){return ({
 NODE_CHECK_GAP:t('अगली समीक्षा: मौजूदा मंज़ूर स्रोत और छूटे प्रमाण के जाँच कारण देखें; अपने-आप प्रमाण न जोड़ें।','Next review: inspect approved sources and why evidence did not verify; do not add evidence automatically.'),
 MAPPED_NO_CANDIDATES:t('अगली समीक्षा: मंज़ूर मैपिंग और दर्ज स्रोत उम्मीदवार का मिलान देखें।','Next review: inspect approved mappings and recorded source candidates.'),
 MAPPED_CONVERSATION_GAP:t('अगली समीक्षा: किस मंज़ूर बातचीत का जाँचा स्रोत इस चेक में नहीं है, अलग पुष्टि करें।','Next review: separately verify which approved conversations lack a verified source in this check.'),
 NO_APPROVED_MAPPING:t('अगली समीक्षा: प्रोजेक्ट संदर्भ और आर्काइव उम्मीदवार अलग देखें; असाइनमेंट स्वतः नहीं।','Next review: inspect project context and archive candidates separately; no automatic assignment.'),
 NO_COUNT_GAP:t('अगली समीक्षा: इन प्रमाणों से तथ्य, वर्तमान निर्णय या पूर्ण आर्काइव अपने-आप सिद्ध नहीं।','Next review: these counts do not prove facts, a current decision or complete archive coverage.')
 })[k]||''}
function coveragePanel(d){
 const state=coverageState(d),g=generation,current=()=>active&&generation===g&&lastPanel==='source_coverage';
 if(state==='INVALID'){$('out').append(node('p',t('स्रोत कवरेज उत्तर सत्यापित नहीं।','Source coverage response not verified.')));return}
 if(state==='UNBOUND'){$('panel-state').textContent=t('मंज़ूर मैपिंग नहीं जुड़ी','Approved mapping not connected');$('out').append(node('p',t('मंज़ूर स्रोत कवरेज अज्ञात है; सामान्य आर्काइव खोज अलग उपलब्ध है।','Approved-source coverage is unknown; ordinary archive search remains separate.')));return}
 const queue=coverageReviewQueue(d);if(!queue){$('out').append(node('p',t('स्रोत कवरेज उत्तर सत्यापित नहीं।','Source coverage response not verified.')));return}
 const z=d.totals;
 $('panel-state').textContent=t('ऐतिहासिक प्रमाण कवरेज','Historical evidence coverage');$('authority').textContent=d.authority||'';
 const info=node('article');info.append(node('h3',t('कैनोनिकल प्रोजेक्ट कवरेज','Canonical project coverage')),node('p',t('मैपिंग जोड़े, अलग बातचीत और प्रोजेक्ट-संदेश प्रमाण अलग गिनतियाँ हैं।','Mapping pairs, distinct conversations and project-message evidence are different measures.')));
 historicalFields(info,z,[['canonical_projects','कैनोनिकल प्रोजेक्ट','Canonical projects'],['projects_with_hash_verified_sources','हैश-जाँचे प्रमाण वाले प्रोजेक्ट','Projects with hash-verified evidence'],['archive_conversations','आर्काइव बातचीत','Archived conversations'],['approved_mapping_pairs','मंज़ूर मैपिंग जोड़े','Approved mapping pairs'],['source_conversations','मंज़ूर स्रोत वाली अलग बातचीत','Distinct conversations with candidate evidence'],['hash_verified_conversations','हैश-जाँचे प्रमाण वाली अलग बातचीत','Distinct conversations with hash-verified evidence'],['stored_digest_project_nodes','दर्ज प्रोजेक्ट-संदेश प्रमाण','Stored-digest project-message candidates'],['hash_verified_project_nodes','हैश-जाँचे प्रोजेक्ट-संदेश प्रमाण','Hash-verified project-message evidence'],['reference_occurrences','संदर्भ बार','Reference occurrences']]);
 info.append(node('p',t('इस जाँच में हैश-जाँचा मंज़ूर प्रमाण नहीं मिला: ','No hash-verified approved evidence in this check: ')+(z.archive_conversations-z.hash_verified_conversations)+' · '+t('इसका मतलब डेटा गायब या बातचीत असंबद्ध नहीं है।','This does not mean data is absent or conversations are unassigned.')),node('p',t('नोड सीमा: ','Candidate limit: ')+d.candidate_limit));$('out').append(info);
 const review=node('article');review.append(node('h3',t('प्रमाण समीक्षा कतार','Evidence review queue')),node('p',t('हर प्रोजेक्ट एक मुख्य गिनती-स्थिति में है। ये सिर्फ इसी सीमित ऐतिहासिक जाँच का परिणाम है; अनुपस्थित डेटा, प्राथमिकता, असाइनमेंट, वर्तमान निर्णय या पूरे आर्काइव की पूर्णता नहीं।','Each project is in one primary count category from this bounded historical check; not a claim of absent data, priority, assignment, current decision or complete archive.')));
 const summary=node('ul');for(const k of coverageReviewOrder)summary.append(node('li',coverageReviewLabel(k)+': '+queue.totals[k]));review.append(summary);$('out').append(review);
 const filter=node('div');filter.className='topic-filters';const queryField=node('div'),coverageField=node('div'),reviewField=node('div');filter.append(queryField,coverageField,reviewField);const query=inputLabel(queryField,'coverage-filter','प्रोजेक्ट खोजें','Filter projects');const mode=selectLabel(coverageField,'coverage-mode','कवरेज','Coverage',[['',t('सभी','All')],['verified',t('जाँचा प्रमाण मिला','Has verified evidence')],['unverified',t('जाँचा प्रमाण नहीं मिला','No verified evidence')]]);const reviewMode=selectLabel(reviewField,'coverage-review-mode','समीक्षा स्थिति','Review status',[['',t('सभी समीक्षा स्थितियाँ','All review statuses')],...coverageReviewOrder.map(k=>[k,coverageReviewLabel(k)])]);const list=node('div');list.className='portfolio-cards';const count=node('p');count.setAttribute('aria-live','polite');$('out').append(filter,count,list);
 const label=p=>Array.from($('project').children).find(x=>x.value===p)?.textContent||p;
 let drawVersion=0;const navigate=(op,args,version)=>{if(current()&&version===drawVersion&&Object.hasOwn(queue.byId,args.project_id))return run(op,args)};
 function refresh(){
  if(!current())return;const version=++drawVersion;list.replaceChildren();const q=query.value.trim().toLocaleLowerCase();
  if(!['','verified','unverified'].includes(mode.value)||!['',...coverageReviewOrder].includes(reviewMode.value)){count.textContent=t('फिल्टर सत्यापित नहीं।','Filter not verified.');return}
  const found=d.items.filter(r=>label(r.project_id).toLocaleLowerCase().includes(q)&&(!mode.value||(mode.value==='verified')===(r.hash_verified_project_nodes>0))&&(!reviewMode.value||queue.byId[r.project_id].group===reviewMode.value));
  count.textContent=found.length+' / '+d.items.length+' '+t('कैनोनिकल प्रोजेक्ट','canonical projects');
  for(const r of found){
   const card=node('article'),item=queue.byId[r.project_id];card.append(node('h3',label(r.project_id)),node('p',coverageReviewLabel(item.group)));
   historicalFields(card,r,[['approved_mapping_pairs','मंज़ूर मैपिंग जोड़े','Approved mapping pairs'],['source_conversations','स्रोत बातचीत','Candidate source conversations'],['stored_digest_project_nodes','दर्ज प्रमाण उम्मीदवार','Stored-digest candidates'],['hash_verified_project_nodes','हैश-जाँचे प्रमाण','Hash-verified evidence'],['hash_verified_conversations','हैश-जाँची अलग बातचीत','Hash-verified conversations'],['reference_occurrences','संदर्भ बार','Reference occurrences']]);
   card.append(node('p',t('इस जाँच में बिना जाँचे दर्ज नोड: ','Recorded nodes not verified in this check: ')+item.nodeGap+' · '+t('बिना जाँची बातचीत वाले मंज़ूर प्रोजेक्ट-जोड़े: ','Approved project-pairs without a verified conversation: ')+item.mappingGap),node('p',coverageReviewNext(item.group)));
   if(r.stored_digest_project_nodes>r.hash_verified_project_nodes)card.append(node('p',t('कुछ प्रमाण का हैश या आकार जाँच में पास नहीं हुआ।','Some candidate evidence did not pass hash or size checks.')));
   card.append(action(t('प्रोजेक्ट संदर्भ','Project context'),()=>navigate('context',{project_id:r.project_id},version)));
   if(r.approved_mapping_pairs>0)card.append(action(t('मंज़ूर स्रोत देखें','Open approved sources'),()=>navigate('project_evidence_browse',{project_id:r.project_id,offset:0},version)));
   list.append(card)
  }
  if(!found.length)list.append(node('p',t('इस फिल्टर में कोई प्रोजेक्ट नहीं।','No projects match this filter.')))
 }
 query.oninput=refresh;mode.onchange=refresh;reviewMode.onchange=refresh;refresh();
}
function associationPanel(d,args){
 const invalid=()=>{$('out').append(node('p',t('स्रोत संबंध उत्तर सत्यापित नहीं।','Source association response not verified.')))};
 const h=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x),integer=(x,a,b)=>Number.isInteger(x)&&x>=a&&x<=b,after=args.after_candidate??null;
 if(d?.scope!=='historical_source_association_review'||d.review_state!=='SOURCE_ASSOCIATION_REVIEW_ONLY'||d.authority!=='NONE'||d.active!==false||d.allows_assignment!==false||d.execution_authorized!==false||d.after_candidate!==after||!Array.isArray(d.items))return invalid();
 if(d.status==='SOURCE_ASSOCIATION_NOT_BOUND'){
  if(d.total_candidates!==null||d.next_candidate!==null||d.items.length)return invalid();
  $('panel-state').textContent=t('स्रोत संबंध नहीं जुड़े','Source association not connected');$('out').append(node('p',t('अलग स्रोत संबंध समीक्षा अभी इस ऐप में जुड़ी नहीं है। उम्मीदवारों की गिनती अज्ञात है, शून्य नहीं।','Separate source association review is not connected in this app. Candidate count is unknown, not zero.')));return
 }
 if(d.status!=='SOURCE_ASSOCIATION_CANDIDATES'||!integer(d.version,1,2147483647)||!h(d.source_manifest_sha)||!h(d.rowset_sha)||!integer(d.total_candidates,1,100)||d.items.length>Math.min(d.total_candidates,20)||(after===null&&d.items.length!==Math.min(d.total_candidates,20)))return invalid();
 let prev=after??'';
 for(const r of d.items){
  if(!r||Object.keys(r).length!==24||![r.candidate_id,r.candidate_record_sha,r.capture_sha,r.manifest_sha,r.body_sha].every(h)||r.candidate_id<=prev||typeof r.target_id!=='string'||!/^[A-Z0-9][A-Z0-9-]{0,31}$/.test(r.target_id)||/[A-Za-z0-9_-]{24,}/.test(r.target_id)||/(?:^|-)(?:PASSWORD|SECRET|CREDENTIALS?|BEARER|TOKENS?|API-?KEY)(?:-|$)/.test(r.target_id)||!integer(r.byte_size,1,1048576)||r.direct_naming_scope!=='CURRENT_OWNER_NAMED_CAPTURE_REVIEW_ONLY'||r.historical_scope!=='EXACT_COMPLETE_USER_ROLE_PATTERN_REVIEW_ONLY'||r.review_state!=='CANDIDATE'||r.authority!=='NONE'||r.active!==false||r.allows_assignment!==false)return invalid();
  const original=/^P(?:[0-2][0-9]|3[0-4])$/.test(r.target_id);
  if(r.target_kind==='ORIGINAL_CANONICAL_REGISTRY'){
   if(!original||r.source_mode!=='RAW_PAGE'||r.evidence_rule!=='ORIGINAL_RAW_PAGE_DIRECTIVE'||r.source_ordinal!==null||r.source_file_sha!==null||!integer(r.page_no,1,5000)||!integer(r.fragment_ordinal,0,4999)||r.start_offset!==0||!integer(r.end_offset,1,r.byte_size)||!h(r.page_sha)||!h(r.chunk_sha))return invalid();
  }else if(r.target_kind==='DORMANT_INDEX_WORKSTREAM'){
   if(original||r.source_mode!=='FLAT_VISIBLE'||r.evidence_rule!=='OVERLAY_FLAT_VISIBLE_DIRECTIVE'||!integer(r.source_ordinal,0,4999)||!h(r.source_file_sha)||[r.page_no,r.fragment_ordinal,r.start_offset,r.end_offset,r.page_sha,r.chunk_sha].some(x=>x!==null))return invalid();
  }else return invalid();
  prev=r.candidate_id;
 }
 if(d.next_candidate!==null&&(d.items.length!==20||d.next_candidate!==prev||d.total_candidates<=20))return invalid();
 $('panel-state').textContent=t('अलग ऐतिहासिक समीक्षा · उम्मीदवार','Separate historical review · candidate');$('authority').textContent=t('कोई सदस्यता, मंज़ूरी या निष्पादन अधिकार नहीं।','No assignment, approval or execution authority.');
 const info=node('article');info.append(node('h3',t('दर्ज संबंध उम्मीदवार: ','Recorded association candidates: ')+d.total_candidates),node('p',t('स्रोत पहचान का प्रमाण है, मंज़ूर बातचीत-प्रोजेक्ट संबंध या वर्तमान निर्णय नहीं।','Source identity evidence only, not an approved conversation-project relationship or current decision.')));
 historicalFields(info,d,[['version','संस्करण','Version'],['source_manifest_sha','स्रोत मैनिफेस्ट हैश','Source manifest hash'],['rowset_sha','पंक्ति समूह हैश','Rowset hash']]);$('out').append(info);
 for(const r of d.items){const card=node('article');card.append(node('h3',r.target_id+' · '+(r.target_kind==='ORIGINAL_CANONICAL_REGISTRY'?t('मूल कैनोनिकल रजिस्ट्री लक्ष्य','Original canonical registry target'):t('अलग इंडेक्स कार्यक्षेत्र लक्ष्य','Separate indexed workstream target'))),node('p',t('केवल समीक्षा उम्मीदवार; वर्तमान स्थिति अज्ञात।','Review candidate only; current status unknown.')),node('p',r.source_mode==='RAW_PAGE'?t('सटीक पृष्ठ स्रोत','Exact page source'):t('सटीक फ्लैट स्रोत','Exact flat source')));
 const details=node('details');details.append(node('summary',t('प्रमाण हैश और स्रोत स्थान','Evidence hashes and source location')));historicalFields(details,r,[['candidate_id','उम्मीदवार हैश','Candidate digest'],['candidate_record_sha','रिकॉर्ड हैश','Record hash'],['capture_sha','कैप्चर हैश','Capture hash'],['manifest_sha','कैप्चर मैनिफेस्ट','Capture manifest'],['body_sha','स्रोत सामग्री हैश (सामग्री नहीं)','Source body hash (not content)'],['byte_size','स्रोत बाइट्स','Source bytes'],['source_ordinal','स्रोत क्रम','Source ordinal'],['source_file_sha','स्रोत फ़ाइल हैश','Source file hash'],['page_no','पृष्ठ संख्या','Page number'],['fragment_ordinal','खंड क्रम','Fragment ordinal'],['start_offset','प्रारंभ ऑफसेट','Start offset'],['end_offset','अंत ऑफसेट','End offset'],['page_sha','पृष्ठ हैश','Page hash'],['chunk_sha','खंड हैश','Chunk hash']]);card.append(details);$('out').append(card)}
 if(!d.items.length)$('out').append(node('p',t('इस पेज में कोई समीक्षा उम्मीदवार नहीं।','No review candidates on this page.')));
 if(after!==null)$('out').append(action(t('पहला पेज','First page'),()=>run('source_associations',{})));if(d.next_candidate!==null)$('out').append(action(t('अगला पेज','Next page'),()=>run('source_associations',{after_candidate:d.next_candidate})));
}
function overlayPanel(d,args){
 const invalid=()=>{$('out').append(node('p',t('इंडेक्स उत्तर सत्यापित नहीं।','Index response not verified.')))};
 const hash=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x),after=args.after_row??null,cohort='INDEX_WORKSTREAM_CANDIDATE';
 if(d?.scope!=='additional_indexed_workstreams'||d.cohort!==cohort||d.active!==false||d.allows_conversation_assignment!==false||d.execution_authorized!==false||d.after_row!==after||!Array.isArray(d.items))return invalid();
 if(d.status==='WORKSTREAM_OVERLAY_NOT_BOUND'){
  if(d.items.length||d.total_workstreams!==null||d.next_row!==null)return invalid();
  $('authority').textContent=d.authority||'';$('panel-state').textContent=t('अलग इंडेक्स नहीं जुड़ा','Separate index not connected');
  $('out').append(node('p',t('अतिरिक्त कार्यक्षेत्रों का सत्यापित इंडेक्स इस ऐप में अभी जुड़ा नहीं। गिनती और बैकअप की स्थिति अज्ञात हैं।','The verified additional index is not connected in this app. Counts and backup status are unknown.')));return;
 }
 if(d.status!=='WORKSTREAM_OVERLAY_REVIEWED'||!Number.isInteger(d.version)||d.version<1||typeof d.source_modified_at!=='string'||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|\+00:00)$/.test(d.source_modified_at)||!Number.isFinite(Date.parse(d.source_modified_at))||!hash(d.snapshot_sha)||!hash(d.index_manifest_sha)||!hash(d.rowset_sha)||!Number.isInteger(d.total_workstreams)||d.total_workstreams<0||d.total_workstreams>58||d.items.length>20||d.items.length>d.total_workstreams||(after===null&&d.items.length!==Math.min(20,d.total_workstreams)))return invalid();
 const backup={FOLDER_READY_BACKUP_PENDING:t('फोल्डर तैयार; बैकअप लंबित','Folder ready; backup pending'),VERIFIED_SOURCE_MEMO:t('सत्यापित स्रोत मेमो दर्ज','Verified source memo recorded'),VERIFIED_HISTORICAL_CURRENT_BACKUP_PENDING:t('ऐतिहासिक सत्यापन दर्ज; वर्तमान बैकअप लंबित','Historical verification recorded; current backup pending'),VERIFIED_DELIVERABLE_BACKUP:t('सत्यापित डिलिवरेबल बैकअप दर्ज','Verified deliverable backup recorded'),LEGACY_SOURCE_CANDIDATE_UNVERIFIED:t('पुराना स्रोत उम्मीदवार असत्यापित','Legacy source candidate unverified')},restore={NOT_TESTED:t('परीक्षण नहीं दर्ज','Not tested'),SOURCE_EQUIVALENCE_RECORDED:t('स्रोत समानता दर्ज','Source equivalence recorded'),HISTORICAL_VERIFIED_CURRENT_PENDING:t('ऐतिहासिक सत्यापन दर्ज; वर्तमान लंबित','Historical verification recorded; current pending'),ARCHIVE_MEMBERS_VERIFIED:t('आर्काइव सदस्य सत्यापित दर्ज','Archive members verified as recorded')};
 const token=/[A-Za-z0-9_-]{24,}/,cred=/(?:^|[^a-z0-9])(?:password|secret|credentials?|bearer|tokens?|api[ -]?key)(?:[^a-z0-9]|$)/i,name=x=>typeof x==='string'&&/^[A-Za-z0-9][A-Za-z0-9 ()-]{0,199}$/.test(x)&&x===x.trim()&&!token.test(x)&&!cred.test(x);
 const iso=x=>{if(typeof x!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(x))return false;const y=new Date(x+'T00:00:00Z');return !Number.isNaN(y.valueOf())&&y.toISOString().slice(0,10)===x&&Number(x.slice(0,4))>=2000&&Number(x.slice(0,4))<=2100};
 if(!iso(d.source_modified_at.slice(0,10)))return invalid();
 let prev=after??1;const ids=new Set();
 for(const r of d.items){if(!r||Object.keys(r).length!==12||typeof r.workstream_id!=='string'||!/^[A-Z0-9][A-Z0-9-]{0,31}$/.test(r.workstream_id)||token.test(r.workstream_id)||cred.test(r.workstream_id)||/^P(?:[0-2][0-9]|3[0-4])$/.test(r.workstream_id)||ids.has(r.workstream_id)||!name(r.workstream_name)||typeof r.index_backup_status!=='string'||!Object.hasOwn(backup,r.index_backup_status)||typeof r.index_restore_status!=='string'||!Object.hasOwn(restore,r.index_restore_status)||!iso(r.index_last_checked)||!Number.isInteger(r.index_artifact_rows)||r.index_artifact_rows<0||r.index_artifact_rows>100000||!Number.isInteger(r.source_row)||r.source_row<=prev||r.source_row>59||r.source_range!==`'Project Index'!A${r.source_row}:L${r.source_row}`||!hash(r.source_row_sha)||r.review_state!==cohort||r.active!==false||r.allows_conversation_assignment!==false)return invalid();prev=r.source_row;ids.add(r.workstream_id)}
 if(d.next_row!==null&&(d.items.length!==20||d.next_row!==prev||d.total_workstreams<=20))return invalid();
 $('authority').textContent=d.authority||'';$('panel-state').textContent=t('ऐतिहासिक इंडेक्स · उम्मीदवार','Historical index · candidates');
 const info=node('article');info.append(node('h3',t('दर्ज अतिरिक्त कार्यक्षेत्र: ','Indexed additional workstreams: ')+d.total_workstreams),node('p',t('इन्हें मंज़ूर प्रोजेक्ट सूची में नहीं जोड़ा गया है। बैकअप/रिस्टोर की दर्ज स्थिति स्वतंत्र सत्यापन का प्रमाण नहीं।','Not part of the approved project list. Recorded backup/restore status is not independent restoration proof.')));
 historicalFields(info,d,[['version','संस्करण','Version'],['source_modified_at','स्रोत समय','Source modified time'],['snapshot_sha','स्नैपशॉट हैश','Snapshot hash'],['index_manifest_sha','इंडेक्स हैश','Index manifest hash'],['rowset_sha','पंक्ति समूह हैश','Rowset hash']]);$('out').append(info);
 const filter=node('div');filter.className='filter-tools';const input=inputLabel(filter,'overlay-filter','इस पेज में कार्यक्षेत्र खोजें','Filter workstreams on this page');const count=node('p');count.setAttribute('aria-live','polite');const list=node('div');list.className='portfolio-cards';$('out').append(filter,count,list);
 function draw(){list.replaceChildren();const q=input.value.trim().toLocaleLowerCase();const found=d.items.filter(r=>[r.workstream_id,r.workstream_name,backup[r.index_backup_status]].some(x=>x.toLocaleLowerCase().includes(q)));count.textContent=found.length+' / '+d.items.length+' '+t('इस पेज के रिकॉर्ड','records on this page');for(const r of found){const card=node('article');card.append(node('h3',r.workstream_id+' · '+r.workstream_name));historicalFields(card,{...r,index_backup_status:backup[r.index_backup_status],index_restore_status:restore[r.index_restore_status]},[['index_backup_status','दर्ज बैकअप स्थिति','Recorded backup status'],['index_artifact_rows','दर्ज आर्टिफैक्ट पंक्तियाँ','Indexed artifact rows'],['index_restore_status','दर्ज रिस्टोर स्थिति','Recorded restore status'],['index_last_checked','दर्ज जाँच तारीख','Recorded check date']]);const details=node('details');details.append(node('summary',t('स्रोत प्रमाण विवरण','Source provenance')));historicalFields(details,r,[['source_range','स्रोत रेंज','Source range'],['source_row_sha','पंक्ति हैश','Row hash']]);card.append(details,node('p',t('सिर्फ इंडेक्स उम्मीदवार। वर्तमान स्थिति अज्ञात।','Index candidate only. Current status unknown.')));list.append(card)}if(!found.length)list.append(node('p',t('इस पेज/फिल्टर में कोई रिकॉर्ड नहीं।','No records on this page/filter.')))}
 input.oninput=draw;draw();if(after!==null)$('out').append(action(t('पहला पेज','First page'),()=>run('overlay_workstreams',{})));if(d.next_row!==null)$('out').append(action(t('अगला पेज','Next page'),()=>run('overlay_workstreams',{after_row:d.next_row})));
}
function captureUnbound(d){
 return d?.scope==='increment_capture_status'&&d.status==='CAPTURE_STATUS_NOT_BOUND'&&d.execution_authorized===false&&d.body_access_authorized===false&&Array.isArray(d.items)&&d.items.length===2&&d.items.every((r,i)=>r&&r.generation===['V2','V3'][i]&&r.state==='UNKNOWN_NOT_BOUND'&&r.admission_state==='UNKNOWN_NOT_BOUND'&&r.counts===null&&r.capture_sha===null&&r.rowset_sha===null&&Object.keys(r).length===6);
}
function captureStatus(d){
 if(!captureUnbound(d)){$('out').append(node('p',t('कैप्चर उत्तर सत्यापित नहीं।','Capture response not verified.')));return}
 $('authority').textContent=d.authority||'';$('panel-state').textContent=t('अलग से नहीं जुड़ा','Not separately connected');
 $('out').append(node('p',t('अज्ञात का मतलब शून्य नहीं है। मूल आर्काइव की खोज में ये कैप्चर शामिल मानना सही नहीं है।','Unknown does not mean zero. These captures are not established as part of the searchable archive.')));
 for(const r of d.items){const card=node('article');card.append(node('h3',r.generation),node('p',t('मेटाडेटा स्टेजिंग: अज्ञात','Metadata staging: unknown')),node('p',t('पूर्ण दिखे / छूटे / संग्रहित संदेश: अज्ञात','Complete visible / omitted / stored messages: unknown')),node('p',t('अलग मंजूरी: अज्ञात; इस ऐप से सामग्री नहीं खुलती।','Separate admission: unknown; this app cannot open capture bodies.')));$('out').append(card)}
 $('out').append(action(t('ऐतिहासिक मेटाडेटा पर लौटें','Back to historical metadata'),()=>run('increment_summary',{})));
}
function historicalExplorer(d,op,args,back=null){$('authority').textContent=d.authority||'';if(d.execution_authorized!==false){$('out').append(node('p',t('उत्तर सत्यापित नहीं।','Response not verified.')));return}
 const graph=op==='typed_graph',attachment=op.startsWith('attachment_'),summary=op.endsWith('_summary');const scope=attachment?'conversation_attachment_metadata':'increment_001_metadata';
 if(graph?(d.project_id!==args.project_id):(d.scope!==scope||(!summary&&d.conversation_id!==args.conversation_id))){$('out').append(node('p',t('उत्तर का स्रोत दायरा गलत है।','Response source scope mismatch.')));return}
 if(op==='increment_summary')$('out').append(action(t('अलग कैप्चर की स्थिति','Separate capture status'),()=>run('capture_status',{})));
 if(d.status?.endsWith('_NOT_BOUND')){$('panel-state').textContent=t('अलग से नहीं जुड़ा','Not separately connected');$('out').append(node('p',t('यह ऐतिहासिक स्रोत अभी अलग से अधिकृत और कनेक्ट नहीं है।','This historical source has not been separately commissioned and connected.')));return}
 if(graph){const list=Array.isArray(d.items)?d.items:[];if(!['REVIEWED_TYPED_EDGES','NO_REVIEWED_TYPED_EDGES'].includes(d.status)||list.length>20||list.some(r=>r.project_id!==args.project_id||r.to_project_id!==args.project_id||r.scope!=='reviewed_typed_edge'||r.execution_authorized!==false||!/^[a-f0-9]{64}$/.test(r.body_sha256||''))){$('out').append(node('p',t('टाइप्ड संबंध सत्यापित नहीं।','Typed relationship response not verified.')));return}
 $('out').append(node('p',t('प्रोजेक्शन की ऐतिहासिक तारीख: ','Historical projection date: ')+String(d.projection_as_of||'')),node('p',t('ये समीक्षा किए गए ऐतिहासिक संबंध हैं; तथ्य या जीवित काम का प्रमाण नहीं।','These are reviewed historical relationships, not proof of truth or active work.')));
 for(const r of list){const card=node('article');card.className='typed-edge-card';const edge=node('div');edge.className='typed-edge';edge.append(node('strong',r.from_kind+' · '+r.from_title),node('span',r.edge_kind+' →'),node('strong',r.to_kind+' · '+r.to_title));card.append(edge);historicalFields(card,r,[['observed_at','ऐतिहासिक स्रोत समय','Historical source time'],['evidence_id','प्रमाण आईडी','Evidence ID'],['body_sha256','स्रोत हैश','Source hash']]);card.append(action(t('मंज़ूर मूल स्रोत देखें','Open approved original source'),()=>run('project_evidence',{project_id:args.project_id,conversation_id:r.conversation_id,node_id:r.node_id},0,{typedReturn:true,project_id:args.project_id,offset:args.offset,expectedSourceHash:r.body_sha256})));$('out').append(card)}
 if(!list.length)$('out').append(node('p',t('इस पेज में कोई समीक्षा किया संबंध नहीं।','No reviewed relation in this page.')));
 if(d.offset===args.offset&&d.limit===20){if(d.offset>0)$('out').append(action(t('पिछला','Previous'),()=>run(op,{...args,offset:Math.max(0,d.offset-d.limit)})));if(d.has_more===true)$('out').append(action(t('अगला','Next'),()=>run(op,{...args,offset:d.offset+d.limit})))}return}
 if(!attachment)$('out').append(node('p',t('केवल इन्क्रिमेंट 001 मेटाडेटा; इन्क्रिमेंट 002 का रीडर नहीं जुड़ा। कोई संदेश सामग्री या प्रोजेक्ट मैपिंग नहीं।','Increment 001 metadata only; increment 002 reader not bound. No message body or project mapping.')));
 if(summary){const expected=attachment?'ATTACHMENT_METADATA_SUMMARY':'INCREMENT_METADATA_SUMMARY';if(d.status!==expected||!d.counts||Object.values(d.counts).some(v=>!Number.isInteger(v)||v<0)){$('out').append(node('p',t('मेटाडेटा सत्यापित नहीं।','Metadata response not verified.')));return}
 const fields=attachment?[['blobs','दर्ज ब्लॉब','Indexed blobs'],['locators','दर्ज लोकेटर','Indexed locators'],['library_rows','लाइब्रेरी रिकॉर्ड','Library records'],['library_unmatched','बिना लिंक लाइब्रेरी रिकॉर्ड','Unlinked library records'],['exact_refs','सटीक संदर्भ','Exact references'],['unresolved_refs','अनसुलझे संदर्भ','Unresolved references'],['conflict_refs','विरोधी संदर्भ','Conflicting references']]:[['captures','कैप्चर','Captures'],['stable_messages','अलग संदेश आईडी','Distinct message IDs'],['visible_versions','दिखते संस्करण','Visible versions'],['truncated_versions','अधूरे संस्करण','Truncated versions']];
 const card=node('article');historicalFields(card,d.counts,fields);$('out').append(card);
 const selector=node('div');const input=inputLabel(selector,'metadata-conversation','बातचीत की सटीक आईडी','Exact conversation ID');selector.append(action(t('मेटाडेटा देखें','View metadata'),()=>{const c=input.value.trim();if(c&&c.length<=200&&(attachment||/^[0-9a-f-]{36}$/.test(c)))run(attachment?'attachment_page':'increment_page',attachment?{conversation_id:c,after_sha:null}:{conversation_id:c,after_message:null,after_version:null});else input.focus()}));$('out').append(selector,action(t('बातचीत सूची खोलें','Open conversation index'),()=>run('conversations',{offset:0})));return}
 const list=Array.isArray(d.items)?d.items:[];if(list.length>20||![attachment?'ATTACHMENT_METADATA_PAGE':'INCREMENT_METADATA_PAGE',attachment?'NO_ATTACHMENT_METADATA':'NO_INCREMENT_METADATA'].includes(d.status)){$('out').append(node('p',t('मेटाडेटा सत्यापित नहीं।','Metadata response not verified.')));return}
 $('out').append(node('p',t('चुनी बातचीत: ','Selected conversation: ')+args.conversation_id));
 for(const r of list){const card=node('article');if(attachment){if(!['EXACT_LOCATOR','UNRESOLVED','CONFLICT'].includes(r.link_state)||!/^[a-f0-9]{64}$/.test(r.ref_sha||''))continue;card.append(node('h3',r.link_state==='EXACT_LOCATOR'?t('सटीक संदर्भ','Exact reference'):r.link_state==='UNRESOLVED'?t('अनसुलझा संदर्भ','Unresolved reference'):t('विरोधी संदर्भ','Conflict reference')));historicalFields(card,r,[['ref_sha','संदर्भ हैश','Reference hash'],['prefix_kind','पहचाना प्रकार','Detected type'],['bytes','बाइट्स','Bytes']]);if(r.link_state!=='EXACT_LOCATOR')card.append(node('p',t('फाइल की पुष्टि नहीं। कोई डाउनलोड नहीं।','File unverified. No download.')))}else{if(!/^[a-f0-9]{64}$/.test(r.observed_version_sha256||'')||typeof r.connector_truncated!=='boolean'||r.representation!=='CONNECTOR_VISIBLE_TEXT')continue;card.append(node('h3',r.connector_truncated?t('अधूरा कैप्चर','Truncated capture'):t('दिखता संस्करण','Visible version')));historicalFields(card,r,[['message_id','संदेश आईडी','Message ID'],['observed_version_sha256','संस्करण हैश','Version hash'],['author_role','लेखक भूमिका','Author role'],['source_created_at_ms','स्रोत समय (मिलीसेकंड)','Source timestamp (ms)'],['body_utf8_bytes','दिखते बाइट्स','Visible bytes']]);card.append(node('p',t('संदेश सामग्री उपलब्ध नहीं।','Message content not available.')))}$('out').append(card)}
 if(!list.length)$('out').append(node('p',t('इस पेज में कोई मेटाडेटा नहीं।','No metadata in this page.')));
 if(d.has_more===true){if(attachment&&/^[a-f0-9]{64}$/.test(d.next_sha||''))$('out').append(action(t('अगला','Next'),()=>run(op,{...args,after_sha:d.next_sha},0,back)));if(!attachment&&d.next_cursor?.after_message&&/^[a-f0-9]{64}$/.test(d.next_cursor.after_version||''))$('out').append(action(t('अगला','Next'),()=>run(op,{...args,...d.next_cursor},0,back)))}
 $('out').append(action(t('सारांश पर लौटें','Back to summary'),()=>run(attachment?'attachment_summary':'increment_summary',{})))
}
// Separate diagnostic dashboards: independent, fixed-scope reads with no action endpoints.
const diagnosticCount=x=>Number.isSafeInteger(x)&&x>=0;
function importCounts(d){
 const keys=['messages','conversations','projects','import_batches','target_messages','remaining_estimate'];
 if(!d||!keys.every(k=>diagnosticCount(d[k]))||d.target_messages<1||d.counts_only!==true||d.count_scope!=='CURRENT_READER_DB'||d.independent_reconciliation!=='NOT_BOUND_IN_RUNTIME'||d.migration_verified_complete!==false||d.remaining_estimate!==Math.max(0,d.target_messages-d.messages)||d.count_target_reached!==(d.messages===d.target_messages)||d.status!==(d.count_target_reached?'COUNT_TARGET_REACHED_RECONCILIATION_REQUIRED':'PARTIAL_OR_COUNT_MISMATCH_RECONCILIATION_REQUIRED'))return null;
 return d
}
const attachmentCountKeys=['blobs','locators','library_rows','library_unmatched','exact_refs','unresolved_refs','conflict_refs'];
function attachmentState(d){
 if(d?.scope!=='conversation_attachment_metadata'||d.execution_authorized!==false)return 'INVALID';
 if(d.status==='ATTACHMENT_METADATA_NOT_BOUND')return Array.isArray(d.items)&&!d.items.length&&!Object.hasOwn(d,'counts')?'UNBOUND':'INVALID';
 const c=d.counts;
 if(d.status!=='ATTACHMENT_METADATA_SUMMARY'||!sameKeys(c,attachmentCountKeys)||!attachmentCountKeys.every(k=>diagnosticCount(c[k]))||c.library_unmatched>c.library_rows)return 'INVALID';
 return 'REVIEWED'
}
function diagnosticCard(title,body){const a=node('article');a.append(node('h3',title),node('p',body));return a}
const unavailableCheck=()=>t('उत्तर उपलब्ध या सत्यापित नहीं; स्थिति अज्ञात।','Response unavailable or not verified; status unknown.');
function diagnosticPanel(op,data){
 const audit=op==='audit',summary=importCounts(data.summary),grid=node('div');grid.className='portfolio-cards';
 $('authority').textContent=t('केवल अलग-अलग अधिकृत रीड; ये एक साझा स्नैपशॉट या स्वतंत्र ऑडिट/रिस्टोर प्रमाण नहीं हैं।','Separate authorized reads only; not a shared snapshot or independent audit/restore proof.');
 $('out').append(grid);
 const count=diagnosticCard(audit?t('1. आयात गिनती की जाँच','1. Imported count check'):t('1. पढ़ने योग्य आर्काइव की गिनती','1. Readable archive inventory'),summary?(summary.count_target_reached?t('गिनती लक्ष्य के बराबर।','Count matches target.'):t('गिनती लक्ष्य से अलग।','Count differs from target.')):unavailableCheck());
 if(summary)historicalFields(count,summary,[['messages','आयातित संदेश','Imported messages'],['target_messages','गिनती का लक्ष्य','Count target'],['remaining_estimate','अनुमानित गिनती अंतर','Estimated count gap'],['conversations','बातचीत','Conversations'],['projects','प्रोजेक्ट','Projects'],['import_batches','आयात रसीदों की गिनती','Import receipt count']]);
 count.append(node('p',t('गिनती स्रोत की स्वतंत्र पूर्णता या बैकअप रिस्टोर का प्रमाण नहीं है।','Counts do not prove independent source reconciliation or backup restoration.')),action(t('आर्काइव बातचीत खोलें','Open archived conversations'),()=>run('conversations',{offset:0})));grid.append(count);
 if(audit){
  const d=data.source_coverage,state=coverageState(d),z=d?.totals;
  const coverage=diagnosticCard(t('2. मंज़ूर स्रोतों की हैश-जाँच','2. Approved-source hash check'),state==='REVIEWED'?t('प्रमाण कवरेज और प्रोजेक्ट मैपिंग अलग हैं।','Evidence coverage and project mapping are distinct.'):state==='UNBOUND'?t('मंज़ूर स्रोत कवरेज अलग से नहीं जुड़ा; गिनती अज्ञात।','Approved-source coverage not connected; counts unknown.'):unavailableCheck());
  if(state==='REVIEWED'){
   historicalFields(coverage,z,[['approved_mapping_pairs','मंज़ूर मैपिंग जोड़े','Approved mapping pairs'],['canonical_projects','कैनोनिकल प्रोजेक्ट','Canonical projects'],['projects_with_hash_verified_sources','हैश-जाँचे प्रमाण वाले प्रोजेक्ट','Projects with hash-verified evidence'],['stored_digest_project_nodes','दर्ज प्रमाण उम्मीदवार','Stored-digest candidates'],['hash_verified_project_nodes','हैश-जाँचे प्रमाण','Hash-verified nodes'],['archive_conversations','आर्काइव बातचीत','Archive conversations'],['hash_verified_conversations','हैश-जाँची अलग बातचीत','Distinct hash-verified conversations']]);
   coverage.append(node('p',t('इस जाँच में हैश/आकार सत्यापन नहीं हुआ: ','Candidate nodes not verified in this check: ')+(z.stored_digest_project_nodes-z.hash_verified_project_nodes)),node('p',t('मंज़ूर हैश-जाँचा प्रमाण नहीं मिला वाली बातचीत: ','Conversations without hash-verified approved evidence: ')+(z.archive_conversations-z.hash_verified_conversations)+' · '+t('यह गायब डेटा या असंबद्ध बातचीत की गिनती नहीं है।','Not a count of missing or unassigned conversations.')));
  }
  coverage.append(action(state==='REVIEWED'?t('मंज़ूर स्रोत कवरेज','Approved source coverage'):t('मंज़ूर स्रोत कवरेज दोबारा जाँचें','Recheck approved source coverage'),()=>run('source_coverage',{})));grid.append(coverage);
  const limits=diagnosticCard(t('3. स्वतंत्र समीक्षा लंबित/अज्ञात','3. Independent review not established'),t('पूरे स्रोत की समानता, तथ्य की सत्यता और वर्तमान निर्णय का स्वतंत्र प्रमाण इस ऐप में नहीं जुड़ा। हैश मिलना तथ्य की सत्यता नहीं है।','Complete source equivalence, factual accuracy and current-decision validation are not bound in this app. A matching hash is not proof of truth.'));
  limits.append(node('p',state==='REVIEWED'?t('अगला कदम: मंज़ूर स्रोत कवरेज में प्रोजेक्ट चुनें, फिर मूल स्रोत की पहचान और हैश देखें।','Next: choose a project in approved-source coverage, then inspect the original source and hash.'):t('अगला कदम: कवरेज दोबारा सत्यापित करें; जब तक जाँच अज्ञात है, स्रोत गिनती नहीं।','Next: recheck coverage; no source counts while the check is unknown.')));grid.append(limits);
 }else{
  const cap=diagnosticCard(t('2. अलग कैप्चर की स्थिति','2. Separate captures'),captureUnbound(data.capture_status)?t('V2 और V3 स्टेजिंग, सामग्री और अलग मंज़ूरी की स्थिति अज्ञात; शून्य नहीं।','V2 and V3 staging, bodies and separate admission are unknown; not zero.'):unavailableCheck());
  cap.append(action(t('अलग कैप्चर की स्थिति','Separate capture status'),()=>run('capture_status',{})));grid.append(cap);
  const d=data.attachment_summary,state=attachmentState(d),assets=diagnosticCard(t('3. अटैचमेंट पहचान की स्थिति','3. Attachment identification'),state==='REVIEWED'?t('ऐतिहासिक मेटाडेटा; फाइल सामग्री या रिस्टोर का प्रमाण नहीं।','Historical metadata; not file content or restoration proof.'):state==='UNBOUND'?t('अटैचमेंट मेटाडेटा अलग से नहीं जुड़ा; गिनती अज्ञात।','Attachment metadata not connected; counts unknown.'):unavailableCheck());
  if(state==='REVIEWED')historicalFields(assets,d.counts,[['blobs','दर्ज ब्लॉब','Indexed blobs'],['locators','दर्ज लोकेटर','Indexed locators'],['library_rows','लाइब्रेरी रिकॉर्ड','Library records'],['library_unmatched','बिना लिंक लाइब्रेरी रिकॉर्ड','Unlinked library records'],['exact_refs','सटीक संदर्भ','Exact references'],['unresolved_refs','अनसुलझे संदर्भ','Unresolved references'],['conflict_refs','विरोधी संदर्भ','Conflicting references']]);
  assets.append(action(t('अटैचमेंट मेटाडेटा खोलें','Open attachment metadata'),()=>run('attachment_summary',{})));grid.append(assets);
  const recovery=diagnosticCard(t('4. बैकअप और रिस्टोर का प्रमाण','4. Backup and restore evidence'),t('अंतिम बैकअप, अलग सत्यापित कॉपी, फाइल हैश मिलान और रिस्टोर ड्रिल का लाइव प्रमाण इस ऐप से नहीं जुड़ा; स्थिति अज्ञात है।','Last backup, independently verified copy, file-hash reconciliation and restore-drill evidence are not live-bound to this app; status unknown.'));
  recovery.append(node('p',t('अगला कदम: कैप्चर और अनसुलझे अटैचमेंट की समीक्षा करें। बैकअप/रिस्टोर अलग अधिकृत प्रक्रिया है; यहाँ से शुरू नहीं किया जा सकता।','Next: review captures and unresolved attachments. Backup/restore is a separate authorized process and cannot be initiated here.')));grid.append(recovery)
 }
 $('out').append(action(t('फिर से जाँचें','Refresh checks'),()=>run(op,{})));
}
async function readDiagnostics(op,g){
 const data={};for(const operation of op==='audit'?['summary','source_coverage']:['summary','capture_status','attachment_summary']){
  if(g!==generation||!active)return;
  try{data[operation]=await api({action:'read',operation,args:{}})}catch{data[operation]=null}
  if(g!==generation||!active)return;
 }
 if(op==='audit')rememberCoverage(data.source_coverage);diagnosticPanel(op,data);$('status').textContent='';
}
// Revenue research workspace. All design categories are generic, not private project assignments.
const revenueEngines=[
 ['factory','nontrading','बिज़नेस फैक्ट्री','Business Factory','वैध डिजिटल उत्पाद/सेवा, लाइसेंस और डिलीवरी।','Lawful digital product/service, licensing and delivery.','business factory'],
 ['paid','nontrading','अनुमत सशुल्क संसाधन कार्य','Permitted paid-resource work','स्पष्ट पात्रता वाले कार्य, बाउंटी और पुरस्कार; बिना ट्रेडिंग।','Explicitly eligible paid tasks, bounties and rewards; non-trading.','paid tasks'],
 ['machine','nontrading','मशीन-टू-मशीन सेवाएँ','Machine-to-machine services','अनुमोदित मशीन खरीदारों को उपयोगी सेवा, अनुबंध और भुगतान की जाँच।','Useful services to authorized machine buyers; check contracts and payout.','agent services'],
 ['knowledge','nontrading','ज्ञान और डेटा','Knowledge and data','वैध अधिकारों वाले डेटा/ज्ञान उत्पाद; निजता और गुणवत्ता की जाँच।','Rights-cleared knowledge/data products; check privacy and quality.','knowledge licensing'],
 ['exchange','nontrading','अधिकृत संसाधन एक्सचेंज','Authorized resource exchange','अनुमत संसाधन या सेवा का लेनदेन; स्वामित्व और शर्तें जाँचें।','Authorized resource or service exchange; verify ownership and terms.','resource exchange'],
 ['scale','scaling','नियंत्रित स्केलिंग','Controlled scaling','सत्यापित चैनल को क्षमता/लागत अनुसार बढ़ाएँ; यह खुद कोई कमाई का अलग स्रोत नहीं।','Scale a verified channel within capacity/cost; not an independent revenue stream.','scaling economics']
];
const qualification=[
 ['demand','माँग और वास्तविक खरीदार','Demand and actual buyer','पहले वास्तविक भुगतानकर्ता, उसकी जरूरत, काम और लिखित स्वीकार्यता जाँचें।','First verify a genuine payer, actual demand, defined deliverable and written acceptance.'],
 ['rights','स्वामित्व, लाइसेंस और प्लेटफॉर्म शर्तें','Rights, licensing and platform terms','उत्पाद/डेटा/स्रोत का अधिकार और अनुमत उपयोग जाँचें।','Verify asset/data/source rights and permitted use.'],
 ['ai','AI/ऑटोमेशन की स्पष्ट पात्रता','Explicit AI/automation eligibility','प्लेटफॉर्म या ग्राहक की लागू AI और ऑटोमेशन शर्तें जाँचें।','Verify applicable platform or customer rules for AI and automation.'],
 ['delivery','डिलीवरी, गुणवत्ता और ग्राहक स्वीकृति','Delivery, quality and customer acceptance','वास्तविक टेस्ट, कार्य परिणाम और ग्राहक स्वीकृति का प्रमाण जाँचें।','Verify actual test, deliverable and customer acceptance evidence.'],
 ['payout','भारत में वैध भुगतान/पहचान/निकासी','Lawful India payout, identity and withdrawal','भारत में वैध पात्रता, निकासी और भुगतान की शर्तें जाँचें; यहाँ भुगतान नहीं।','Verify lawful India eligibility, withdrawal and payout terms; no payment here.'],
 ['economics','सकल आय, शुल्क, टैक्स/FX, लागत/मार्जिन','Gross receipts, fees, tax/FX, costs and margin','वास्तविक शुल्क, डिलीवरी/आवर्ती लागत और अनुमानित बनाम वास्तविक नेट परिणाम अलग जाँचें।','Separate actual fees, delivery/recurring costs and estimated versus realized net outcomes.'],
 ['capital','शुरुआती पूँजी, समय और आवर्ती लागत','Upfront capital, time and recurring cost','शुरुआती निवेश और आवर्ती समय/लागत की सीमा जाँचें; शून्य लागत मानकर न चलें।','Verify upfront capital and ongoing time/cost; do not assume zero cost.'],
 ['settlement','वास्तव में मिला भुगतान और मिलान','Actually settled payment and reconciliation','स्वतंत्र इनवॉइस/रसीद, भुगतान निपटान और नेट लेजर मिलान जाँचें; दावा या डेमो प्रमाण नहीं।','Verify independent invoice/receipt, settlement and net ledger reconciliation; claims or demos are not proof.']
];
const qualificationStates=['UNKNOWN','REVIEW','SELF_CHECKED','BLOCKED'];
const newQualification=()=>({filter:'ALL',checks:Object.fromEntries(qualification.map(([k])=>[k,'UNKNOWN'])),refs:new Map()});
const qualificationKey=k=>qualification.some(([id])=>id===k);
// One explicitly selected review reference per criterion, session-only. Not proof of the criterion.
function clearQualificationRefs(){if(revenueState?.assessments)for(const a of revenueState.assessments.values())a.refs.clear()}
function qualificationRef(r,p,k){return qualificationKey(k)&&sameKeys(r,['project_id','conversation_id','node_id','body_sha256','mappingManifest'])&&r.project_id===p&&revenueHas(p)&&sourceId(r.conversation_id)&&sourceId(r.node_id)&&sourceHash(r.body_sha256)&&sourceHash(r.mappingManifest)&&coverageCache?.ids===topicRosterKey()&&coverageCache.rows[p]?.approved_mapping_pairs>0&&coverageCache.rows[p]?.hash_verified_project_nodes>0&&coverageCache.mappingManifest===r.mappingManifest}
const domainOps=new Set(['research','science','patents','economics','hybrid','decisions']);
const domainTerms={research:['research','study','r&d','research and development','रिसर्च','अनुसंधान','शोध'],science:['science','scientific','health','ayurved','biology','physics','medical','विज्ञान','वैज्ञानिक','स्वास्थ्य','आयुर्वेद'],patents:['patent','invention','innovation','intellectual property','पेटेंट','आविष्कार','नवाचार'],economics:['economic','finance','revenue','business','trade','market','आर्थिक','अर्थ','वित्त','व्यापार','कमाई','रेवेन्यू'],hybrid:[],decisions:[],revenue_intelligence:['revenue','income','monetiz','business','commercial','earn','कमाई','रेवेन्यू','आय','व्यापार']};
let revenueRoster=[],revenueState=null,coverageCache=null;
const topicViewStates=new Map(),comparisonViewStates=new Map();let portfolioViewState=null;
const topicModes=['all','label','covered','unlinked','unknown'];
const topicHomeAllowed=op=>op==='revenue_intelligence'||domainOps.has(op);
const topicRosterKey=()=>revenueRoster.map(r=>r.id).sort().join('|');
const safeTopicQuery=x=>typeof x==='string'&&x.length<=200&&!/[\x00-\x1f]/.test(x);
function topicView(op,clusters){
 const fallback={query:'',cluster:'',match:(domainTerms[op]||[]).length&&revenueRoster.some(r=>labelMatch(r,op))?'label':'all',page:0};
 const saved=topicHomeAllowed(op)?topicViewStates.get(op):null;
 if(!saved||saved.roster!==topicRosterKey()||!safeTopicQuery(saved.query)||typeof saved.cluster!=='string'||!topicModes.includes(saved.match)||!Number.isInteger(saved.page)||saved.page<0||saved.page>3)return fallback;
 return {query:saved.query,cluster:clusters.includes(saved.cluster)?saved.cluster:'',match:saved.match,page:clusters.includes(saved.cluster)||saved.cluster===''?saved.page:0}
}
function revenueClear(){revenueRoster=[];revenueState=null;coverageCache=null;portfolioViewState=null;topicViewStates.clear();comparisonViewStates.clear()}
function revenueRememberRows(items){
 if(!Array.isArray(items)||items.length>35||items.some(r=>!r||!sourceProject(r.project_id)||typeof r.name!=='string'||r.name.length>1000||['cluster','status','next_action','source_confidence','governance_note'].some(k=>r[k]!==undefined&&(typeof r[k]!=='string'||r[k].length>1000)))||new Set(items.map(r=>r.project_id)).size!==items.length){revenueRoster=[];coverageCache=null;portfolioViewState=null;topicViewStates.clear();comparisonViewStates.clear();revenueState=null;return}
  const latest=items.map(r=>({id:r.project_id,label:(r.name||r.project_id).slice(0,240),cluster:r.cluster||'',status:r.status||'',next_action:r.next_action||'',source_confidence:r.source_confidence||'',governance_note:r.governance_note||''}));
 if(topicRosterKey()!==latest.map(r=>r.id).sort().join('|')){coverageCache=null;portfolioViewState=null;topicViewStates.clear();comparisonViewStates.clear();revenueState=null}
 revenueRoster=latest;
 return true
}
const revenueHas=p=>sourceProject(p)&&revenueRoster.some(r=>r.id===p);
const revenueReturn=(op,a,b)=>b?.revenueReturn===true&&b.entryOp===op&&(!b.home||b.home==='revenue_intelligence'||domainOps.has(b.home))&&(literalOps.has(op)?b.project_id===null:revenueHas(a.project_id)&&b.project_id===a.project_id)&&(literalOps.has(op)||['context','project_evidence_search','project_evidence_browse','graph','decisions','tasks'].includes(op));
const revenueSourceReturn=(a,b)=>b?.revenueSourceReturn===true&&(!b.home||b.home==='revenue_intelligence'||domainOps.has(b.home))&&revenueHas(a.project_id)&&b.project_id===a.project_id&&b.conversation_id===a.conversation_id&&b.node_id===a.node_id&&sourceHash(b.expectedSourceHash)&&(b.expectedMappingManifest===undefined||sourceHash(b.expectedMappingManifest)&&coverageCache?.mappingManifest===b.expectedMappingManifest&&coverageCache?.ids===topicRosterKey())&&['project_evidence_search','project_evidence_browse'].includes(b.entryOp)&&b.listArgs?.project_id===a.project_id&&sourceOffset(b.listArgs.offset)&&(b.entryOp==='project_evidence_search'?sameKeys(b.listArgs,['project_id','q','offset'])&&sourceId(b.listArgs.q):sameKeys(b.listArgs,['project_id','offset']));
const revenueMarker=(op,a,home='revenue_intelligence')=>({revenueReturn:true,entryOp:op,project_id:literalOps.has(op)?null:a.project_id,home});
function revenueBack(op,args,b){if(revenueReturn(op,args,b)){const home=b.home||'revenue_intelligence';$('out').prepend(action(home==='revenue_intelligence'?t('रेवेन्यू इंटेलिजेंस पर लौटें','Back to Revenue Intelligence'):t('विषय के प्रोजेक्ट प्रमाण पर लौटें','Back to topic project evidence'),()=>run(home,{})))}}
function rememberCoverage(d){
 const state=coverageState(d),ids=revenueRoster.map(r=>r.id).sort().join('|'),previous=coverageCache;
 if(state!=='REVIEWED'||d.items.map(r=>r.project_id).sort().join('|')!==ids){clearQualificationRefs();coverageCache=null;return state==='UNBOUND'?'UNBOUND':'UNKNOWN'}
 if(previous?.ids!==ids||previous?.mappingManifest!==d.mapping_manifest_sha256)clearQualificationRefs();
 const rows=Object.fromEntries(d.items.map(r=>[r.project_id,{approved_mapping_pairs:r.approved_mapping_pairs,hash_verified_project_nodes:r.hash_verified_project_nodes,hash_verified_conversations:r.hash_verified_conversations,stored_digest_project_nodes:r.stored_digest_project_nodes,source_conversations:r.source_conversations,reference_occurrences:r.reference_occurrences}]));
 coverageCache={ids,rows,mappingManifest:d.mapping_manifest_sha256};
 // Never let an unselected project or a filtered-out criterion retain a lost reference.
 // Aggregate counts cannot identify which particular source was lost, even if counts stay positive.
 if(revenueState?.assessments)for(const [p,a] of revenueState.assessments){
  const old=previous?.rows[p],now=rows[p];
  if(!old||!now||Object.keys(now).some(k=>now[k]<old[k])){a.refs.clear();continue}
  for(const [k,ref] of a.refs)if(!qualificationRef(ref,p,k))a.refs.delete(k);
 }
 return 'REVIEWED'
}
function labelMatch(r,op){const v=(r.label+' '+r.cluster).toLocaleLowerCase();return (domainTerms[op]||[]).some(x=>v.includes(x))}
function evidenceBadge(r,m,card){
 if(!m){card.append(node('p',t('मंज़ूर प्रमाण कवरेज: अज्ञात','Approved evidence coverage: unknown')));return}
 historicalFields(card,m,[['approved_mapping_pairs','दर्ज मंज़ूर मैपिंग जोड़े','Approved mapping pairs'],['hash_verified_project_nodes','हैश-जाँचे प्रोजेक्ट संदेश','Hash-verified project messages'],['stored_digest_project_nodes','दर्ज प्रमाण उम्मीदवार','Stored-digest candidates']]);
 card.append(node('p',m.approved_mapping_pairs===0?t('इस जाँच में मंज़ूर मैपिंग नहीं मिली; डेटा गायब या असंबद्ध होने का दावा नहीं।','No approved mapping in this check; not a claim of missing or unassigned data.'):m.hash_verified_project_nodes===0?t('मैपिंग दर्ज है; इस जाँच में हैश-जाँचा संदेश नहीं।','Mapping recorded; no hash-verified message in this check.'):t('मंज़ूर स्रोत और हैश मौजूद; तथ्य, वर्तमान निर्णय या निपटान का प्रमाण नहीं।','Approved source hashes present; not proof of facts, current decisions or settlement.')))
}
// Comparison is an explicit metadata-only intersection of two already-selected approved pages.
// No automatic requests, semantic inference, raw body rendering or retained result.
const overlapKeys=['project_id','conversation_id','node_id','author_role','body_sha256','decision_status','decision_sha256','occurrence_sha256','source_pack_sha256','source_shard_sha256','ref_occurrences','title','hash_verified','scope'];
const overlapNum=x=>Number.isSafeInteger(x)&&x>=0&&x<=1000000;
function overlapPage(d,p,offset,cov){
 const m=cov?.rows[p],max=m?.stored_digest_project_nodes;
 if(!m||!sourceProject(p)||!sourceHash(cov.mappingManifest)||!sourceOffset(offset)||offset%20||!overlapNum(max)||max===0||max>500||offset>=max)return null;
 const expected=Math.min(20,max-offset);
 if(!sameKeys(d,['project_id','authority','execution_authorized','mapping_manifest_sha256','status','evidence','approved_conversation_mappings','stored_digest_match_candidates','matching_source_ref_occurrences','page_verified_nodes','page_unverified_omitted','offset','limit','has_more'])||d.project_id!==p||d.execution_authorized!==false||d.mapping_manifest_sha256!==cov.mappingManifest||d.offset!==offset||d.limit!==20||d.has_more!==(offset+expected<max)||!Array.isArray(d.evidence)||d.evidence.length>20||!overlapNum(d.page_verified_nodes)||!overlapNum(d.page_unverified_omitted)||d.page_verified_nodes!==d.evidence.length||d.page_verified_nodes+d.page_unverified_omitted!==expected||d.page_verified_nodes>m.hash_verified_project_nodes||d.page_unverified_omitted>max-m.hash_verified_project_nodes||d.approved_conversation_mappings!==m.approved_mapping_pairs||d.stored_digest_match_candidates!==max||d.matching_source_ref_occurrences!==m.reference_occurrences||d.status!==(d.evidence.length?'APPROVED_HISTORICAL_MATCHES':'NO_APPROVED_MATCH'))return null;
 const byConversation=new Map(),byNode=new Map();
 for(const r of d.evidence){
  if(!sameKeys(r,overlapKeys)||r.project_id!==p||r.scope!=='approved_project'||r.hash_verified!==true||r.author_role!=='user'||!['APPROVED_PRIMARY','APPROVED_SECONDARY'].includes(r.decision_status)||!sourceId(r.conversation_id)||!sourceId(r.node_id)||typeof r.title!=='string'||r.title.length>240||!['body_sha256','decision_sha256','occurrence_sha256','source_pack_sha256','source_shard_sha256'].every(k=>sourceHash(r[k]))||!overlapNum(r.ref_occurrences)||r.ref_occurrences<1)return null;
  const key=JSON.stringify([r.conversation_id,r.node_id]),prior=byConversation.get(r.conversation_id);
  if(byNode.has(key)||prior&&prior.title!==r.title)return null;
  const bucket=prior||{title:r.title,rows:[]};bucket.rows.push(r);byConversation.set(r.conversation_id,bucket);byNode.set(key,r)
 }
 if(byConversation.size>m.hash_verified_conversations||d.evidence.reduce((n,r)=>n+r.ref_occurrences,0)>m.reference_occurrences)return null;
 return {byConversation,byNode,verified:d.page_verified_nodes,omitted:d.page_unverified_omitted,more:d.has_more,offset,total:max}
}
// One explicit bounded grouped index; no body copies/semantic classification or automatic scan.
async function conversationIndexPanel(g,args,b){
 const p=args.project_id,out=$('out'),home=b?.homeBack??null,roster=topicRosterKey();
 const current=()=>active&&generation===g&&topicRosterKey()===roster&&revenueHas(p),covNow=()=>coverageCache?.ids===topicRosterKey()?coverageCache:null;
 if(!sameKeys(args,['project_id'])||!sourceProject(p)||!current()){out.append(node('p',t('दायरा सत्यापित नहीं।','Project scope not verified.')));return}
 const allowed=c=>!!c&&c===covNow()&&sourceHash(c.mappingManifest)&&overlapNum(c.rows[p]?.stored_digest_project_nodes)&&c.rows[p].stored_digest_project_nodes>0&&c.rows[p].stored_digest_project_nodes<=500&&c.rows[p].hash_verified_project_nodes>0&&c.rows[p].approved_mapping_pairs>0;
 const controls=node('article'),notice=node('p'),results=node('div');notice.setAttribute('role','status');out.append(node('h3',p+' · '+t('मंज़ूर बातचीत सूचकांक','Approved conversation index')),node('p',t('मंज़ूर स्रोतों के सभी सीमित पेज अलग-अलग रीड हैं; एक ही क्षण का डेटाबेस स्नैपशॉट नहीं। एक कार्ड एक स्रोत बातचीत है, विषय, नवीनता, तथ्य, कार्य या कमाई का प्रमाण नहीं।','All bounded approved source pages are separate reads, not one atomic database snapshot. One card identifies one source conversation, not proof of topic, novelty, fact, task or revenue.')),controls,notice,results);
 let serial=0,running=false;
 const check=action(t('मंज़ूर कवरेज अभी जाँचें','Check approved coverage now'),async()=>{if(!current()||running)return;const lease=++serial;results.replaceChildren();running=true;drawControls();try{const d=await api({action:'read',operation:'source_coverage',args:{}});if(!current()||lease!==serial)return;rememberCoverage(d)}catch{if(!current()||lease!==serial)return;clearQualificationRefs();coverageCache=null}finally{if(current()&&lease===serial){running=false;drawControls();describeCoverage()}}});
 const build=action(t('सभी मंज़ूर स्रोत समूह बनाएं','Group all approved sources'),async()=>{const cov=covNow();if(!current()||running||!allowed(cov))return;const m=cov.rows[p],lease=++serial,pages=Math.ceil(m.stored_digest_project_nodes/20);if(pages<1||pages>25)return;running=true;results.replaceChildren();drawControls();const valid=()=>current()&&lease===serial&&coverageCache===cov&&covNow()===cov&&allowed(cov);const groups=new Map(),seen=new Set();let verified=0,omitted=0,refs=0;
 try{
  for(let i=0;i<pages;i++){
   if(!valid())return;notice.textContent=t('मंज़ूर स्रोत पेज जाँच: ','Checking approved source page: ')+(i+1)+' / '+pages;
   const d=await api({action:'read',operation:'project_evidence_browse',args:{project_id:p,offset:i*20}});if(!valid())return;const page=overlapPage(d,p,i*20,cov);if(!page)throw Error('page');verified+=page.verified;omitted+=page.omitted;
   for(const r of d.evidence){const k=JSON.stringify([r.conversation_id,r.node_id]),prior=groups.get(r.conversation_id);if(seen.has(k)||prior&&(prior.title!==r.title||prior.kind!==r.decision_status||prior.decision!==r.decision_sha256))throw Error('mixed');seen.add(k);const group=prior||{title:r.title,kind:r.decision_status,decision:r.decision_sha256,refs:0,nodes:[]};group.refs+=r.ref_occurrences;refs+=r.ref_occurrences;group.nodes.push({conversation_id:r.conversation_id,node_id:r.node_id,body_sha256:r.body_sha256});groups.set(r.conversation_id,group)}
  }
  if(!valid())return;if(verified!==m.hash_verified_project_nodes||omitted!==m.stored_digest_project_nodes-m.hash_verified_project_nodes||groups.size!==m.hash_verified_conversations||m.approved_mapping_pairs<groups.size||refs>m.reference_occurrences||omitted===0&&refs!==m.reference_occurrences)throw Error('counts');
  notice.textContent=t('मंज़ूर स्रोत पेज जाँच पूरी: ','Approved source pages checked: ')+pages+' / '+pages;
  results.append(node('p',t('अलग सत्यापित बातचीत: ','Distinct verified conversations: ')+groups.size+' · '+t('सत्यापित संदेश: ','Verified messages: ')+verified+' · '+t('हैश/आकार से हटाए: ','Hash/size omitted: ')+omitted),node('p',t('दर्ज मंज़ूर मैपिंग: ','Recorded approved mappings: ')+m.approved_mapping_pairs+' · '+t('इस जाँच में सत्यापित बातचीत के बिना मंज़ूर मैपिंग: ','Mappings without verified conversation in this check: ')+(m.approved_mapping_pairs-groups.size)+' · '+t('डेटा गायब या असंबद्ध होने का दावा नहीं।','Not a claim of missing or unassigned data.')),node('p',t('सत्यापित संदर्भ बार: ','Verified reference occurrences: ')+refs+' / '+m.reference_occurrences));
  const box=node('article'),query=inputLabel(box,'conversation-index-title','बातचीत के शीर्षक में खोज','Filter conversation titles'),filter=selectLabel(box,'conversation-index-kind','मैपिंग प्रकार','Mapping type',[['',t('सभी','All')],['APPROVED_PRIMARY',t('मुख्य','Primary')],['APPROVED_SECONDARY',t('सहायक','Secondary')]]),count=node('p'),list=node('div');count.setAttribute('role','status');box.append(count,list);results.append(box);
  const all=[...groups.values()].sort((a,b)=>a.title.localeCompare(b.title));let drawSerial=0;function draw(){if(!valid())return;const drawLease=++drawSerial;list.replaceChildren();const needle=query.value.trim().toLocaleLowerCase(),shown=all.filter(x=>(!filter.value||x.kind===filter.value)&&x.title.toLocaleLowerCase().includes(needle));count.textContent=shown.length+' / '+all.length+' '+t('दिखती सत्यापित बातचीत','visible verified conversations');for(const r of shown){const card=node('details');card.className='conversation-index-group';card.append(node('summary',(r.title||t('बातचीत','Conversation'))+' · '+r.nodes.length+' '+t('सत्यापित संदेश','verified messages')),node('p',(r.kind==='APPROVED_PRIMARY'?t('मंज़ूर मुख्य स्रोत','Approved primary source'):t('मंज़ूर सहायक स्रोत','Approved secondary source'))+' · '+t('संदर्भ बार: ','Reference occurrences: ')+r.refs));r.nodes.forEach((n,i)=>card.append(action(t('मूल प्रमाण देखें','Open approved evidence')+' '+(i+1),()=>{if(valid()&&drawLease===drawSerial)return run('project_evidence',{project_id:p,conversation_id:n.conversation_id,node_id:n.node_id},0,{indexReturn:true,project_id:p,conversation_id:n.conversation_id,node_id:n.node_id,expectedSourceHash:n.body_sha256,expectedMappingManifest:cov.mappingManifest,homeBack:home})})));list.append(card)}if(!shown.length)list.append(node('p',t('इस फिल्टर में कोई बातचीत नहीं।','No conversation matches this filter.')))}query.oninput=draw;filter.onchange=draw;draw();
 }catch{if(valid()){results.replaceChildren();notice.textContent=t('समूह जाँच असत्यापित या अधूरी; कोई आंशिक कार्ड नहीं दिखाया गया।','Grouped index check unverified or incomplete; no partial cards displayed.')}}finally{if(current()&&lease===serial){running=false;drawControls()}}});
 const cancel=action(t('समूह जाँच रोकें','Cancel grouping'),()=>{if(!current()||!running)return;serial++;running=false;results.replaceChildren();notice.textContent=t('जाँच रोकी; कोई समूह परिणाम नहीं।','Check cancelled; no grouped result.');drawControls()});
 function describeCoverage(){const c=covNow(),m=c?.rows[p];notice.textContent=!m?t('मंज़ूर कवरेज अज्ञात; पहले स्पष्ट कवरेज जाँचें।','Approved coverage unknown; check coverage explicitly first.'):!allowed(c)?t('इस जाँच में समूह योग्य सत्यापित स्रोत नहीं या सीमा से अधिक; यह गायब डेटा का प्रमाण नहीं।','No eligible verified sources in this check, or above the bound; not proof of missing data.'):t('मंज़ूर कवरेज जाँची गई। समूह बनाने के लिए स्पष्ट बटन चुनें।','Approved coverage checked. Choose the explicit grouping button.');}
 function drawControls(){check.disabled=running;build.disabled=running||!allowed(covNow());cancel.disabled=!running}
 controls.append(check,build,cancel);drawControls();describeCoverage();
 const homeArgs={project_id:p,offset:0};
 if(home&&revenueReturn('project_evidence_browse',homeArgs,home)){const target=home.home||'revenue_intelligence';out.prepend(action(target==='revenue_intelligence'?t('रेवेन्यू इंटेलिजेंस पर लौटें','Back to Revenue Intelligence'):t('विषय के प्रोजेक्ट प्रमाण पर लौटें','Back to topic project evidence'),()=>{if(!current()||!revenueReturn('project_evidence_browse',homeArgs,home))return;return run(target,{})}))}else controls.append(action(t('दर्ज प्रोजेक्ट देखें','Open recorded projects'),()=>{if(current())return run('projects',{})}));
 // A click on Return and recheck index explicitly requests a new bounded read; language rerender does not.
 if(b?.recheckIndex===true){lastRead={op:'approved_conversation_index',args:{project_id:p},scannedBefore:0,graphBack:{homeBack:home}};if(allowed(covNow()))await build.onclick()}
}
function timelineArgs(a){return sameKeys(a,['project_id','offset','order'])&&sourceProject(a.project_id)&&sourceOffset(a.offset)&&a.offset%20===0&&a.order==='conversation_updated_desc'}
function timelineStamp(x){if(x===null)return true;if(typeof x!=='string'||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z$/.test(x)||!Number.isFinite(Date.parse(x)))return false;return new Date(x).toISOString()===x.slice(0,23)+'Z'}
function timelinePanel(d,args,b,g){
 const out=$('out'),p=args.project_id,deny=()=>out.append(node('p',t('स्रोत समयरेखा सत्यापित नहीं।','Source timeline not verified.')));
 if(!timelineArgs(args)||!revenueHas(p)||!d||d.execution_authorized!==false)return deny();
 if(d.status==='PROJECT_EVIDENCE_NOT_BOUND'){if(!d.evidence)out.append(node('p',t('मंज़ूर स्रोत जुड़े नहीं; तारीख अज्ञात।','Approved sources not connected; dates unknown.')));else deny();return}
 const {order,...legacy}=d,max=d.stored_digest_match_candidates,offset=args.offset,m=d.approved_conversation_mappings,refs=d.matching_source_ref_occurrences;
 if(order!==args.order||!sourceHash(d.mapping_manifest_sha256)||b?.timelinePageManifest!==undefined&&b.timelinePageManifest!==d.mapping_manifest_sha256||!overlapNum(max)||max>500||offset>max||!overlapNum(m)||!overlapNum(refs)||!Array.isArray(d.evidence))return deny();
 const cov=coverageCache?.ids===topicRosterKey()?coverageCache:null,known=cov?.rows[p];
 if(cov&&(!known||cov.mappingManifest!==d.mapping_manifest_sha256||known.stored_digest_project_nodes!==max||known.approved_mapping_pairs!==m||known.reference_occurrences!==refs))return deny();
 const pageN=Math.min(20,max-offset);
 if(!sameKeys(legacy,['project_id','authority','execution_authorized','mapping_manifest_sha256','status','evidence','approved_conversation_mappings','stored_digest_match_candidates','matching_source_ref_occurrences','page_verified_nodes','page_unverified_omitted','offset','limit','has_more'])||d.project_id!==p||typeof d.authority!=='string'||d.authority.length>1500||d.limit!==20||d.offset!==offset||d.status!==(d.evidence.length?'APPROVED_HISTORICAL_MATCHES':'NO_APPROVED_MATCH')||!overlapNum(d.page_verified_nodes)||!overlapNum(d.page_unverified_omitted)||d.page_verified_nodes!==d.evidence.length||d.page_verified_nodes+d.page_unverified_omitted!==pageN||d.has_more!==(offset+pageN<max)||refs<max||max>0&&m===0||known&&(d.page_verified_nodes>known.hash_verified_project_nodes||d.page_unverified_omitted>max-known.hash_verified_project_nodes))return deny();
 let last=null,unknown=false;const sameConv=new Map(),seen=new Set();let seenRefs=0;
 for(const r of d.evidence){
  if(!sameKeys(r,[...overlapKeys,'conversation_updated_at'])||r.project_id!==p||r.scope!=='approved_project'||r.hash_verified!==true||r.author_role!=='user'||!['APPROVED_PRIMARY','APPROVED_SECONDARY'].includes(r.decision_status)||!sourceId(r.conversation_id)||!sourceId(r.node_id)||typeof r.title!=='string'||r.title.length>240||!['body_sha256','decision_sha256','occurrence_sha256','source_pack_sha256','source_shard_sha256'].every(k=>sourceHash(r[k]))||!overlapNum(r.ref_occurrences)||r.ref_occurrences<1||!timelineStamp(r.conversation_updated_at))return deny();
  const stamp=r.conversation_updated_at,key=JSON.stringify([r.conversation_id,r.node_id]),prior=sameConv.get(r.conversation_id);
  if(seen.has(key)||stamp!==null&&(unknown||last!==null&&stamp>last)||prior&&(prior.stamp!==stamp||prior.title!==r.title))return deny();
  seen.add(key);sameConv.set(r.conversation_id,{stamp,title:r.title});seenRefs+=r.ref_occurrences;if(stamp===null)unknown=true;else last=stamp;
 }
 if(seenRefs>refs||sameConv.size>m||known&&sameConv.size>known.hash_verified_conversations)return deny();
 const manifest=d.mapping_manifest_sha256,current=()=>active&&generation===g&&revenueHas(p),frame={timelinePageManifest:manifest,homeBack:b?.homeBack||null};
 $('authority').textContent=d.authority||'';out.append(node('h3',p+' · '+t('मंज़ूर स्रोत समयरेखा','Approved source timeline')),node('p',t('बातचीत का दर्ज अंतिम अपडेट (UTC), संदेश, निर्णय या शोध की असली तारीख नहीं। हर पेज अलग रीड है; सभी ऐतिहासिक बातचीत का दावा नहीं।','Recorded conversation last update (UTC), not message, decision or actual research date. Pages are separate reads; not all historic conversations.')));
 const summary=node('p',t('इस पेज पर सत्यापित: ','Verified on this page: ')+d.page_verified_nodes+' · '+t('हैश/आकार से हटाए: ','Hash/size omitted: ')+d.page_unverified_omitted+' · '+t('दर्ज उम्मीदवार: ','Stored candidates: ')+max+' · '+t('मैपिंग: ','Mappings: ')+m);summary.setAttribute('role','status');out.append(summary);
 let group=undefined;for(const r of d.evidence){const date=r.conversation_updated_at===null?null:r.conversation_updated_at.slice(0,10);if(date!==group){group=date;out.append(node('h4',date===null?t('तारीख अज्ञात','Date unknown'):date+' UTC'))}const card=node('article');card.append(node('h3',r.title||t('बातचीत','Conversation')),node('p',r.conversation_updated_at===null?t('अंतिम अपडेट दर्ज नहीं','Last update not recorded'):r.conversation_updated_at),node('p',r.decision_status==='APPROVED_PRIMARY'?t('मंज़ूर मुख्य स्रोत','Approved primary source'):t('मंज़ूर सहायक स्रोत','Approved secondary source')),node('p',t('हैश मिला: ','Hash matched: ')+r.body_sha256),action(t('मूल प्रमाण देखें','Open evidence'),()=>{if(current())return run('project_evidence',{project_id:p,conversation_id:r.conversation_id,node_id:r.node_id},0,{timelineReturn:true,timelineArgs:{...args},conversation_id:r.conversation_id,node_id:r.node_id,expectedSourceHash:r.body_sha256,expectedMappingManifest:manifest,homeBack:frame.homeBack})}));out.append(card)}
 if(!d.evidence.length)out.append(node('p',t('इस पेज में सत्यापित स्रोत नहीं; डेटा गायब होने का दावा नहीं।','No verified source on this page; not a claim of missing data.')));
 if(offset>0)out.append(action(t('पिछला समयरेखा पेज','Previous timeline page'),()=>{if(current())return run('project_evidence_browse',{...args,offset:Math.max(0,offset-20)},0,frame)}));
 if(d.has_more)out.append(action(t('अगला समयरेखा पेज','Next timeline page'),()=>{if(current())return run('project_evidence_browse',{...args,offset:offset+20},0,frame)}));
 if(frame.homeBack&&revenueReturn('project_evidence_browse',args,frame.homeBack))revenueBack('project_evidence_browse',args,frame.homeBack);else out.append(action(t('मंज़ूर स्रोत सूची','Approved source list'),()=>{if(current())return run('project_evidence_browse',{project_id:p,offset:0})}));
}
function intersectOverlap(a,b){
 if(!a||!b)return null;const shared=[];
 for(const [id,l] of a.byConversation){const r=b.byConversation.get(id);if(!r)continue;if(l.title!==r.title)return null;
  const exact=[];for(const x of l.rows){const y=b.byNode.get(JSON.stringify([x.conversation_id,x.node_id]));if(!y)continue;
   if(x.body_sha256!==y.body_sha256||x.author_role!==y.author_role)return null;
   exact.push({hash:x.body_sha256,a:x.decision_status,b:y.decision_status})
  }
  shared.push({title:l.title,first:l.rows.length,second:r.rows.length,exact})
 }
 return {shared,exactCount:shared.reduce((n,x)=>n+x.exact.length,0),aOnly:a.byConversation.size-shared.length,bOnly:b.byConversation.size-shared.length}
}
function overlapComparison(root,choice,valid,cov){
 const box=node('article');box.className='decision-overlap';box.append(node('h4',t('दो प्रोजेक्ट में साझा मंज़ूर स्रोत','Shared approved sources across two projects')),node('p',t('दो चुने स्रोत पेजों की पहचान की तुलना करें। समान बातचीत या संदेश एक ही स्रोत को पहचानता है; विषय, तथ्य, कमाई या प्रोजेक्ट असाइनमेंट का प्रमाण नहीं।','Compare identity in two selected source pages. A common conversation or message identifies a shared source, not a topic, fact, revenue or project assignment.')));root.append(box);
 const p=choice.a,q=choice.b,allowed=()=>valid()&&coverageCache===cov&&cov?.ids===topicRosterKey()&&p!==q&&[p,q].every(x=>revenueHas(x)&&cov.rows[x]?.approved_mapping_pairs>0&&cov.rows[x]?.hash_verified_project_nodes>0&&cov.rows[x]?.stored_digest_project_nodes>0);
 if(!allowed()){box.append(node('p',t('दोनों प्रोजेक्ट की मंज़ूर हैश-जाँची कवरेज चाहिए; तुलना नहीं हुई।','Both projects need approved hash-verified coverage; no overlap check performed.')));return}
 const controls=node('div');controls.className='decision-compare-controls';
 const options=x=>Array.from({length:Math.ceil(cov.rows[x].stored_digest_project_nodes/20)},(_,i)=>[String(i*20),String(i+1)]);
 const af=node('div'),bf=node('div'),a=selectLabel(af,'overlap-a-page','पहला स्रोत पेज','First source page',options(p)),b=selectLabel(bf,'overlap-b-page','दूसरा स्रोत पेज','Second source page',options(q));a.value=b.value='0';controls.append(af,bf);
 const notice=node('p');notice.setAttribute('role','status');notice.setAttribute('aria-live','polite');const result=node('div');result.className='overlap-result';let read=0;
 const unknown=()=>t('साझा स्रोत जाँच असत्यापित या अनुपलब्ध; परिणाम अज्ञात।','Shared source check unavailable or unverified; overlap unknown.');
 function offsets(){const aa=Number(a.value),bb=Number(b.value);return options(p).some(([v])=>v===a.value)&&options(q).some(([v])=>v===b.value)?[aa,bb]:null}
 function invalidate(){if(!allowed())return;read++;result.replaceChildren();notice.textContent=t('चुने पेज अभी नहीं जाँचे।','Selected pages not yet compared.');go.disabled=false}
 const go=action(t('साझा स्रोत पेज जाँचें','Check shared source pages'),async()=>{
  if(!allowed()||go.disabled)return;const off=offsets();if(!off)return;const seq=++read,still=()=>allowed()&&seq===read&&Number(a.value)===off[0]&&Number(b.value)===off[1];result.replaceChildren();notice.textContent=t('स्रोत पहचान जाँच जारी…','Checking source identities…');go.disabled=true;
  try{
   const ds=await Promise.all([p,q].map((x,i)=>api({action:'read',operation:'project_evidence_browse',args:{project_id:x,offset:off[i]}})));
   if(!still())return;const left=overlapPage(ds[0],p,off[0],cov),right=overlapPage(ds[1],q,off[1],cov),joined=intersectOverlap(left,right);
   if(!joined){notice.textContent=unknown();return}
   notice.textContent=t('केवल चुने पेज की स्रोत पहचान जाँची गई।','Source identity checked for selected pages only.');
   const summary=node('div');summary.className='overlap-summary';
   function scopeText(x,m){return x+' · '+t('पेज','page')+' '+(m.offset/20+1)+' · '+m.verified+' '+t('हैश-जाँचे','hash-verified')+' · '+m.omitted+' '+t('सत्यापित नहीं/छोड़े','unverified/omitted')+' · '+t('कुल स्रोत उम्मीदवार','total source candidates')+' '+m.total+' · '+(m.more?t('और पेज हैं','more pages exist'):t('आगे पेज नहीं','no further page'))}
   summary.append(node('p',scopeText(p,left)),node('p',scopeText(q,right)),node('p',t('साझा अलग बातचीत: ','Shared distinct conversations: ')+joined.shared.length),node('p',t('समान हैश-जाँचे संदेश: ','Exact shared hash-verified messages: ')+joined.exactCount),
   node('p',t('केवल पहले दिखे पेज की बातचीत: ','Conversations only on first selected page: ')+joined.aOnly+' · '+t('केवल दूसरे दिखे पेज की बातचीत: ','Conversations only on second selected page: ')+joined.bOnly),
   node('p',t('इस पेज में मेल न मिलना पूरे प्रोजेक्ट में संबंध न होने का प्रमाण नहीं। कोई संबंध या आय स्वतः नहीं जोड़ी गई।','No match on these pages does not prove the projects are unrelated. No automatic relationship or revenue inference.')));
   result.append(summary);
   for(const x of joined.shared){
    const card=node('article');card.className='shared-source-conversation';card.append(node('h4',x.title||t('साझा बातचीत','Shared conversation')),node('p',t('पहले/दूसरे पेज के संदेश: ','Messages on first/second pages: ')+x.first+' / '+x.second+' · '+t('समान संदेश: ','Exact messages: ')+x.exact.length));
    for(const y of x.exact)card.append(node('p',t('समान स्रोत हैश: ','Exact source hash: ')+y.hash+' · '+p+' '+y.a+' · '+q+' '+y.b));
    result.append(card)
   }
  }catch{if(still())notice.textContent=unknown()}finally{if(still())go.disabled=false}
 });
 a.onchange=invalidate;b.onchange=invalidate;box.append(controls,go,notice,result);invalidate()
}
// Two-project evidence comparison: private, local, never a priority/novelty/revenue decision.
function comparisonPanel(root,home,g){
 const roster=topicRosterKey(),current=()=>active&&generation===g&&topicRosterKey()===roster&&['decisions','revenue_intelligence'].includes(home);
 const saved=comparisonViewStates.get(home);const choice={a:'',b:''};
 if(saved?.roster===roster&&revenueHas(saved.a))choice.a=saved.a;
 if(saved?.roster===roster&&revenueHas(saved.b)&&saved.b!==choice.a)choice.b=saved.b;
 const section=node('article');section.className='decision-comparison';section.append(node('h3',t('दो प्रोजेक्ट की निर्णय तुलना','Compare two projects for a decision')),node('p',t('दो अलग अधिकृत प्रोजेक्ट चुनें। दर्ज ऐतिहासिक स्थिति, अगला कदम और मंज़ूर स्रोत कवरेज साथ देखें। कोई रैंक, प्राथमिकता या लाइव निर्णय नहीं।','Choose two distinct authorized projects. Compare recorded historical status, next action and approved source coverage side by side. No ranking, priority or live decision.')));
 const controls=node('div');controls.className='decision-compare-controls';
 const options=[['',t('प्रोजेक्ट नहीं चुना','No project selected')],...revenueRoster.map(r=>[r.id,r.id+' · '+r.label])];
 const left=node('div'),right=node('div');const a=selectLabel(left,'compare-a','पहला प्रोजेक्ट','First project',options),b=selectLabel(right,'compare-b','दूसरा प्रोजेक्ट','Second project',options);controls.append(left,right);a.value=choice.a;b.value=choice.b;
 const notice=node('p');notice.setAttribute('role','status');notice.setAttribute('aria-live','polite');
 const results=node('div');results.className='decision-compare-grid';section.append(controls,notice,results);root.append(section);
 let revision=0;
 function remember(){if(current()&&revenueRoster.length)comparisonViewStates.set(home,{roster,a:choice.a,b:choice.b})}
 function draw(message=''){
  if(!current())return;const turn=++revision;results.replaceChildren();
  if(!revenueHas(choice.a)||!revenueHas(choice.b)||choice.a===choice.b){notice.textContent=message||t('तुलना के लिए दो अलग प्रोजेक्ट चुनें।','Select two distinct projects to compare.');return}
  const cov=coverageCache?.ids===roster?coverageCache:null;
  notice.textContent=message||t('दो अलग प्रोजेक्ट · केवल ऐतिहासिक रिकॉर्ड और स्रोत कवरेज।','Two distinct projects · historical records and source coverage only.');
  if(cov)results.append(node('p',t('मंज़ूर मैपिंग मैनिफेस्ट हैश: ','Approved mapping manifest hash: ')+cov.mappingManifest+' · '+t('इस सत्र की अलग कवरेज जाँच; वर्तमान स्थिति या तथ्य का सत्यापन नहीं।','Separate coverage check in this session; not current status or factual validation.')));
  else results.append(node('p',t('मंज़ूर प्रमाण कवरेज: अज्ञात। शून्य नहीं; अलग कवरेज जाँच नीचे उपलब्ध है।','Approved source coverage: unknown. Not zero; use the separate coverage check below.')));
  const pair=node('div');pair.className='decision-compare-pair';results.append(pair);
  for(const [slot,p] of [['a',choice.a],['b',choice.b]]){
   const r=revenueRoster.find(x=>x.id===p);if(!r)continue;
   const side=slot==='a'?t('पहला','First'):t('दूसरा','Second'),card=node('article');card.className='decision-compare-card';card.append(node('h4',side+' · '+r.id+' · '+r.label));
   for(const [k,hi,en] of [['cluster','दर्ज वर्ग','Recorded cluster'],['status','दर्ज ऐतिहासिक स्थिति','Recorded historical status'],['next_action','दर्ज ऐतिहासिक अगला कदम','Recorded historical next action'],['source_confidence','दर्ज स्रोत भरोसा','Recorded source confidence'],['governance_note','दर्ज शासन टिप्पणी','Recorded governance note']]){
    card.append(node('h4',t(hi,en)),node('p',r[k]||t('रिकॉर्ड में नहीं','Not recorded')))
   }
   const m=cov?.rows[p];evidenceBadge(r,m,card);
   if(m)historicalFields(card,m,[['hash_verified_conversations','हैश-जाँची अलग बातचीत','Hash-verified distinct conversations'],['reference_occurrences','स्रोत संदर्भ बार','Source-reference occurrences']]);
   card.append(node('p',t('वास्तविक वर्तमान स्थिति, अनुमोदन और मालिक की प्राथमिकता: अज्ञात।','Actual current status, approval and owner priority: unknown.')));
   if(home==='revenue_intelligence')card.append(node('p',t('वास्तविक खरीदार, अधिकार, पात्रता, लागत और निपटान अज्ञात। दोनों की अलग जाँच करें।','Actual payer, rights, eligibility, cost and settlement unknown. Review independently for each.')));
   const go=(op,extra={})=>{if(!current()||turn!==revision||choice[slot]!==p||!revenueHas(p)||!revenueHas(choice[slot==='a'?'b':'a']))return;const args={project_id:p,...extra};return run(op,args,0,revenueMarker(op,args,home))};
   card.append(action(side+' · '+t('मंज़ूर स्रोत खोलें','Open approved sources'),()=>go('project_evidence_browse',{offset:0})),action(side+' · '+t('प्रोजेक्ट संदर्भ खोलें','Open project context'),()=>go('context')),action(side+' · '+t('स्रोत संबंध खोलें','Open source graph'),()=>go('graph',{offset:0})));
   pair.append(card);
  }
  overlapComparison(results,{...choice},()=>current()&&turn===revision&&choice.a===a.value&&choice.b===b.value,cov);
  remember();
 }
 function change(slot,control,other){if(!current())return;const value=control.value;if(value&&!revenueHas(value)){choice[slot]='';control.value='';remember();draw(t('अधिकृत सूची से प्रोजेक्ट चुनें।','Choose a project from the authorized roster.'));return}if(value&&value===choice[other]){choice[slot]='';control.value='';remember();draw(t('एक ही प्रोजेक्ट दो बार नहीं चुन सकते।','The same project cannot be selected twice.'));return}choice[slot]=value;remember();draw()}
 a.onchange=()=>change('a',a,'b');b.onchange=()=>change('b',b,'a');
 section.append(action(t('तुलना साफ करें','Clear comparison'),()=>{if(!current())return;choice.a=choice.b='';a.value=b.value='';comparisonViewStates.delete(home);draw()}));
 draw();return draw;
}
function projectOverview(root,op,g,{onSelect=null,onCoverage=null,initialState='UNKNOWN'}={}){
 const current=()=>active&&generation===g;
 const section=node('article');section.append(node('h3',t('दर्ज प्रोजेक्ट और उनके प्रमाण','Recorded projects and their evidence')),node('p',t('सिर्फ अधिकृत रोस्टर से। नाम/वर्ग का शब्द मेल विषय का संकेत है, मंज़ूर प्रोजेक्ट असाइनमेंट नहीं।','Authorized roster only. A name/cluster word match is a topic hint, not an approved project assignment.')));
 const status=node('p');status.setAttribute('role','status');section.append(status);
 const controls=node('div');controls.className='topic-filters';const queryField=node('div'),clusterField=node('div'),matchField=node('div');controls.append(queryField,clusterField,matchField);
 const q=inputLabel(queryField,'topic-project-filter','प्रोजेक्ट नाम / वर्ग / दर्ज स्थिति','Project name / cluster / recorded status');
 const clusters=[...new Set(revenueRoster.map(r=>r.cluster).filter(Boolean))].sort();
 const cluster=selectLabel(clusterField,'topic-cluster','दर्ज वर्ग','Recorded cluster',[['',t('सभी वर्ग','All clusters')],...clusters.map(x=>[x,x])]);
 const match=selectLabel(matchField,'topic-match','विषय संकेत','Topic hints',[['all',t('सभी दर्ज प्रोजेक्ट','All recorded projects')],['label',t('नाम/वर्ग में शब्द मेल','Name/cluster word match')],['covered',t('हैश-जाँचे प्रमाण वाले','Hash-verified sources')],['unlinked',t('इस जाँच में मंज़ूर मैपिंग नहीं','No approved mapping in this check')],['unknown',t('कवरेज अज्ञात','Coverage unknown')]]);
 const saved=topicView(op,clusters);q.value=saved.query;cluster.value=saved.cluster;match.value=saved.match;
 const results=node('div');results.className='portfolio-cards';const pager=node('div');pager.className='graph-actions';section.append(controls,results,pager);root.append(section);
 let lastState=initialState,page=saved.page,revision=0;const pageSize=10;
 function openProject(op2,r,turn,extra={}){if(!current()||turn!==revision||!revenueHas(r.id))return;const a={project_id:r.id,...extra};if(onSelect)onSelect(r);return run(op2,a,0,revenueMarker(op2,a,op))}
 function draw(){
  if(!current())return;const turn=++revision;
  if(!safeTopicQuery(q.value))q.value='';if(cluster.value&&!clusters.includes(cluster.value))cluster.value='';if(!topicModes.includes(match.value))match.value='all';
  results.replaceChildren();pager.replaceChildren();const query=q.value.trim().toLocaleLowerCase();const all=revenueRoster.filter(r=>(!cluster.value||r.cluster===cluster.value)&&(!query||[r.label,r.cluster,r.status].some(x=>x.toLocaleLowerCase().includes(query))));
  const rows=all.filter(r=>{const m=coverageCache?.rows[r.id];return match.value==='all'||match.value==='label'&&labelMatch(r,op)||match.value==='covered'&&m?.hash_verified_project_nodes>0||match.value==='unlinked'&&m?.approved_mapping_pairs===0||match.value==='unknown'&&!m});
  page=Math.min(page,Math.max(0,Math.ceil(rows.length/pageSize)-1));if(topicHomeAllowed(op)&&revenueRoster.length)topicViewStates.set(op,{roster:topicRosterKey(),query:q.value,cluster:cluster.value,match:match.value,page});const shown=rows.slice(page*pageSize,(page+1)*pageSize);
  status.textContent=(coverageCache?t('इस सत्र की पिछली अलग कवरेज जाँच उपलब्ध।','Last separate coverage check in this session available.'):lastState==='UNBOUND'?t('कवरेज अलग से नहीं जुड़ा; अज्ञात।','Coverage not separately connected; unknown.'):t('कवरेज अभी सत्यापित नहीं।','Coverage not yet verified.'))+' · '+rows.length+' / '+revenueRoster.length+' '+t('दर्ज प्रोजेक्ट','recorded projects')+(shown.length?' · '+t('दिख रहे कार्ड: ','Visible cards: ')+(page*pageSize+1)+'–'+(page*pageSize+shown.length):'');
  for(const r of shown){const m=coverageCache?.rows[r.id],card=node('article');card.className='showcase-card';card.append(showcaseVisual(r,m),node('h3',r.id+' · '+r.label));historicalFields(card,r,[['cluster','दर्ज वर्ग','Recorded cluster'],['status','दर्ज ऐतिहासिक स्थिति','Recorded historical status'],['next_action','दर्ज ऐतिहासिक अगला कदम','Recorded historical next action'],['source_confidence','दर्ज स्रोत भरोसा','Recorded source confidence']]);
   card.append(node('p',t('मूल रिकॉर्ड की भाषा; AI सारांश या अनुवाद नहीं। वर्तमान स्थिति अज्ञात।','Original recorded language; not an AI summary or translation. Current status unknown.')));if(labelMatch(r,op))card.append(node('p',t('नाम/वर्ग में विषय शब्द मिला; सिर्फ संकेत।','Topic word matched in name/cluster; hint only.')));
   evidenceBadge(r,m,card);
   if(op==='decisions')card.append(node('p',t('निर्णय की वर्तमान स्थिति अज्ञात। अगला कदम: पुराने स्रोत/समीक्षा उम्मीदवार और वर्तमान मंज़ूरी अलग से जाँचें।','Current decision state unknown. Next: inspect historical source/review candidate; separately verify current approval.')));
   if(op==='revenue_intelligence')card.append(node('p',t('खरीदार/भुगतानकर्ता, अधिकार, कमाई का मॉडल और मिला भुगतान: स्वतंत्र रूप से सत्यापित नहीं। अगला कदम: मंज़ूर स्रोत पढ़कर माँग/अधिकार/पात्रता/भुगतान प्रमाण जाँचें।','Payer, rights, monetization and settled payment: not independently verified. Next: read approved source and check demand, rights, eligibility and payout evidence.')));
   if(!m?.approved_mapping_pairs&&m)card.append(node('p',t('जरूरत हो तो स्पष्ट आर्काइव उम्मीदवार खोज करें; स्वतः जोड़ नहीं।','If needed, explicitly search archive candidates; no automatic linking.')));
   card.append(action(t('प्रोजेक्ट संदर्भ','Project context'),()=>openProject('context',r,turn)),action(t('मंज़ूर स्रोत देखें','Open approved sources'),()=>openProject('project_evidence_browse',r,turn,{offset:0})),action(t('मंज़ूर बातचीत सूचकांक','Approved conversation index'),()=>{if(current()&&turn===revision&&revenueHas(r.id)){const a={project_id:r.id};return run('approved_conversation_index',a,0,{homeBack:revenueMarker('project_evidence_browse',{...a,offset:0},op)})}}),action(t('मंज़ूर स्रोत समयरेखा','Approved source timeline'),()=>{if(current()&&turn===revision&&revenueHas(r.id)){const a={project_id:r.id,offset:0,order:'conversation_updated_desc'};return run('project_evidence_browse',a,0,{homeBack:revenueMarker('project_evidence_browse',a,op)})}}),action(t('स्रोत संबंध ग्राफ','Source relationship graph'),()=>openProject('graph',r,turn,{offset:0})),action(t('टाइप्ड ज्ञान संबंध','Typed knowledge relationships'),()=>{if(current()&&turn===revision&&revenueHas(r.id))return run('typed_graph',{project_id:r.id,offset:0})}));
   if(op==='decisions')card.append(action(t('ऐतिहासिक निर्णय समीक्षा','Historical decision review'),()=>openProject('decisions',r,turn)));
   if(onSelect)card.append(action(t('इस प्रोजेक्ट को प्रमाण मानचित्र में चुनें','Select this project in evidence map'),()=>{if(current()&&turn===revision&&revenueHas(r.id))onSelect(r)}));
   results.append(card)
  }
  if(!rows.length)results.append(node('p',t('इस फिल्टर में कोई दर्ज प्रोजेक्ट नहीं; इसका मतलब कोई शोध या डेटा नहीं होना नहीं है।','No recorded projects in this filter; does not prove absence of research or data.')));
  if(page>0)pager.append(action(t('पिछले प्रोजेक्ट कार्ड','Previous project cards'),()=>{if(current()){page--;draw()}}));
  if((page+1)*pageSize<rows.length)pager.append(action(t('अगले प्रोजेक्ट कार्ड','Next project cards'),()=>{if(current()){page++;draw()}}));
 }
 const restart=()=>{if(current()){page=0;draw()}};q.oninput=restart;cluster.onchange=restart;match.onchange=restart;draw();
 const refresh=action(t('मंज़ूर कवरेज अभी जाँचें','Check approved coverage now'),async()=>{if(!current()||!revenueRoster.length)return;refresh.disabled=true;try{const d=await api({action:'read',operation:'source_coverage',args:{}});if(!current())return;lastState=rememberCoverage(d)}catch{if(!current())return;clearQualificationRefs();coverageCache=null;lastState='UNKNOWN'}finally{if(current()){refresh.disabled=false;draw();if(onCoverage)onCoverage()}}});
 refresh.disabled=revenueRoster.length===0;section.append(refresh,action(t('सभी बातचीत का अलग इंडेक्स','Separate all-conversation index'),()=>{if(current())run('conversations',{offset:0})}));
}
async function domainHome(op,g){
 $('panel-state').textContent=t('प्रोजेक्ट प्रमाण · केवल पढ़ें','Project evidence · read only');
 let state='UNKNOWN',data=null,cov=null;
 try{data=await api({action:'read',operation:'projects',args:{}})}catch{}
 if(!active||generation!==g)return;
 if(!data||!revenueRememberRows(data.items)){revenueRoster=[];coverageCache=null;portfolioViewState=null;topicViewStates.clear();comparisonViewStates.clear();revenueState=null}
 if(revenueRoster.length)try{cov=await api({action:'read',operation:'source_coverage',args:{}})}catch{}
 if(!active||generation!==g)return;
 state=rememberCoverage(cov);
 $('authority').textContent=t('दर्ज ऐतिहासिक प्रोजेक्ट और अलग मंज़ूर स्रोत जाँच। स्वतः विषय असाइनमेंट, तथ्य या वर्तमान परिणाम नहीं।','Historical project records and separate approved-source check. No automatic subject assignment, factual validation or current outcome.');
 if(op==='decisions')$('out').append(action(t('ऐतिहासिक स्रोत संबंध समीक्षा','Historical source association review'),()=>run('source_associations',{})));if(op==='hybrid')$('out').append(node('p',t('रूटिंग निर्णय नहीं लिया गया। वर्ग/नाम और मंज़ूर स्रोत देखें; ज़रूरत पर अलग खोज करें।','No routing decision is made. Inspect recorded clusters/names and approved sources; search separately if needed.')));
 const compareRefresh=op==='decisions'?comparisonPanel($('out'),op,g):null;
 projectOverview($('out'),op,g,{initialState:state,onCoverage:compareRefresh});
 if(op!=='decisions'){const box=node('article'),q=inputLabel(box,'topic-literal-query','आर्काइव में वैकल्पिक शब्द खोज','Optional archive literal search');box.append(node('p',t('यह खोज सीधे आर्काइव में है; उम्मीदवार, प्रोजेक्ट असाइनमेंट नहीं।','Direct archive search; candidates, not project assignments.')),action(t('स्पष्ट शब्द खोज चलाएँ','Run explicit literal search'),()=>{if(active&&generation===g&&sourceId(q.value.trim())){const a={q:q.value.trim()};return run(op,a,0,revenueMarker(op,a,op))}}));$('out').append(box)}
 $('status').textContent='';
}
function revenuePanel(g){
 if(!revenueState)revenueState={project:'',query:'',engine:'',filter:'all',assessments:new Map()};
 const s=revenueState;if(!revenueHas(s.project))s.project='';
 const current=()=>active&&generation===g&&revenueState===s;let updateSelected=()=>{};
 $('authority').textContent=t('केवल अनुसंधान और निजी स्रोत पठन। आय, भुगतान, तकनीकी सफलता या मौजूदा प्रोजेक्ट से स्वतः संबंध स्थापित नहीं।','Research and private source reading only. No established revenue, payout, technical success or automatic project association.');
 const evidence=node('article');evidence.append(node('h3',t('1. प्रमाण मानचित्र','1. Evidence map')),node('p',t('वर्तमान अधिकृत प्रोजेक्ट सूची से खुद चुनें। स्रोत खोज या संदर्भ अलग से खोलें; नए ऑफलाइन शोध इस ऐप से जुड़े मानना गलत है।','Choose from the current authorized project roster. Open source search or context explicitly; newer offline research is not established as connected to this app.')));
 const project=selectLabel(evidence,'revenue-project','प्रोजेक्ट चुनें','Choose project',[['',t('प्रोजेक्ट नहीं चुना','No project selected')],...revenueRoster.map(r=>[r.id,r.id+' · '+r.label])]);project.value=s.project;
 const query=inputLabel(evidence,'revenue-query','शब्द/विषय','Literal research topic');query.value=s.query;
 const notice=node('p');notice.setAttribute('role','status');evidence.append(notice);
 function pick(){if(!current())return false;if(!revenueHas(project.value)){notice.textContent=t('अधिकृत सूची से प्रोजेक्ट चुनें।','Choose a project from the authorized roster.');return false}s.project=project.value;return true}
 project.onchange=()=>{if(current()){s.project=revenueHas(project.value)?project.value:'';updateSelected()}};query.oninput=()=>{if(current())s.query=query.value.slice(0,200)};
 function getQuery(){const q=query.value.trim();if(!sourceId(q)){notice.textContent=t('पहले वैध शब्द या विषय लिखें।','Enter a valid literal topic first.');return null}s.query=q;return q}
 function open(op){if(!current())return;if(op!=='search'&&!pick())return;const q=op==='search'||op==='project_evidence_search'?getQuery():null;if((op==='search'||op==='project_evidence_search')&&!q)return;const a=op==='search'?{q}:op==='context'?{project_id:s.project}:op==='project_evidence_browse'?{project_id:s.project,offset:0}:{project_id:s.project,q,offset:0};return run(op,a,0,revenueMarker(op,a))}
 evidence.append(action(t('मंज़ूर प्रमाण खोजें','Search approved evidence'),()=>open('project_evidence_search')),action(t('मंज़ूर प्रमाण सूची','Browse approved evidence'),()=>open('project_evidence_browse')),action(t('प्रोजेक्ट संदर्भ खोलें','Open project context'),()=>open('context')),node('p',t('वैकल्पिक पूरे आर्काइव में शब्द खोज; परिणाम उम्मीदवार हैं, प्रोजेक्ट असाइनमेंट नहीं।','Optional archive-wide literal search: candidate results, not project assignments.')),action(t('पूरे आर्काइव में उम्मीदवार खोजें','Search archive candidates'),()=>open('search')));$('out').append(evidence);
 const qualify=node('article');$('out').append(qualify);
 const compareRefresh=comparisonPanel($('out'),'revenue_intelligence',g);
 projectOverview($('out'),'revenue_intelligence',g,{onSelect:r=>{if(current()){s.project=r.id;project.value=r.id;notice.textContent=t('प्रोजेक्ट चुना; अगला स्रोत स्वयं खोलें।','Project selected; open a source explicitly.');updateSelected()}},onCoverage:()=>{updateSelected();compareRefresh()}});
 const matrix=node('article');matrix.append(node('h3',t('3. रेवेन्यू मॉडल मैट्रिक्स','3. Revenue engine matrix')),node('p',t('छह सामान्य डिज़ाइन श्रेणियाँ; इन्हें ऐतिहासिक निजी प्रोजेक्ट या चालू कमाई न मानें।','Six generic design categories; not historical private project assignments or active earnings.')));
 const filter=selectLabel(matrix,'revenue-engine-filter','श्रेणी फिल्टर','Category filter',[['all',t('सभी मॉडल','All designs')],['nontrading',t('गैर-ट्रेडिंग मॉडल','Non-trading designs')],['scaling',t('केवल स्केलिंग ढाँचा','Scaling only')]]);filter.value=s.filter;const list=node('div');list.className='portfolio-cards';matrix.append(list);
 function draw(){list.replaceChildren();for(const [id,lane,hi,en,descHi,descEn,term] of revenueEngines){if(s.filter!=='all'&&lane!==s.filter)continue;const card=node('article'),detail=node('details');detail.open=s.engine===id;detail.ontoggle=()=>{if(current()&&detail.open)s.engine=id};detail.append(node('summary',t(hi,en)),node('p',t(descHi,descEn)),node('p',t('डिज़ाइन: सामान्य प्रस्ताव','Design: generic concept')),node('p',t('वास्तविक स्रोत दावा: समीक्षा नहीं','Actual source claim: not assessed')),node('p',t('तकनीकी प्रमाण: अज्ञात','Technical evidence: unknown')),node('p',t('बाहरी रूप से निपटी आय: अज्ञात','Externally settled revenue: unknown')));
 detail.append(action(t('इस मॉडल का विषय भरें','Use this model topic'),()=>{if(!current())return;s.engine=id;s.query=term;query.value=term;query.focus()}),action(t('चुने प्रोजेक्ट में प्रमाण खोजें','Search evidence in selected project'),()=>{if(!current())return;s.engine=id;s.query=term;query.value=term;return open('project_evidence_search')}));card.append(detail);list.append(card)}}
 filter.onchange=()=>{if(!current()||!['all','nontrading','scaling'].includes(filter.value))return;s.filter=filter.value;draw()};draw();
 matrix.append(node('h4',t('क्रिप्टो ट्रेडिंग: अलग शोध दायरा','Crypto trading: separate research scope')),node('p',t('मार्केट-ट्रेड रणनीति और निवेश को गैर-ट्रेडिंग क्रिप्टो पुरस्कार/बाउंटी/कार्य के साथ न मिलाएँ। यह पैनल कोई ट्रेड, वॉलेट, भुगतान या ऑर्डर नहीं करता।','Do not combine market-trading or investment strategies with non-trading crypto rewards, bounties or tasks. This panel performs no trade, wallet, payment or order.')));$('out').append(matrix);
 let triageRevision=0;
 const options=[['UNKNOWN',t('अज्ञात','Unknown')],['REVIEW',t('प्रमाण जाँचना है','Evidence to review')],['SELF_CHECKED',t('स्वयं जाँचा (स्वतंत्र सत्यापन नहीं)','Self-checked (not independently verified)')],['BLOCKED',t('बाधा मिली','Blocked')]];
 function renderTriage(){
  if(!current())return;
  const rev=++triageRevision;qualify.replaceChildren();qualify.append(node('h3',t('2. चुने प्रोजेक्ट की अवसर जाँच','2. Selected project opportunity triage')),node('p',t('हर प्रोजेक्ट का अपना इस सत्र का मूल्यांकन है। इसे निजी स्रोत, मंज़ूरी या सत्यापित उपलब्धि न मानें।','Each project has a separate session-only assessment. It is not a private source record, approval or independently verified result.')));
  const p=s.project,r=revenueRoster.find(x=>x.id===p);
  if(!r||!revenueHas(p)){qualify.append(node('p',t('पहले अधिकृत प्रोजेक्ट चुनें। कोई प्रोजेक्ट चुना नहीं; सभी जाँच अज्ञात।','Choose an authorized project first. No project selected; all checks unknown.')));return}
  let a=s.assessments.get(p);if(!a){if(s.assessments.size>=35)return;a=newQualification();s.assessments.set(p,a)}
  const valid=()=>current()&&rev===triageRevision&&s.project===p&&revenueHas(p)&&s.assessments.get(p)===a;
  const info=node('div');info.className='revenue-triage-summary';info.append(node('h4',r.id+' · '+r.label));historicalFields(info,r,[['cluster','दर्ज वर्ग','Recorded cluster'],['status','दर्ज ऐतिहासिक स्थिति','Recorded historical status'],['next_action','दर्ज ऐतिहासिक अगला कदम','Recorded historical next action']]);evidenceBadge(r,coverageCache?.rows[p],info);
  info.append(node('p',t('आय का स्वतंत्र प्रमाण: इस मॉड्यूल में स्थापित नहीं। भुगतानकर्ता, अधिकार और वास्तविक निपटान अज्ञात हैं; इसका मतलब शून्य आय नहीं।','Independent revenue proof: not established in this module. Payer, rights and actual settlement are unknown; this does not mean zero revenue.')));
  info.append(action(t('चुने प्रोजेक्ट के मंज़ूर प्रमाण खोलें','Open selected project approved evidence'),()=>{if(valid())return open('project_evidence_browse')}),action(t('मंज़ूर बातचीत सूचकांक','Approved conversation index'),()=>{if(valid()){const a={project_id:p};return run('approved_conversation_index',a,0,{homeBack:revenueMarker('project_evidence_browse',{...a,offset:0},'revenue_intelligence')})}}),action(t('मंज़ूर स्रोत समयरेखा','Approved source timeline'),()=>{if(valid()){const a={project_id:p,offset:0,order:'conversation_updated_desc'};return run('project_evidence_browse',a,0,{homeBack:revenueMarker('project_evidence_browse',a,'revenue_intelligence')})}}),action(t('चुने प्रोजेक्ट का संदर्भ खोलें','Open selected project context'),()=>{if(valid())return open('context')}));qualify.append(info);
  const checkSummary=node('p');checkSummary.setAttribute('role','status');const next=node('p');next.setAttribute('aria-live','polite');
  const qualFilter=selectLabel(qualify,'revenue-check-filter','जाँच फिल्टर','Qualification filter',[['ALL',t('सभी बिंदु','All criteria')],['UNKNOWN',t('अज्ञात','Unknown')],['REVIEW',t('समीक्षा बाकी','Needs review')],['BLOCKED',t('बाधित','Blocked')],['SELF_CHECKED',t('स्वयं जाँचे','Self-checked')]]);qualFilter.value=a.filter;const fields=node('div');fields.className='topic-filters revenue-validation-fields';qualify.append(fields,checkSummary,next);
  function updateChecks(){if(!valid())return;const values=Object.values(a.checks);checkSummary.textContent=t('इस प्रोजेक्ट में आपके चेक: ','Your checks for this project: ')+values.filter(v=>v==='UNKNOWN').length+' '+t('अज्ञात','unknown')+' · '+values.filter(v=>v==='REVIEW').length+' '+t('समीक्षा','review')+' · '+values.filter(v=>v==='SELF_CHECKED').length+' '+t('स्वयं जाँचे','self-checked')+' · '+values.filter(v=>v==='BLOCKED').length+' '+t('बाधित','blocked')+' · '+t('बाहरी निपटान: अज्ञात।','External settlement: unknown.');
   const blocked=qualification.find(([k])=>a.checks[k]==='BLOCKED'),pending=qualification.find(([k])=>a.checks[k]!=='SELF_CHECKED'),gate=blocked||pending;
   next.textContent=gate?(blocked?t('पहले रुकें और बाधा जाँचें: ','Stop and review this blocker first: '):t('अगली जाँच: ','Next validation: '))+t(gate[1],gate[2])+' · '+t(gate[3],gate[4]):t('आपके सभी चेक स्वयं जाँचे हैं। स्वतंत्र प्रमाण और वास्तविक निपटान अभी स्थापित नहीं; इसे तैयार या मंज़ूर न मानें।','All checks are self-assessed. Independent proof and actual settlement are not established; not a ready or approved opportunity.')
  }
  let drawRevision=0;
  function drawChecks(){if(!valid())return;const draw=++drawRevision;fields.replaceChildren();for(const [k,hi,en,hiNext,enNext] of qualification){if(a.filter!=='ALL'&&a.checks[k]!==a.filter)continue;const field=node('div'),el=selectLabel(field,'revenue-check-'+k,hi,en,options);el.value=a.checks[k];field.append(node('small',t(hiNext,enNext)));fields.append(field);el.onchange=()=>{if(valid()&&draw===drawRevision&&qualificationStates.includes(el.value)){a.checks[k]=el.value;updateChecks();if(a.filter!=='ALL')drawChecks()}};
   const ref=a.refs.get(k),reference=node('div');reference.className='revenue-review-reference';
   if(qualificationRef(ref,p,k)){
    reference.append(node('p',t('इस सत्र का समीक्षा संदर्भ · स्रोत हैश: ','Session review reference · source hash: ')+ref.body_sha256),node('small',t('स्रोत की पहचान मात्र; इस जाँच का तथ्य/अधिकार/मांग/आय सत्यापित नहीं।','Source identity only; this criterion, rights, demand or revenue are not validated.')));
    const currentRef=()=>valid()&&draw===drawRevision&&a.refs.get(k)===ref&&qualificationRef(ref,p,k);
    reference.append(action(t('संदर्भ खोलें','Open review reference'),()=>{if(!currentRef())return;return run('project_evidence',{project_id:p,conversation_id:ref.conversation_id,node_id:ref.node_id},0,{revenueSourceReturn:true,home:'revenue_intelligence',entryOp:'project_evidence_browse',listArgs:{project_id:p,offset:0},project_id:p,conversation_id:ref.conversation_id,node_id:ref.node_id,expectedSourceHash:ref.body_sha256,expectedMappingManifest:ref.mappingManifest})}),action(t('संदर्भ हटाएँ','Remove review reference'),()=>{if(currentRef()){a.refs.delete(k);drawChecks()}}));
   }else{a.refs.delete(k);reference.append(node('small',t('समीक्षा संदर्भ नहीं चुना। मंज़ूर स्रोत सूची में इसे चुन सकते हैं।','No review reference selected. Choose one from the approved source list.')))}
   field.append(reference);
  }if(!fields.children.length)fields.append(node('p',t('इस फिल्टर में कोई बिंदु नहीं।','No criteria in this filter.')))}
  qualFilter.onchange=()=>{if(valid()&&['ALL',...qualificationStates].includes(qualFilter.value)){a.filter=qualFilter.value;drawChecks()}};drawChecks();updateChecks();
  qualify.append(action(t('इस प्रोजेक्ट की अपनी जाँच रीसेट करें','Reset my checks'),()=>{if(!valid())return;s.assessments.set(p,newQualification());renderTriage()}),node('p',t('दावा, टेक्निकल डेमो, लाभ अनुमान और वास्तव में मिला भुगतान अलग प्रमाण हैं। कोई निष्पादन, ऑटो-स्केलिंग, संपर्क या धन हस्तांतरण नहीं।','A claim, technical demo, profit estimate and actually settled payment require different evidence. No execution, auto-scaling, outreach or funds transfer.')));
 }
 updateSelected=renderTriage;renderTriage();

}
function revenueSources(d,op,args,b){
 const fail=()=>{if(b?.home==='revenue_intelligence')clearQualificationRefs();$('out').append(node('p',t('चुने प्रोजेक्ट का प्रमाण उत्तर सत्यापित नहीं।','Selected project evidence response not verified.')));revenueBack(op,args,b)};
 if(!revenueReturn(op,args,b)||!d||d.execution_authorized!==false)return fail();
 if(d.status==='PROJECT_EVIDENCE_NOT_BOUND'){if(b.home==='revenue_intelligence')clearQualificationRefs();$('out').append(node('p',t('मंज़ूर स्रोत अलग से नहीं जुड़े; अज्ञात।','Approved source evidence not connected; unknown.')));revenueBack(op,args,b);return}
 const rows=scopedNodes(d,args.project_id);
 if(d.project_id!==args.project_id||!sourceHash(d.mapping_manifest_sha256)||!['APPROVED_HISTORICAL_MATCHES','NO_APPROVED_MATCH'].includes(d.status)||!Array.isArray(d.evidence)||d.evidence.length>20||rows.length!==d.evidence.length||d.offset!==args.offset||d.limit!==20||d.page_verified_nodes!==rows.length||typeof d.has_more!=='boolean'||(d.status==='NO_APPROVED_MATCH')!==(rows.length===0)||rows.some(r=>!sourceHash(r.body_sha256)||!sourceId(r.conversation_id)||!sourceId(r.node_id)||r.author_role!=='user'||typeof r.title!=='string'||r.title.length>480||Object.hasOwn(r,'body_text')))return fail();
 $('out').append(node('p',t('चुना मंज़ूर प्रोजेक्ट स्रोत; ऐतिहासिक दावा, कमाई या निपटान का प्रमाण नहीं।','Selected approved project source; historical claim, not revenue or settlement proof.')));
 // Linking is a local owner choice, never a classification of the source's meaning.
 const g=generation,s=revenueState,p=args.project_id,cov=coverageCache;
 if(b.home==='revenue_intelligence'&&cov&&cov.mappingManifest!==d.mapping_manifest_sha256){clearQualificationRefs();coverageCache=null}
 const a=s?.assessments.get(p),linkScope=()=>active&&generation===g&&revenueState===s&&s?.project===p&&revenueHas(p)&&s.assessments.get(p)===a&&!!a&&coverageCache===cov&&cov?.ids===topicRosterKey()&&cov.rows[p]?.approved_mapping_pairs>0&&cov.rows[p]?.hash_verified_project_nodes>0&&cov.mappingManifest===d.mapping_manifest_sha256;
 let criterion=null,linkNotice=null;
 if(b.home==='revenue_intelligence'&&s?.project===p&&rows.length){
  if(linkScope()){
   const controls=node('article');controls.className='revenue-reference-picker';controls.append(node('h3',t('किस जाँच में स्रोत पढ़ना है?','Choose criterion for source review')),node('p',t('प्रति जाँच एक समीक्षा संदर्भ चुनें या बदलें; केवल इस सत्र में। ऐतिहासिक स्रोत की पहचान है, जाँच पास नहीं।','Choose or replace one review reference per criterion; session only. Historical source identity, not a passed check.')));
   criterion=selectLabel(controls,'revenue-source-criterion','जाँच का बिंदु','Review criterion',[['',t('जाँच नहीं चुनी','No criterion selected')],...qualification.map(([k,hi,en])=>[k,t(hi,en)])]);linkNotice=node('p');linkNotice.setAttribute('role','status');controls.append(linkNotice);$('out').append(controls)
  }else $('out').append(node('p',t('समीक्षा संदर्भ जोड़ने से पहले रेवेन्यू पैनल पर मंज़ूर कवरेज जाँचें।','Check approved coverage on the Revenue panel before linking a review reference.')))
 }
 for(const r of rows){const card=node('article');card.append(node('h3',r.title),node('p',t('स्रोत हैश मिला, तथ्य/भुगतान अलग से सत्यापित होना है।','Source hash matched; facts/payment require separate verification.')));historicalFields(card,r,[['body_sha256','संदेश हैश','Body hash'],['decision_status','मैपिंग प्रकार','Mapping type']]);card.append(action(t('मूल प्रमाण देखें','Open evidence'),()=>run('project_evidence',{project_id:args.project_id,conversation_id:r.conversation_id,node_id:r.node_id},0,{revenueSourceReturn:true,home:b.home,entryOp:op,listArgs:{...args},project_id:args.project_id,conversation_id:r.conversation_id,node_id:r.node_id,expectedSourceHash:r.body_sha256})));
  if(criterion)card.append(action(t('चुनी जाँच का समीक्षा संदर्भ रखें/बदलें','Use or replace review reference'),()=>{if(!linkScope())return;const k=criterion.value;if(!qualificationKey(k)){linkNotice.textContent=t('पहले जाँच का बिंदु चुनें।','Choose a review criterion first.');return}
   const ref=Object.freeze({project_id:p,conversation_id:r.conversation_id,node_id:r.node_id,body_sha256:r.body_sha256,mappingManifest:d.mapping_manifest_sha256});if(!qualificationRef(ref,p,k))return;a.refs.set(k,ref);linkNotice.textContent=t('समीक्षा संदर्भ रखा। जाँच की स्थिति नहीं बदली।','Review reference kept. Check status unchanged.')}));
  $('out').append(card)}
 if(!rows.length)$('out').append(node('p',t('इस पेज में मंज़ूर सत्यापित प्रमाण नहीं मिला।','No approved verified evidence in this page.')));
 if(d.offset>0)$('out').append(action(t('पिछला','Previous'),()=>run(op,{...args,offset:Math.max(0,args.offset-20)},0,b)));
 if(d.has_more&&args.offset+20<=100000)$('out').append(action(t('अगला','Next'),()=>run(op,{...args,offset:args.offset+20},0,b)));
 revenueBack(op,args,b)
}
function describe(data,sourceContext=null,archive=null){$('out').replaceChildren();$('authority').textContent=data.authority||'';let items=data.items||data.evidence||(data.body_text!==undefined?[data]:[]);if(!items.length){$('out').append(node('p',data.status||t('इस जाँच में कोई रिकॉर्ड नहीं मिला।','No records in this response.')));return}for(const row of items){let a=node('article');a.append(node('h3',row.name||row.title||row.project_id||t('रिकॉर्ड','Record')));for(const key of ['project_id','cluster','status','next_action','governance_note','source_confidence','author_role','decision_status','ref_occurrences','body_sha256','decision_sha256','occurrence_sha256','source_pack_sha256','source_shard_sha256','excerpt','body_text'])if(row[key]!=null&&row[key]!==''){const l=node('p');if(['body_sha256','decision_sha256','occurrence_sha256','source_pack_sha256','source_shard_sha256','decision_status','ref_occurrences','author_role'].includes(key))l.append(node('strong',key.replaceAll('_',' ')+': '));l.append(document.createTextNode(String(row[key])));a.append(l)}if(row.hash_verified===true)a.append(node('p',t('स्रोत हैश मिला।','Stored source hash matched.')));if(row.truncated&&row.body_unit!=='UNICODE_CODEPOINT')a.append(node('p',t('सीमित अंश दिखाया गया।','Limited excerpt shown.')));if(row.project_id&&row.scope!=='approved_project'){let b=node('button',t('संदर्भ खोलें','Open context'));b.onclick=()=>{$('project').value=row.project_id;run('context',{project_id:row.project_id})};a.append(b);sourceNav(a,row.project_id)}if(sourceId(row.conversation_id)&&(!row.node_id||archive&&literalOps.has(archive.op))){const a2={conversation_id:row.conversation_id};let b=node('button',t('बातचीत खोलें','Open conversation'));b.onclick=()=>run('conversation',a2,0,archiveLink('conversation',a2,archive));a.append(b)}if(row.body_text!==undefined&&row.scope==='approved_project'&&row.project_id&&!sourceContext?.originBack)a.append(action(t('स्रोत सूची पर लौटें','Back to approved sources'),()=>run('project_evidence_browse',{project_id:row.project_id,offset:0})));if(row.conversation_id)conversationMetadata(a,row.conversation_id,sourceContext,archive);if(sourceId(row.conversation_id)&&sourceId(row.node_id)&&row.body_text===undefined&&(!archive||sourceHash(row.body_sha256))){const a2={conversation_id:row.conversation_id,node_id:row.node_id};let b=node('button',t('मूल प्रमाण देखें','Open evidence'));b.onclick=()=>row.scope==='approved_project'?run('project_evidence',{project_id:row.project_id,...a2}):run('evidence',a2,0,archiveLink('evidence',a2,archive,row.body_sha256));a.append(b)}$('out').append(a)}}
// The control index is a pinned owner-reviewed snapshot, not an execution system.
function controlSafeLink(l,m){
 if(!l||l.audience==='UNKNOWN'||!l.verified_date||typeof l.url!=='string'||!/^[!-~]{1,700}$/.test(l.url)||/[?#%\\@]/.test(l.url)||!l.url.startsWith('https://'))return null;
 try{const u=new URL(l.url),h=u.hostname,p=u.pathname;if(l.url.slice(8).split('/')[0]!==h||u.origin!=='https://'+h||u.username||u.password||u.port||l.url.split('/').some(x=>x==='.'||x==='..')||p.includes('//'))return null;
  if(h==='drive.google.com'&&/^\/(?:file\/d\/[A-Za-z0-9_-]{10,160}\/view|drive\/folders\/[A-Za-z0-9_-]{10,160})$/.test(p))return u;
  if(h==='docs.google.com'&&/^\/(?:document|spreadsheets|presentation)\/d\/[A-Za-z0-9_-]{10,160}\/(?:edit|view)$/.test(p))return u;
  if(h==='github.com'&&p.split('/')[1]?.toLowerCase()===m.github_owner.toLowerCase()&&/^\/[A-Za-z0-9-]{1,39}\/[A-Za-z0-9_.-]{1,100}(?:\/(?:pull\/[1-9][0-9]{0,19}|issues\/[1-9][0-9]{0,19}|commit\/[0-9a-f]{40}|actions\/runs\/[1-9][0-9]{0,19}))?\/?$/.test(p))return u;
  if(!m.allowed_hosts.includes(h))return null;
  if(h===m.github_owner.toLowerCase()+'.github.io'&&/^\/(?:[A-Za-z0-9._-]{1,100}\/){0,6}(?:[A-Za-z0-9._-]{1,100})?$/.test(p))return u;
  if(/\.(chatgpt\.site|onrender\.com|vercel\.app)$/.test(h)&&p==='/')return u;
 }catch{}return null
}
function controlCenterPanel(d,g){
 const out=$('out'),unknown=t('अज्ञात','Unknown'),vals={LIVE_VERIFIED:t('लाइव सत्यापित','Live verified'),SOURCE_ONLY:t('केवल स्रोत','Source only'),REVIEW:t('समीक्षा','Review'),HOLD:t('रुका','Hold'),HISTORICAL:t('ऐतिहासिक','Historical'),UNKNOWN:unknown,TODO:t('बाकी','To do'),IN_PROGRESS:t('प्रगति में','In progress'),DONE:t('पूर्ण','Done'),CANCELLED:t('रद्द','Cancelled'),CURRENT_APP:t('वर्तमान ऐप','Current app'),CURRENT_SOURCE:t('वर्तमान स्रोत','Current source'),LATEST_ARTIFACT:t('नवीनतम दस्तावेज़','Latest artifact'),ARCHIVE_FOLDER:t('बैकअप फ़ोल्डर','Backup folder'),HISTORICAL:t('ऐतिहासिक','Historical'),OWNER_ONLY:t('केवल मालिक','Owner only'),PUBLIC:t('सार्वजनिक','Public'),PROTECTED:t('सुरक्षित','Protected'),OWNER:t('मालिक','Owner'),ASSISTANT:t('सहायक','Assistant'),OTHER:t('अन्य','Other'),NONE:t('कोई नहीं','None')};
 const label=x=>vals[x]||unknown, m=d?.manifest;
 if(d?.scope!=='owner_reviewed_project_control_center'||d.execution_authorized!==false||d.approval_authorized!==false||d.status!=='CONTROL_CENTER_REVIEWED_SNAPSHOT'||!m||m.schema_version!=='p34-control-center/v1'||!Array.isArray(m.projects)||m.projects.length>80||!Array.isArray(m.tasks)||m.tasks.length>50||!Array.isArray(m.allowed_hosts)||typeof m.github_owner!=='string'||!/^([0-9a-f]{64})$/.test(d.manifest_sha256)){
  controlCenterState=null;out.append(node('p',d?.status==='CONTROL_CENTER_STALE'?t('समीक्षित इंडेक्स पुराना है; नया सत्यापित स्नैपशॉट आवश्यक।','Reviewed index is stale; a fresh verified snapshot is required.'):d?.status==='CONTROL_CENTER_PENDING'?t('इस सत्र की एकमात्र स्नैपशॉट पुष्टि जारी है; कोई डेटा अभी प्रमाणित नहीं।','The single snapshot admission is pending; no data is verified yet.'):t('मालिक का सत्यापित कार्य केंद्र अभी उपलब्ध नहीं है।','The owner-reviewed control index is not available.')));
  const reasons={PIN_INVALID:t('सत्यापन पिन अमान्य','Verification pin invalid'),FILE_MISSING:t('स्नैपशॉट फ़ाइल नहीं मिली','Snapshot file missing'),FILE_TYPE_OR_SYMLINK:t('फ़ाइल प्रकार स्वीकार्य नहीं','File type not accepted'),FILE_SIZE:t('फ़ाइल आकार अमान्य','File size invalid'),FILE_ACCESS:t('फ़ाइल उपलब्ध नहीं','File not accessible'),HASH_MISMATCH:t('स्नैपशॉट हैश मेल नहीं खाता','Snapshot hash mismatch'),SCHEMA_INVALID:t('स्नैपशॉट प्रारूप अमान्य','Snapshot format invalid'),TIME_INVALID:t('स्नैपशॉट समय अमान्य','Snapshot time invalid'),INTERNAL:t('स्नैपशॉट सत्यापन अनुपलब्ध','Snapshot verification unavailable')};
  if(d?.scope==='owner_reviewed_project_control_center'&&d.status==='CONTROL_CENTER_UNAVAILABLE'&&d.execution_authorized===false&&d.approval_authorized===false&&d.manifest===null&&d.manifest_sha256===null&&typeof d.admission_reason==='string'&&Object.hasOwn(reasons,d.admission_reason))out.append(node('p',reasons[d.admission_reason]));
  out.append(node('p',t('पुरानी ज्ञान-रजिस्ट्री अलग उपलब्ध है। यहाँ फिर जाँच केवल सर्वर की दर्ज स्थिति पढ़ती है; नया स्नैपशॉट स्वतः नहीं जोड़ती।','The existing knowledge registry remains separate. Refresh reads the recorded server admission state; it does not add a new snapshot.')));
  const lease=g;out.append(action(t('समीक्षित स्नैपशॉट फिर जाँचें','Refresh reviewed snapshot'),()=>{if(active&&generation===lease&&lastPanel==='project_control_center')return run('project_control_center',{})}));return
 }
 const st=controlCenterState||{q:'',status:'ALL',task:'ALL',page:0,focusId:null};controlCenterState=st;
 const valid=()=>active&&generation===g&&controlCenterState===st;
 const header=node('div');header.className='control-intro';header.append(node('h3',t('समीक्षित कार्य स्नैपशॉट','Reviewed work snapshot')),node('p',t('स्वतः लाइव निगरानी या कार्य निष्पादन नहीं।','Not live monitoring or task execution.')),node('p',m.generated_at+' · '+m.manifest_id),node('p',t('इंडेक्स प्रोजेक्ट रिकॉर्ड / दर्ज कार्य: ','Indexed project records / recorded tasks: ')+m.projects.length+' / '+m.tasks.length),node('p',t('यह अलग बैकअप और कार्य इंडेक्स है, ऐतिहासिक ज्ञान-रजिस्ट्री की गणना नहीं। स्नैपशॉट 48 घंटे बाद अमान्य; इस पेज की स्थिति स्वयं नहीं बदलती।','Separate backup and work index, not the historical knowledge-registry count. Snapshot expires after 48 hours; the open page does not update automatically.')),action(t('समीक्षित स्नैपशॉट फिर जाँचें','Refresh reviewed snapshot'),()=>{if(valid())return run('project_control_center',{})}));out.append(header);
 const controls=node('div');controls.className='control-controls';
 function field(caption,tag,id,options,value){const lab=node('label',caption),el=node(tag);el.id=id; if(tag==='select')for(const v of options){const o=node('option',v==='ALL'?t('सभी','All'):label(v));o.value=v;el.append(o)}el.value=value;lab.append(el);controls.append(lab);return el}
 const q=field(t('प्रोजेक्ट या कार्य खोजें','Search projects or tasks'),'input','control-query',null,st.q);q.maxLength=200;
 const status=field(t('प्रोजेक्ट स्थिति','Project status'),'select','control-status',['ALL','LIVE_VERIFIED','SOURCE_ONLY','REVIEW','HOLD','HISTORICAL','UNKNOWN'],st.status);
 const task=field(t('कार्य स्थिति','Task status'),'select','control-task',['ALL','TODO','IN_PROGRESS','DONE','CANCELLED'],st.task);
 controls.append(action(t('रीसेट','Reset'),()=>{if(!valid())return;Object.assign(st,{q:'',status:'ALL',task:'ALL',page:0,focusId:null,returnArchive:null});q.value='';status.value=task.value='ALL';draw()}));out.append(controls);
 const results=node('div');out.append(results);let rev=0;
 function draw(){if(!valid())return;const r=++rev;results.replaceChildren();const current=()=>valid()&&r===rev;
  const needle=st.q.toLocaleLowerCase(),match=(...xs)=>!needle||xs.join(' ').toLocaleLowerCase().includes(needle),taskById=new Map(m.tasks.map(x=>[x.id,x]));
  const taskStatus=x=>st.task==='ALL'||x.status===st.task,projectStatus=p=>st.status==='ALL'||p.status_class===st.status;
  const projectText=p=>match(p.id,p.name,p.summary,p.next_review,p.status,p.status_class);
  const taskText=x=>match(x.name,x.id,x.next_review,x.status,...x.project_ids);
  const reciprocal=(p,x)=>p.task_ids.includes(x.id)&&x.project_ids.includes(p.id);
  const eligible=m.projects.filter(projectStatus);
  const selected=eligible.filter(p=>{
   const related=p.task_ids.map(id=>taskById.get(id)).filter(x=>x&&reciprocal(p,x)&&taskStatus(x));
   return (st.task==='ALL'||related.length>0)&&(projectText(p)||related.some(taskText))
  });
  const linked=m.tasks.filter(x=>x.project_ids.length>0&&taskStatus(x)&&selected.some(p=>reciprocal(p,x)&&(projectText(p)||taskText(x))));
  const global=m.tasks.filter(x=>x.project_ids.length===0&&taskStatus(x)&&taskText(x));
  st.page=Math.min(st.page,Math.max(0,Math.ceil(selected.length/8)-1));results.append(node('h3',t('प्रोजेक्ट','Projects')+' · '+selected.length));
  const cards=node('div');cards.className='portfolio-cards';results.append(cards);
  function linkRow(l,parent){const row=node('div');row.className='control-link';const url=controlSafeLink(l,m);if(url){const a=node('a',l.label);a.href=url.href;a.target='_blank';a.rel='noopener noreferrer';a.onclick=e=>{if(!current())e.preventDefault()};row.append(a,node('small',label(l.role)+' · '+label(l.audience)+' · '+url.hostname))}else row.append(node('p',l.label+' · '+t('लिंक अपुष्ट/अनुपलब्ध','Link unverified or unavailable')));row.append(node('small',t('जाँच: ','Verified: ')+(l.verified_date||unknown)+' · '+t('संस्करण: ','Version: ')+(l.version||unknown)),node('small',t('SHA-256: ','SHA-256: ')+(l.sha256||unknown)));parent.append(row)}
  for(const p of selected.slice(st.page*8,st.page*8+8)){const card=node('article');const heading=node('h4',p.name);heading.tabIndex=-1;card.append(heading,node('p',p.id+' · '+label(p.status_class)),node('p',p.status),node('p',p.summary||unknown),node('p',t('अगली समीक्षा: ','Next review: ')+(p.next_review||unknown)),node('p',t('जाँच: ','Verified: ')+(p.verified_date||unknown)));
   const currentLinks=p.links.filter(l=>l.role!=='HISTORICAL');if(!currentLinks.length)card.append(node('p',t('वर्तमान लिंक अज्ञात','Current links unknown')));currentLinks.forEach(l=>linkRow(l,card));const history=p.links.filter(l=>l.role==='HISTORICAL');if(history.length){const details=node('details');details.append(node('summary',t('पुराने संस्करण','Historical versions')+' ('+history.length+')'));history.forEach(l=>linkRow(l,details));card.append(details)}
   if(p.archive_project_id&&sourceProject(p.archive_project_id)&&revenueHas(p.archive_project_id))card.append(action(t('मंज़ूर प्रोजेक्ट संदर्भ','Approved archive context'),()=>{if(current()){st.focusId=p.id;st.returnArchive=p.archive_project_id;return run('context',{project_id:p.archive_project_id},0,{controlReturn:true,projectId:p.archive_project_id})}}),action(t('मंज़ूर स्रोत','Approved sources'),()=>{if(current()){st.focusId=p.id;st.returnArchive=p.archive_project_id;return run('project_evidence_browse',{project_id:p.archive_project_id,offset:0},0,{controlReturn:true,projectId:p.archive_project_id})}}));
   if(p.task_ids.length)card.append(node('p',t('संबंधित कार्य: ','Related tasks: ')+p.task_ids.length));cards.append(card);if(st.focusId===p.id){st.focusId=null;st.returnArchive=null;heading.focus()}
  }
  if(!selected.length)results.append(node('p',t('कोई मिलान नहीं। फ़िल्टर बदलें।','No matches. Adjust filters.')));
  if(selected.length>8){const nav=node('div');nav.className='control-controls';nav.append(action(t('पिछला','Previous'),()=>{if(current()&&st.page>0){st.page--;draw()}}),node('span',(st.page+1)+' / '+Math.ceil(selected.length/8)),action(t('अगला','Next'),()=>{if(current()&&(st.page+1)*8<selected.length){st.page++;draw()}}));results.append(nav)}
  results.append(node('p',t('प्रोजेक्ट स्थिति और कार्य स्थिति साथ लागू हैं; खोज प्रोजेक्ट या संबंधित कार्य से मेल खाती है।','Project and task status filters combine; search matches the project or reciprocal related tasks.')));
  function taskRows(tasks,title){results.append(node('h3',title+' · '+tasks.length));for(const x of tasks){const card=node('article');card.className='control-task';card.append(node('h4',x.name),node('p',label(x.status)+(x.blocked?' · '+t('अवरुद्ध','Blocked'):'')+' · '+t('प्रतीक्षा: ','Waiting on: ')+label(x.waiting_on)),node('p',x.next_review||unknown),node('small',x.updated_at+' · '+(x.project_ids.join(', ')||t('प्रोजेक्ट संबंध अज्ञात','Project association unknown'))));results.append(card)}
  if(!tasks.length)results.append(node('p',t('कोई दर्ज कार्य इस फ़िल्टर में नहीं।','No recorded tasks match this filter.')))}
  taskRows(linked,t('मेल खाते प्रोजेक्ट से जुड़े कार्य','Tasks linked to matching projects'));taskRows(global,t('अलग / प्रोजेक्ट से न जुड़े कार्य (प्रोजेक्ट स्थिति फ़िल्टर लागू नहीं)','Separate / unassigned tasks (project status filter does not apply)'));
 }
 function changed(){if(!valid())return;st.q=q.value.slice(0,200).trim();st.status=status.value;st.task=task.value;st.page=0;draw()}
 q.oninput=changed;status.onchange=task.onchange=changed;draw()
}
function controlReturnFrame(op,args,b){
 const s=controlCenterState;
 return Boolean(s&&s.focusId&&s.returnArchive===args.project_id&&b?.controlReturn===true&&b.projectId===args.project_id&&['context','project_evidence_browse'].includes(op)&&revenueHas(args.project_id))
}
function appendControlReturn(op,args,b,g){
 if(!active||g!==generation||!controlReturnFrame(op,args,b))return;
 const state=controlCenterState;
 $('out').append(action(t('उसी कार्य केंद्र पर लौटें','Back to same control center'),()=>{if(active&&g===generation&&controlCenterState===state&&controlReturnFrame(op,args,b))return run('project_control_center',{})}))
}
async function run(op,args={},scannedBefore=0,graphBack=null){if(!active)return;lastRead={op,args,scannedBefore,graphBack};const g=++generation;$('status').textContent=t('जाँच जारी…','Loading…');$('out').replaceChildren();$('authority').textContent='';panel(op);try{if(graphBack?.revenueReturn===true&&!revenueReturn(op,args,graphBack)||graphBack?.revenueSourceReturn===true&&(op!=='project_evidence'||!revenueSourceReturn(args,graphBack)))throw Error(t('रेवेन्यू का स्रोत दायरा सत्यापित नहीं।','Revenue source scope not verified.'));if(domainOps.has(op)&&Object.keys(args).length===0){await domainHome(op,g);return}if(op==='revenue_intelligence'){revenuePanel(g);$('status').textContent='';return}if(op==='approved_conversation_index'){await conversationIndexPanel(g,args,graphBack);if(g===generation&&active)$('status').textContent='';return}if(['audit','recovery'].includes(op)){await readDiagnostics(op,g);return}const actualOp=op==='graph'?'project_evidence_browse':op==='documents'?'attachment_summary':op;const actualArgs=op==='graph'?{project_id:args.project_id,offset:args.offset||0}:args;let d=await api({action:'read',operation:actualOp,args:actualArgs});if(g!==generation||!active)return;
 if(op==='project_control_center'){controlCenterPanel(d,g);$('status').textContent='';return}
 if(op==='project_evidence_browse'&&args.order!==undefined){timelinePanel(d,args,graphBack,g);$('status').textContent='';return}
 if(revenueReturn(op,args,graphBack)){
  if(['project_evidence_search','project_evidence_browse'].includes(op)){revenueSources(d,op,args,graphBack);$('status').textContent='';return}
  if(['context','decisions','tasks'].includes(op)){if(d.execution_authorized!==false||!Array.isArray(d.items)||d.items.length!==1||d.items[0]?.project_id!==args.project_id){$('out').append(node('p',t('प्रोजेक्ट संदर्भ सत्यापित नहीं।','Project context not verified.')))}else registryCards(d,op);revenueBack(op,args,graphBack);$('status').textContent='';return}
 }
 let coverage=scannedBefore,shownArgs=args;
 if(literalOps.has(op)){
  if(!literalArgs(args)||!scanBefore(coverage)||!literalWindow(d,shownArgs)||!scanBefore(coverage+d.scanned_nodes))throw Error(t('खोज विंडो सत्यापित नहीं।','Search window not verified.'));
  let hops=1;
  while(graphBack?.literalReplay!==true&&d.has_more===true&&d.evidence.length===0&&hops<3){
   coverage+=d.scanned_nodes;if(g!==generation||!active)return;
   $('status').textContent=t('अब तक खोजे संदेश: ','Messages searched so far: ')+coverage.toLocaleString();
   shownArgs={q:args.q,cursor:{...d.next_cursor}};d=await api({action:'read',operation:op,args:shownArgs});hops++;if(g!==generation||!active)return;
   if(!scanBefore(coverage)||!literalWindow(d,shownArgs)||!scanBefore(coverage+d.scanned_nodes))throw Error(t('खोज विंडो सत्यापित नहीं।','Search window not verified.'));
  }
  // The displayed window, not the earlier auto-scanned empty windows, is the
  // exact replay boundary for language switch and returning from evidence.
  lastRead={op,args:shownArgs,scannedBefore:coverage,graphBack:{literalReplay:true,...(revenueReturn(op,args,graphBack)?revenueMarker(op,args,graphBack?.home):{})}};$('q').value=shownArgs.q;
 }
 if(['context','decisions','tasks'].includes(op)){if(op==='context'&&!verifiedContext(d,args.project_id)){ $('out').append(node('p',t('प्रोजेक्ट संदर्भ सत्यापित नहीं।','Project context not verified.'))); }else registryCards(d,op);$('authority').textContent=d.authority||'';if(op==='context')addPortfolioBack(args,graphBack);if(['decisions','tasks'].includes(op))$('out').prepend(action(t('ऐतिहासिक स्रोत संबंध समीक्षा','Historical source association review'),()=>run('source_associations',{})));}else if(unavailable.has(op)){$('out').append(node('p',t('इस मॉड्यूल का डेटा/सेवा अभी उपलब्ध नहीं। कोई लाइव कार्रवाई संभव नहीं।','This module has no bound data/service. No live action available.')),node('p',op==='resources'?t('संसाधन की उपलब्धता, लागत या उपयोग की मंज़ूरी: अज्ञात।','Resource availability, cost and authorization: unknown.'):op==='agents'?t('एजेंट स्थिति, आखिरी रन, आउटपुट और अनुमति: अज्ञात।','Agent state, last run, output and permission: unknown.'):t('शेड्यूल, पिछला रन और परिणाम: अज्ञात।','Schedule, last run and result: unknown.')),action(t('दर्ज प्रोजेक्ट देखें','Open recorded projects'),()=>run('projects',{})),action(t('प्रमाण ऑडिट देखें','Open evidence audit'),()=>run('audit',{})));$('authority').textContent=d.authority||'';}else if(op==='source_coverage'){rememberCoverage(d);coveragePanel(d)}else if(op==='source_associations'){associationPanel(d,args)}else if(op==='overlay_workstreams'){overlayPanel(d,args)}else if(op==='capture_status'){captureStatus(d)}else if(['candidate_review_list','candidate_review_detail'].includes(op)){candidatePanel(d,op,args,graphBack)}else if(['typed_graph','attachment_summary','attachment_page','increment_summary','increment_page','documents'].includes(op)){historicalExplorer(d,actualOp,args,graphBack);appendContextReturn(op,args,graphBack)}else if(op==='projects'){revenueRememberRows(d.items);updateProjectSelect();portfolio(d,{returnFrame:graphBack});lastRead={op,args,scannedBefore,graphBack:null}}else if(op==='graph'){provenanceGraph(d,args.project_id,args.offset||0,graphBack);revenueBack(op,args,graphBack)}else if(op==='project_evidence'){approvedSource(d,args,graphBack);appendContextReturn(op,args,graphBack)}else if(op==='conversation'){archiveConversation(d,args,graphBack);appendContextReturn(op,args,graphBack)}else if(op==='evidence'){archiveEvidence(d,args,graphBack);appendContextReturn(op,args,graphBack)}else{if(op==='conversations'&&(d?.offset!==args.offset||d.limit!==50||!Array.isArray(d.items)||d.items.length>50||d.items.some(r=>!sameKeys(r,['conversation_id','title'])||!sourceId(r.conversation_id)||typeof r.title!=='string')))throw Error(t('बातचीत सूची सत्यापित नहीं।','Conversation list not verified.'));describe(d,null,archiveFrame(op,shownArgs,coverage,graphBack));if(op==='conversations')$('out').prepend(action(t('ऐतिहासिक इन्क्रिमेंट मेटाडेटा','Historical increment metadata'),()=>run('increment_summary',{})))}
 if(literalOps.has(op)&&Number.isInteger(d.scanned_nodes)){revenueBack(op,args,graphBack);
  coverage+=d.scanned_nodes;const summary=node('p',t('इस खोज में अब तक जाँचे संदेश: ','Messages scanned for this query: ')+coverage.toLocaleString()+' · '+(d.end_of_archive?t('अंतिम विंडो; पहले पन्नों के नतीजे अलग।','Final window; earlier page results remain separate.'):t('खोज अभी पूरी नहीं; आगे जारी रखें।','Search not exhausted; continue next window.')));$('out').prepend(summary);
  if(d.has_more&&d.next_cursor){const b=node('button',t('आगे खोजें','Continue search'));b.onclick=()=>run(op,{q:shownArgs.q,cursor:{...d.next_cursor}},coverage,revenueReturn(op,args,graphBack)?revenueMarker(op,args,graphBack?.home):null);$('out').append(b)}
 }
if(['project_evidence_search','project_evidence_browse','graph'].includes(op)&&Number.isInteger(d.approved_conversation_mappings)){const p=node('p',t('मंज़ूर बातचीत मैपिंग: ','Approved conversation mappings: ')+String(d.approved_conversation_mappings??0)+' · '+t('मेल खाते स्रोत संदर्भ: ','Matched source-ref occurrences: ')+String(d.matching_source_ref_occurrences??0)+' · '+t('इस पेज के हैश सत्यापित नोड: ','Hash-verified nodes on this page: ')+String(d.page_verified_nodes??0));$('out').prepend(p);if(d.page_unverified_omitted>0)$('out').prepend(node('p',t('कुछ स्रोत सत्यापित नहीं हुए।','Some sources could not be verified.')));if(d.offset>0){const b=node('button',t('पिछला','Previous'));b.onclick=()=>{if(!active||g!==generation)return;return run(op,{...args,offset:Math.max(0,(args.offset||0)-d.limit)},0,revenueReturn(op,args,graphBack)||controlReturnFrame(op,args,graphBack)?graphBack:null)};$('out').append(b)}if(d.has_more){const b=node('button',t('अगला','Next'));b.onclick=()=>{if(!active||g!==generation)return;return run(op,{...args,offset:(args.offset||0)+d.limit},0,revenueReturn(op,args,graphBack)||controlReturnFrame(op,args,graphBack)?graphBack:null)};$('out').append(b)}}if(op==='conversations'){offset=args.offset;let prev=node('button',t('पिछला','Previous')),next=node('button',t('अगला','Next'));prev.disabled=args.offset===0;next.disabled=d.items.length<d.limit||args.offset+50>100000;prev.onclick=()=>run(op,{offset:Math.max(0,args.offset-50)});next.onclick=()=>run(op,{offset:args.offset+50});$('out').append(prev,next)}appendControlReturn(op,args,graphBack,g);$('status').textContent=''}catch(e){if(g===generation&&active){if(op==='projects')portfolioViewState=null;if(op==='context'&&portfolioReturnFrame(args,graphBack))addPortfolioBack(args,graphBack);if(op==='source_coverage'){clearQualificationRefs();coverageCache=null}if(graphBack?.expectedMappingManifest!==undefined||(graphBack?.home==='revenue_intelligence'&&['project_evidence_browse','project_evidence_search'].includes(op)))clearQualificationRefs();$('status').textContent=e.message;appendContextReturn(op,args,graphBack);revenueBack(op,args,graphBack);appendControlReturn(op,args,graphBack,g)}}}
function menu(){const nav=$('modules');nav.replaceChildren();for(const [op,hi,en] of modules){let b=node('button',t(hi,en));b.dataset.op=op;b.onclick=()=>{if(domainOps.has(op)){run(op,{});return}if(op==='search'){const q=$('q').value.trim();panel(op);if(!q){generation++;lastRead=null;$('out').replaceChildren(node('p',t('ऊपर विषय लिखें और फिर यह सेक्शन चुनें।','Enter a topic above, then choose this section.')));$('authority').textContent='';$('status').textContent='';$('q').focus();return}run(op,{q})}else if(['context','graph','decisions','tasks'].includes(op)){if($('project').value)run(op,{project_id:$('project').value})}else if(op==='conversations'){offset=0;run(op,{offset})}else run(op)};nav.append(b)}}
function renderHeaderCounts(d){
 if(!d||!['messages','target_messages','projects','conversations','import_batches'].every(k=>Number.isSafeInteger(d[k])&&d[k]>=0))return;
 $('migration').textContent=(d.count_target_reached===true?t('आयातित संदेशों की गिनती लक्ष्य तक पहुँची। स्वतंत्र स्रोत मिलान इस ऐप में बाइंड नहीं।','Imported message count reached target. Independent source reconciliation is not bound in this app.'):t('आयातित गिनती लक्ष्य से अलग। स्वतंत्र स्रोत मिलान इस ऐप में बाइंड नहीं।','Imported count differs from target. Independent source reconciliation is not bound in this app.'))+' '+d.messages.toLocaleString()+' / '+d.target_messages.toLocaleString();$('metrics').replaceChildren();for(const [n,k]of [[d.projects,t('प्रोजेक्ट','Projects')],[d.conversations,t('बातचीत','Conversations')],[d.messages,t('संदेश','Messages')],[d.import_batches,t('इम्पोर्ट बैच','Import batches')]]){let a=node('article'),v=node('div',n.toLocaleString());v.className='metric';a.append(v,node('p',k));$('metrics').append(a)}}

async function enter(){active=true;$('login').hidden=true;$('workspace').hidden=false;$('logout').hidden=false;const g=++generation;try{const d=await api({action:'read',operation:'summary',args:{}});if(g!==generation||!active)return;summaryCounts={messages:d.messages,target_messages:d.target_messages,projects:d.projects,conversations:d.conversations,import_batches:d.import_batches,count_target_reached:d.count_target_reached===true};renderHeaderCounts(summaryCounts);const p=await api({action:'read',operation:'projects',args:{}});if(g!==generation||!active)return;revenueRememberRows(p.items);updateProjectSelect();panel('projects');lastRead={op:'projects',args:{},scannedBefore:0,graphBack:null};await portfolio(p,{initialCoverage:true})}catch(e){if(g===generation)$('status').textContent=e.message}}
$('signin-code-send').onclick=async e=>{const email=$('email').value;if(!$('email').reportValidity())return;const b=e.currentTarget;b.disabled=true;try{const d=await api({action:'signin-code-send',email});$('status').textContent=d.status==='SIGNIN_CODE_REQUEST_ACCEPTED'?t('साइन-इन कोड अनुरोध स्वीकार।','Sign-in code request accepted.'):t('कोड की पुष्टि नहीं।','Code not confirmed.')}catch(e){$('status').textContent=e.message}finally{b.disabled=false}};
$('signin-code-form').onsubmit=async e=>{e.preventDefault();if(!$('email').reportValidity())return;generation++;const email=$('email').value,otp=$('signin-code').value;$('signin-code').value='';$('password').value='';const b=e.submitter;b.disabled=true;try{await api({action:'signin-code-confirm',email,otp});await enter()}catch(e){$('status').textContent=e.message}finally{b.disabled=false}};
$('login-form').onsubmit=async e=>{e.preventDefault();if(!$('email').reportValidity())return;generation++;const email=$('email').value,password=$('password').value;$('password').value='';const b=e.submitter;if(b)b.disabled=true;try{await api({action:'login',email,password});await enter()}catch(e){$('status').textContent=e.message}finally{if(b)b.disabled=false}};
$('logout').onclick=async()=>{revenueClear();generation++;try{await api({action:'logout'});clear();$('status').textContent=t('साइन आउट।','Signed out.')}catch(e){clear();$('status').textContent=t('स्थानीय स्क्रीन साफ; रिमोट सत्र की पुष्टि नहीं।','Local screen cleared; remote logout unconfirmed.')}};
$('project-evidence-form').onsubmit=e=>{e.preventDefault();if($('project').value)run('project_evidence_search',{project_id:$('project').value,q:$('project-q').value.trim(),offset:0})};$('search-form').onsubmit=e=>{e.preventDefault();run('search',{q:$('q').value.trim()})};$('context').onclick=()=>{if($('project').value)run('context',{project_id:$('project').value})};$('language').onclick=()=>{lang=lang==='hi'?'en':'hi';document.documentElement.lang=lang;$('language').textContent=t('English','हिंदी');$('logout').textContent=t('साइन आउट','Sign out');document.querySelectorAll('[data-hi]').forEach(e=>e.textContent=e.dataset[lang]);menu();if(active)renderHeaderCounts(summaryCounts);if(active&&lastRead){const r=lastRead;run(r.op,r.args,r.scannedBefore,r.graphBack)}else if(active)panel(lastPanel)};
window.addEventListener('pagehide',clear);document.addEventListener('visibilitychange',()=>{if(document.hidden){revenueClear();generation++;lastRead=null;summaryCounts=null;$('out').replaceChildren();$('authority').textContent='';$('heading').textContent='';$('panel-purpose').textContent='';$('panel-state').textContent='';$('metrics').replaceChildren();$('project').replaceChildren();$('migration').textContent='';$('q').value='';$('project-q').value=''}else if(active){enter()}});
menu();(async()=>{try{await api({action:'session'});await enter()}catch{}})();
