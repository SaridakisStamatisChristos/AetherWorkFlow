"use strict";
const $=id=>document.getElementById(id);
const clone=o=>JSON.parse(JSON.stringify(o));
const text=(tag,value,cls)=>{const e=document.createElement(tag);e.textContent=value;if(cls)e.className=cls;return e};
const button=(value,fn)=>{const b=text("button",value);b.type="button";b.addEventListener("click",fn);return b};
let token="",ops={},state,selected=null,undo=[],redo=[],dirty=false,view={x:0,y:0,w:900,h:550},drag=null;
const empty=()=>({graph_id:"workflow",nodes:[],edges:[],targets:[],metadata_json:"{}",layout:{node_positions:{}},revision:null});
state=empty();
function message(s){$("status").textContent=s}
async function request(path,data){
  const init=data===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json","X-Aether-Token":token},body:JSON.stringify(data)};
  const r=await fetch(path,init);const v=await r.json();if(!r.ok)throw Error(v.error||"HTTP "+r.status);return v;
}
async function task(fn){try{await fn()}catch(e){message(e.message)}}
function serial(){
  const nodes=state.nodes.map(n=>'{"id":'+JSON.stringify(n.id)+',"operation_id":'+JSON.stringify(n.operation_id)+',"version":'+JSON.stringify(n.version)+',"parameters":'+n.parameters_json+'}');
  return '{"schema_version":1,"graph_id":'+JSON.stringify(state.graph_id)+',"nodes":['+nodes.join(",")+'],"edges":'+JSON.stringify(state.edges)+',"targets":'+JSON.stringify(state.targets)+',"metadata":'+state.metadata_json+'}';
}
function payload(){return {workflow_json:serial(),layout:state.layout,expected_revision:state.revision}}
function checkpoint(){undo.push(clone(state));if(undo.length>50)undo.shift();redo=[];dirty=true}
function change(fn){checkpoint();fn();render();message("Unsaved draft");scheduleDraft()}
function setState(v){resetDraftSession();state=v;selected=null;undo=[];redo=[];dirty=false;view=clone(state.layout.viewport||{x:0,y:0,w:900,h:550});render();message(state.revision?"Opened "+state.revision:"Inert draft; not executed")}
function option(value,label){const e=document.createElement("option");e.value=value;e.textContent=label??value;return e}
function fill(el,values){const prev=el.value;el.replaceChildren(...values.map(v=>option(v.value,v.label)));if(values.some(v=>v.value===prev))el.value=prev}
function palette(){
  const q=$("search").value.toLowerCase();fill($("operation"),Object.keys(ops).filter(k=>k.includes(q)).map(k=>({value:k,label:k})));help()
}
function help(){const o=ops[$("operation").value];$("op-help").textContent=o?"Inputs: "+o.inputs.map(p=>p.name+" ("+p.kinds.join("/")+")").join(", ")+" · Outputs: "+o.outputs.map(p=>p.name+" ("+p.kinds.join("/")+")").join(", ")+" · "+o.purity:""}
function node(id){return state.nodes.find(n=>n.id===id)}
function displayLabel(n){const l=state.node_labels?.[n.id];return typeof l==="string"&&l.length?l.slice(0,256):n.id}
function selectNode(id){selected=id;render();const n=node(id);$("parameters").value=n?n.parameters_json:"";$("node-label").value=n?(state.node_labels?.[n.id]||""):"";task(fields)}
async function fields(){
  const n=node(selected);$("param-fields").replaceChildren();if(!n)return;
  const r=await request("/api/fields",{operation_id:n.operation_id,parameters_json:$("parameters").value||n.parameters_json});
  for(const field of r.fields){const l=text("label",field.name+(field.required?" *":""));const input=document.createElement("input");input.value=field.value_json;input.dataset.field=field.name;input.setAttribute("aria-label","Parameter "+field.name);input.title=field.schema_json;l.append(input,text("small",field.description));$("param-fields").append(l)}
  if(r.unknown.length)$("param-fields").append(text("p","Unknown keys: "+r.unknown.join(", ")+"; edit exact JSON to remove."));
}
function renderPorts(){
  for(const id of ["from-node","to-node"])fill($(id),state.nodes.map(n=>({value:n.id,label:n.id+" · "+n.operation_id})));
  const out=ops[node($("from-node").value)?.operation_id]?.outputs||[],ins=ops[node($("to-node").value)?.operation_id]?.inputs||[];
  fill($("from-port"),out.map(p=>({value:p.name,label:p.name+" · "+p.kinds.join("/")})));
  fill($("to-port"),ins.filter(p=>!p.external).map(p=>({value:p.name,label:p.name+" · "+p.kinds.join("/")})));
}
function position(n,index){return state.layout.node_positions[n.id]||[35+(index%3)*245,35+Math.floor(index/3)*130]}
const svgns="http://www.w3.org/2000/svg";
function svg(tag,attrs,value){const e=document.createElementNS(svgns,tag);for(const [k,v] of Object.entries(attrs||{}))e.setAttribute(k,String(v));if(value!==undefined)e.textContent=value;return e}
function canvas(){
  const c=$("canvas");c.setAttribute("viewBox",[view.x,view.y,view.w,view.h].join(" "));c.replaceChildren();
  const shown=state.nodes.slice(0,200),pos=new Map(shown.map((n,j)=>[n.id,position(n,j)]));
  for(const e of state.edges){if(!pos.has(e.from_node)||!pos.has(e.to_node))continue;const [x,y]=pos.get(e.from_node),[u,v]=pos.get(e.to_node);c.append(svg("path",{d:"M "+(x+210)+" "+(y+48)+" C "+(x+235)+" "+(y+48)+" "+(u-25)+" "+(v+48)+" "+u+" "+(v+48),class:"edge-line"}))}
  shown.forEach((n,j)=>{
    const [x,y]=pos.get(n.id),g=svg("g",{transform:"translate("+x+" "+y+")",class:"node-box","data-node":n.id});
    g.append(svg("rect",{width:210,height:94,rx:7,class:"node-rect"+(selected===n.id?" selected":"")}),svg("text",{x:10,y:20,class:"node-label"},displayLabel(n).slice(0,25)),svg("text",{x:10,y:38,class:"node-op"},n.operation_id.slice(0,31)));
    g.append(svg("title",{},displayLabel(n)));
    const o=ops[n.operation_id];g.append(svg("text",{x:10,y:59,class:"port-label"},"IN "+(o?.inputs.filter(p=>!p.external).map(p=>p.name).join(", ")||"—").slice(0,28)),svg("text",{x:10,y:77,class:"port-label"},"OUT "+(o?.outputs.map(p=>p.name).join(", ")||"—").slice(0,28)));
    c.append(g)
  });
  $("canvas-note").textContent=(state.nodes.length>200?"Canvas displays first 200 nodes; full tables remain editable. ":"")+"Drag nodes to position them; drag empty canvas to pan. Keyboard editing is in the tables.";
}
function render(){
  $("graph-id").value=state.graph_id;$("revision-id").value=state.revision||"";
  $("undo").disabled=!undo.length;$("redo").disabled=!redo.length;
  const rows=state.nodes.map(n=>{const tr=document.createElement("tr"),actions=document.createElement("td");
    actions.append(button("Edit "+n.id,()=>selectNode(n.id)),button("Duplicate",()=>change(()=>{let j=2,id=n.id.slice(0,56)+"_"+j;while(node(id))id=n.id.slice(0,56)+"_"+(++j);state.nodes.push({...clone(n),id})})),button("Remove",()=>change(()=>{state.nodes=state.nodes.filter(v=>v.id!==n.id);state.edges=state.edges.filter(e=>e.from_node!==n.id&&e.to_node!==n.id);state.targets=state.targets.filter(t=>t.node!==n.id);delete state.layout.node_positions[n.id];if(selected===n.id){selected=null;$("parameters").value="";$("param-fields").replaceChildren()}})));
    const name=text("td",n.id);if(displayLabel(n)!==n.id)name.append(text("div",displayLabel(n),"display-label"));tr.append(name,text("td",n.operation_id),actions);return tr});
  $("nodes").replaceChildren(...rows);
  $("edges").replaceChildren(...state.edges.map((e,j)=>{const tr=document.createElement("tr"),a=document.createElement("td");a.append(button("Disconnect",()=>change(()=>state.edges.splice(j,1))));tr.append(text("td",e.from_node+":"+e.from_port),text("td",e.to_node+":"+e.to_port),a);return tr}));
  $("selected").textContent=selected?"Editing "+selected:"Select a node.";$("apply-label").disabled=!node(selected);if(!selected)$("node-label").value="";renderPorts();canvas();
  if(typeof renderExecution==="function")renderExecution();
}
function fit(){const ps=state.nodes.map(position);change(()=>{view={x:0,y:0,w:Math.max(900,...ps.map(p=>p[0]+250)),h:Math.max(550,...ps.map(p=>p[1]+130))};state.layout.viewport=clone(view)})}
async function validate(){const v=await request("/api/validate",payload());$("diagnostics").replaceChildren(...v.diagnostics.map(d=>text("li",d.path+" · "+d.message)));$("validation-summary").textContent=v.diagnostics.length?v.diagnostics.length+" diagnostic(s)":"Graph structurally valid";$("schemas").textContent=v.outputs_json;$("order").textContent=v.order.join(" → ");return v}
async function save(){const v=await request("/api/save",payload());state.revision=v.revision;dirty=false;render();message("Saved revision "+v.revision);await revisions()}
async function revisions(){const list=await request("/api/revisions");$("revisions").replaceChildren(...list.map(r=>button(r.graph_id+" · "+r.id.slice(0,10),()=>task(async()=>{if(dirty&&!confirm("Discard unsaved draft?"))return;setState(await request("/api/revision?id="+encodeURIComponent(r.id)))}))))}
$("search").addEventListener("input",palette);$("operation").addEventListener("change",help);
$("graph-id").addEventListener("change",()=>change(()=>{state.graph_id=$("graph-id").value;state.revision=null}));
$("add-node").addEventListener("click",()=>task(async()=>{const id=$("node-id").value,operation_id=$("operation").value;if(!/^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(id)||node(id)||!ops[operation_id])throw Error("Choose a unique valid node ID and registered operation");const s=ops[operation_id].parameters,defaults={};for(const [k,v] of Object.entries(s.properties||{}))if(Object.hasOwn(v,"default"))defaults[k]=v.default;change(()=>state.nodes.push({id,operation_id,version:"1",parameters_json:JSON.stringify(defaults)}));selectNode(id)}));
$("apply-label").addEventListener("click",()=>task(async()=>{if(!node(selected))throw Error("Select a node");const id=selected;const v=await request("/api/node-label",{workflow_json:serial(),node_id:id,label:$("node-label").value});change(()=>{state.metadata_json=v.metadata_json;state.node_labels=v.node_labels});message("Display label changed · unsaved draft")}));
$("apply-params").addEventListener("click",()=>task(async()=>{if(!node(selected))throw Error("Select a node");const raw=$("parameters").value;change(()=>node(selected).parameters_json=raw);await validate();await fields()}));
$("refresh-fields").addEventListener("click",()=>task(fields));$("apply-fields").addEventListener("click",()=>{const values=[...$("param-fields").querySelectorAll("input[data-field]")].filter(e=>e.value.trim()!=="");$("parameters").value="{"+values.map(e=>JSON.stringify(e.dataset.field)+":"+e.value).join(",")+"}";$("apply-params").click()});
for(const id of ["from-node","to-node"])$(id).addEventListener("change",renderPorts);
$("connect").addEventListener("click",()=>task(async()=>{const e={from_node:$("from-node").value,from_port:$("from-port").value,to_node:$("to-node").value,to_port:$("to-port").value};if(Object.values(e).some(v=>!v))throw Error("Select all ports");change(()=>state.edges.push(e));await validate()}));
$("validate").addEventListener("click",()=>task(validate));$("save").addEventListener("click",()=>task(save));
$("load").addEventListener("click",()=>task(async()=>{const id=$("revision-id").value;if(dirty&&!confirm("Discard unsaved draft?"))return;setState(await request("/api/revision?id="+encodeURIComponent(id)))}));
$("new").addEventListener("click",()=>{if(!dirty||confirm("Discard unsaved draft?"))setState(empty())});
$("undo").addEventListener("click",()=>{if(!undo.length)return;redo.push(clone(state));state=undo.pop();view=clone(state.layout.viewport||{x:0,y:0,w:900,h:550});selected=null;dirty=true;render();message("Undo · unsaved draft");scheduleDraft()});
$("redo").addEventListener("click",()=>{if(!redo.length)return;undo.push(clone(state));state=redo.pop();view=clone(state.layout.viewport||{x:0,y:0,w:900,h:550});selected=null;dirty=true;render();message("Redo · unsaved draft");scheduleDraft()});
$("refresh-revisions").addEventListener("click",()=>task(revisions));
$("file-open").addEventListener("change",()=>task(async()=>{const f=$("file-open").files[0];if(!f)return;if(f.size>2*1024*1024)throw Error("Workflow size limit");if(dirty&&!confirm("Discard unsaved draft?"))return;setState(await request("/api/open",{workflow_json:await f.text()}));dirty=true;message("Imported inert draft; not executed");scheduleDraft()}));
function zoom(factor){change(()=>{view.w=Math.min(1e9,Math.max(1,view.w*factor));view.h=Math.min(1e9,Math.max(1,view.h*factor));state.layout.viewport=clone(view)})}
$("zoom-in").addEventListener("click",()=>zoom(.8));$("zoom-out").addEventListener("click",()=>zoom(1.25));$("fit").addEventListener("click",fit);
const c=$("canvas");
function coords(e){const pt=c.createSVGPoint();pt.x=e.clientX;pt.y=e.clientY;return pt.matrixTransform(c.getScreenCTM().inverse())}
c.addEventListener("pointerdown",e=>{const g=e.target.closest("[data-node]"),p=coords(e);if(g){const id=g.dataset.node,n=node(id),pos=position(n,state.nodes.indexOf(n));selectNode(id);checkpoint();drag={id,x:p.x,y:p.y,px:pos[0],py:pos[1]}}else{checkpoint();drag={id:null,x:e.clientX,y:e.clientY,px:view.x,py:view.y}}c.setPointerCapture(e.pointerId)});
c.addEventListener("pointermove",e=>{if(!drag)return;if(drag.id){const p=coords(e);state.layout.node_positions[drag.id]=[drag.px+p.x-drag.x,drag.py+p.y-drag.y]}else{const r=c.getBoundingClientRect();view.x=Math.max(-1e9,Math.min(1e9,drag.px-(e.clientX-drag.x)*view.w/r.width));view.y=Math.max(-1e9,Math.min(1e9,drag.py-(e.clientY-drag.y)*view.h/r.height));state.layout.viewport=clone(view)}canvas()});
function endDrag(){if(drag){render();message("Layout changed · unsaved draft");scheduleDraft()}drag=null}
c.addEventListener("pointerup",endDrag);
c.addEventListener("pointercancel",endDrag);
task(async()=>{token=(await request("/api/session")).token;const list=await request("/api/operations");ops=Object.fromEntries(list.map(o=>[o.id,o]));palette();render();await revisions();message("Ready · offline local session")});

let preview=null,activeRun=null,currentSnapshot=null,cursor=0,eventLines=[],polling=false,followJob=null;
function renderExecution(){
  fill($("target-node"),state.nodes.map(n=>({value:n.id,label:n.id})));renderTargetPorts();
  $("targets").replaceChildren(...state.targets.map((t,j)=>button(t.node+":"+t.port+" ×",()=>change(()=>state.targets.splice(j,1)))));
  $("run").disabled=dirty||!preview||preview.revision!==state.revision||preview.signature!==JSON.stringify(planPayload());
}
function renderTargetPorts(){const o=ops[node($("target-node").value)?.operation_id];fill($("target-port"),(o?.outputs||[]).map(p=>({value:p.name,label:p.name+" · "+p.kinds.join("/")})))}
function planPayload(){return {revision:state.revision,targets:state.targets,seed:$("seed").value.trim()||null,settings:{workers:Number($("workers").value),cache:$("no-cache").checked?"off":"on",timeout:Number($("timeout").value)}}}
$("target-node").addEventListener("change",renderTargetPorts);
$("add-target").addEventListener("click",()=>task(async()=>{const t={node:$("target-node").value,port:$("target-port").value};if(!t.node||!t.port)throw Error("Choose an output");if(state.targets.some(x=>x.node===t.node&&x.port===t.port))throw Error("Target already selected");change(()=>state.targets.push(t))}));
for(const id of ["workers","seed","timeout","no-cache"])$(id).addEventListener("change",renderExecution);
$("compile").addEventListener("click",()=>task(async()=>{if(dirty||!state.revision)throw Error("Save the draft before compiling");const p=planPayload();const v=await request("/api/plan",p);preview={...v,signature:JSON.stringify(p)};$("plan-preview").textContent="Plan "+v.plan_id+"\nRevision "+v.revision+"\nClosure: "+v.selection.order.join(" → ")+"\n"+JSON.stringify(v.estimates,null,2);renderExecution();message("Frozen plan compiled; not executed")}));
$("run").addEventListener("click",()=>task(async()=>{const p=planPayload();if(dirty||!preview||preview.signature!==JSON.stringify(p))throw Error("Compile the current saved revision");const j=await request("/api/run",{...p,plan_id:preview.plan_id});followJob=j.id;activeRun=null;$("run-state").textContent="Starting local controller…";if(j.run_id)chooseRun(j.run_id);await poll()}));
function chooseRun(id){if(id===activeRun)return;activeRun=id;cursor=0;eventLines=[];currentSnapshot=null}
let availableRuns=[];
async function refreshRuns(){const rows=await request("/api/runs");availableRuns=rows;fill($("run-select"),rows.map(r=>({value:r.id,label:r.status+" · "+r.id.slice(0,12)})));if(activeRun&&rows.some(r=>r.id===activeRun))$("run-select").value=activeRun;return rows}
$("refresh-runs").addEventListener("click",()=>task(refreshRuns));
$("run-select").addEventListener("change",()=>{followJob=null;chooseRun($("run-select").value);task(poll)});
$("cancel").addEventListener("click",()=>task(async()=>{if(!activeRun)throw Error("No active run");await request("/api/cancel",{run_id:activeRun});message("Cancellation requested; awaiting controller acknowledgement");await poll()}));
$("resume").addEventListener("click",()=>task(async()=>{if(!activeRun)throw Error("No interrupted run");const j=await request("/api/resume",{run_id:activeRun});followJob=j.id;await poll()}));
function showRun(r){
  currentSnapshot=r;$("run-state").textContent=r.status+" · "+r.terminal+"/"+r.total+" terminal logical nodes";$("progress").max=Math.max(1,r.total);$("progress").value=r.terminal;
  $("run-identity").textContent="Run "+r.id+" · Frozen revision "+r.revision+" · Plan "+r.plan_id;
  $("run-summary").textContent="Attempts: "+r.summary.attempts+" · Cache hits: "+r.summary.cache_hits+" · "+Object.entries(r.summary.state_counts).map(([k,v])=>k+": "+v).join(" · ");
  $("cancel").disabled=!["queued","running"].includes(r.status);$("resume").disabled=r.status!=="interrupted";
  $("run-nodes").replaceChildren(...r.nodes.map(n=>{const tr=document.createElement("tr"),out=document.createElement("td");for(const p of n.outputs)out.append(button(p.port+" · "+p.kind+" ["+p.unit+"]",()=>typeof showArtifact==="function"?task(()=>showArtifact(p.digest,0,{run:r.id,node:n.id,port:p.port})):message("Artifact "+p.digest)));if(!n.outputs.length)out.textContent="No committed output";tr.append(text("td",n.id),text("td",n.state),text("td",n.diagnostic||""),out);return tr}));
  $("attempts").replaceChildren(...r.attempts.map(a=>{const tr=document.createElement("tr");tr.append(text("td",a.node),text("td",a.id.slice(0,10)),text("td",a.status),text("td",a.elapsed===null?"—":a.elapsed.toFixed(3)));return tr}));
  for(const e of r.events)eventLines.push(e.seq+" · "+e.kind+" · "+(e.node||"")+" "+e.payload_json);
  if(eventLines.length>200)eventLines=eventLines.slice(-200);cursor=r.cursor;$("events").textContent=eventLines.join("\n");
  if(typeof renderEvidence==="function")renderEvidence();
}
async function poll(){
  if(polling||!token)return;polling=true;
  try{
    const j=await request("/api/job");
    if(j&&j.run_id&&(followJob===j.id||(!activeRun&&["starting","running"].includes(j.state))))chooseRun(j.run_id);
    if(j?.state==="error")message(j.error);
    if(j?.replay&&followJob===j.id)$("bundle-replay-result").textContent="Fresh no-cache replay: "+j.replay.comparison.status+" · reference "+j.replay.reference_run;
    const rows=await refreshRuns();
    if(!activeRun&&rows.length&&!(followJob&&j?.state==="starting"))chooseRun(j?.run_id||rows[0].id);
    if(activeRun){const run=activeRun;$("run-select").value=run;const snapshot=await request("/api/run?id="+encodeURIComponent(run)+"&after="+cursor);if(activeRun===run)showRun(snapshot)}
  }catch(e){message("Run status unavailable: "+e.message)}finally{polling=false}
}
setInterval(poll,500);

let inspected=null,traceTarget=null,artifactRequest=0;
function clearArtifact(){
  inspected=null;traceTarget=null;
  for(const id of ["artifact-head","artifact-rows","lineage-svg"])$(id).replaceChildren();
  for(const id of ["artifact-schema","artifact-text","artifact-page","lineage"])$(id).textContent="";
  const image=$("artifact-image");image.hidden=true;image.removeAttribute("src");
  for(const id of ["trace","artifact-next","artifact-prev"])$(id).disabled=true;
}
async function showArtifact(id,offset=0,target=null){
  const wanted=target||traceTarget,serial=++artifactRequest;
  clearArtifact();$("artifact-id").textContent="Verifying artifact "+id;
  let v;
  try{v=await request("/api/artifact?id="+encodeURIComponent(id)+"&offset="+offset)}
  catch(e){if(serial!==artifactRequest)return;$("artifact-id").textContent="Artifact unavailable: "+e.message+" · Inspect another committed artifact or restore verified bytes.";throw e}
  if(serial!==artifactRequest)return;
  traceTarget=wanted;
  inspected=v;$("artifact-id").textContent="Semantic SHA-256 "+v.semantic_digest+" · raw SHA-256 "+v.raw_digest+" · "+v.size+" bytes";
  $("artifact-schema").textContent=v.schema_json;
  const head=document.createElement("tr");head.append(...v.columns.map(c=>text("th",c)));$("artifact-head").replaceChildren(head);
  $("artifact-rows").replaceChildren(...v.rows.map(row=>{const tr=document.createElement("tr");tr.append(...row.map(cell=>text("td",cell)));return tr}));
  $("artifact-text").textContent=v.text||"";
  const image=$("artifact-image");image.hidden=v.kind!=="image";if(!image.hidden)image.src="/api/image?id="+encodeURIComponent(id);else image.removeAttribute("src");
  $("artifact-page").textContent=v.total?((v.offset+1)+"–"+Math.min(v.offset+v.limit,v.total)+" / "+v.total):"";
  $("artifact-prev").disabled=v.offset===0;$("artifact-next").disabled=v.offset+v.limit>=v.total;$("trace").disabled=!traceTarget;
}
$("artifact-prev").onclick=()=>task(()=>showArtifact(inspected.semantic_digest,Math.max(0,inspected.offset-inspected.limit)));
$("artifact-next").onclick=()=>task(()=>showArtifact(inspected.semantic_digest,inspected.offset+inspected.limit));
$("trace").onclick=()=>task(async()=>{if(!traceTarget)return;const q=new URLSearchParams(traceTarget);const v=await request("/api/lineage?"+q);$("lineage").textContent=v.exact_json;drawLineage(v)});
function renderEvidence(){
  fill($("reference-run"),availableRuns.map(r=>({value:r.id,label:r.status+" · "+r.id.slice(0,12)})));
  $("downloads").replaceChildren(...["zip","html","json"].map(fmt=>{const a=text("a","Download "+fmt.toUpperCase());a.href="/api/download?"+new URLSearchParams({run:activeRun,format:fmt});a.download="aether-evidence."+fmt;return a}));
}
$("compare").onclick=()=>task(async()=>{if(!activeRun||!$("reference-run").value)throw Error("Select both runs");const q=new URLSearchParams({actual:activeRun,reference:$("reference-run").value,atol:$("atol").value,rtol:$("rtol").value});const v=await request("/api/compare?"+q);$("comparison").textContent=v.status+"\n"+v.exact_json;$("comparison-rows").replaceChildren(...v.rows.map(o=>{const tr=document.createElement("tr");tr.append(text("td",o.port),text("td",o.status),text("td",o.mismatches),text("td",o.max_error));return tr}))});

let draftId=crypto.randomUUID().replaceAll("-",""),draftTimers=new Map(),reviewId=null;
function resetDraftSession(){draftId=crypto.randomUUID().replaceAll("-","")}
function scheduleDraft(){
  const snapshot=clone(state),id=draftId;
  clearTimeout(draftTimers.get(id));
  draftTimers.set(id,setTimeout(()=>{draftTimers.delete(id);task(async()=>{await request("/api/draft",{id,project:snapshot});$("draft-status").textContent="Recovery draft saved · "+id})},250));
}
$("draft-refresh").onclick=()=>task(async()=>{const v=await request("/api/drafts");$("draft-list").replaceChildren(...v.map(d=>button(d.graph_id+" · "+d.id.slice(0,10),()=>task(async()=>{if(dirty&&!confirm("Open another recovery draft?"))return;const x=await request("/api/draft?id="+d.id);setState(x.project);dirty=true;draftId=crypto.randomUUID().replaceAll("-","");render();message("Recovered draft; not executed")}))))});
$("restore").onclick=()=>task(async()=>{if(dirty)throw Error("Preserve or save current draft before restore");if(!state.revision)throw Error("Open current revision before restore");setState(await request("/api/restore",{revision:$("restore-revision").value,expected_revision:state.revision}));await revisions()});
async function upload(path,file){if(!file)throw Error("Select local file");const r=await fetch(path,{method:"POST",headers:{"Content-Type":"application/octet-stream","X-Aether-Token":token},body:file});const v=await r.json();if(!r.ok)throw Error(v.error);return v}
$("bundle-review").onclick=()=>task(async()=>{reviewId=null;$("bundle-import").disabled=true;$("bundle-replay").disabled=true;$("bundle-replay-result").textContent="";const v=await upload("/api/bundle/upload",$("bundle-file").files[0]);reviewId=v.review_id;$("bundle-review-result").textContent=JSON.stringify(v.verification,null,2);$("bundle-import").disabled=false;$("bundle-replay").disabled=false});
$("bundle-replay").onclick=()=>task(async()=>{if(!reviewId||!confirm("Execute a fresh no-cache replay of the verified bundle?"))return;const j=await request("/api/bundle/replay",{id:reviewId,fresh_no_cache:true,atol:Number($("atol").value),rtol:Number($("rtol").value)});followJob=j.id;activeRun=null;$("bundle-replay-result").textContent="Fresh replay started";await poll()});
$("bundle-import").onclick=()=>task(async()=>{if(dirty&&!confirm("Open verified bundle as new draft?"))return;const v=await request("/api/bundle/import",{id:reviewId});setState(v.project);dirty=true;render();scheduleDraft();message("Verified bundle imported inertly; not executed")});
$("source-ingest").onclick=()=>task(async()=>{const v=await upload("/api/source/upload",$("source-file").files[0]);let id="source",i=1;while(node(id))id="source_"+(++i);change(()=>state.nodes.push({id,operation_id:"artifact.source",version:"1",parameters_json:'{"ref":'+v.reference_json+'}'}));selectNode(id)});

task(async()=>{const v=await request("/api/gallery");fill($("gallery"),v.map(x=>({value:x.id,label:x.id+" · "+x.title})))});
$("gallery-open").onclick=()=>task(async()=>{if(dirty&&!confirm("Open another inert draft?"))return;setState(await request("/api/gallery/open",{id:$("gallery").value}));dirty=true;render();scheduleDraft();message("Gallery opened; not executed")});

function drawLineage(v){
  const c=$("lineage-svg");c.replaceChildren();
  const levels=new Map(v.nodes.map(n=>[n.id,0]));
  for(let i=0;i<v.nodes.length;i++){let changed=false;for(const e of v.edges){const level=levels.get(e.from_node)+1;if(levels.get(e.to_node)<level){levels.set(e.to_node,level);changed=true}}if(!changed)break}
  const slots=new Map(),positions=new Map();
  for(const n of v.nodes){const l=levels.get(n.id),row=slots.get(l)||0;slots.set(l,row+1);positions.set(n.id,[20+l*200,20+row*80])}
  const width=Math.max(360,...[...positions.values()].map(p=>p[0]+185)),height=Math.max(120,...[...positions.values()].map(p=>p[1]+70));
  c.setAttribute("viewBox","0 0 "+width+" "+height);
  for(const e of v.edges){const [x,y]=positions.get(e.from_node),[u,w]=positions.get(e.to_node);const path=svg("path",{d:"M "+(x+165)+" "+(y+28)+" L "+u+" "+(w+28),class:"edge-line"});path.append(svg("title",{},e.from_node+":"+e.from_port+" → "+e.to_node+":"+e.to_port));c.append(path)}
  for(const n of v.nodes){const [x,y]=positions.get(n.id);const g=svg("g",{transform:"translate("+x+" "+y+")","data-lineage-node":n.id});g.append(svg("rect",{width:165,height:58,rx:5,class:"node-rect"}),svg("text",{x:8,y:17,class:"node-label"},n.id.slice(0,20)),svg("text",{x:8,y:33,class:"node-op"},n.operation.slice(0,24)),svg("text",{x:8,y:48,class:"port-label"},n.state+(n.cache_origin?" · reused":"")));g.append(svg("title",{},n.id+" — "+n.operation+" — "+n.state));c.append(g)}
}
