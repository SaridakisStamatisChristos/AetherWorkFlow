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
function change(fn){checkpoint();fn();render();message("Unsaved draft")}
function setState(v){state=v;selected=null;undo=[];redo=[];dirty=false;view={x:0,y:0,w:900,h:550};render();message(state.revision?"Opened "+state.revision:"Inert draft; not executed")}
function option(value,label){const e=document.createElement("option");e.value=value;e.textContent=label??value;return e}
function fill(el,values){const prev=el.value;el.replaceChildren(...values.map(v=>option(v.value,v.label)));if(values.some(v=>v.value===prev))el.value=prev}
function palette(){
  const q=$("search").value.toLowerCase();fill($("operation"),Object.keys(ops).filter(k=>k.includes(q)).map(k=>({value:k,label:k})));help()
}
function help(){const o=ops[$("operation").value];$("op-help").textContent=o?"Inputs: "+o.inputs.map(p=>p.name+" ("+p.kinds.join("/")+")").join(", ")+" · Outputs: "+o.outputs.map(p=>p.name+" ("+p.kinds.join("/")+")").join(", ")+" · "+o.purity:""}
function node(id){return state.nodes.find(n=>n.id===id)}
function selectNode(id){selected=id;render();const n=node(id);$("parameters").value=n?n.parameters_json:"";task(fields)}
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
    g.append(svg("rect",{width:210,height:94,rx:7,class:"node-rect"+(selected===n.id?" selected":"")}),svg("text",{x:10,y:20,class:"node-label"},n.id.slice(0,25)),svg("text",{x:10,y:38,class:"node-op"},n.operation_id.slice(0,31)));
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
    tr.append(text("td",n.id),text("td",n.operation_id),actions);return tr});
  $("nodes").replaceChildren(...rows);
  $("edges").replaceChildren(...state.edges.map((e,j)=>{const tr=document.createElement("tr"),a=document.createElement("td");a.append(button("Disconnect",()=>change(()=>state.edges.splice(j,1))));tr.append(text("td",e.from_node+":"+e.from_port),text("td",e.to_node+":"+e.to_port),a);return tr}));
  $("selected").textContent=selected?"Editing "+selected:"Select a node.";renderPorts();canvas();
  if(typeof renderExecution==="function")renderExecution();
}
function fit(){const ps=state.nodes.map(position);view={x:0,y:0,w:Math.max(900,...ps.map(p=>p[0]+250)),h:Math.max(550,...ps.map(p=>p[1]+130))};canvas()}
async function validate(){const v=await request("/api/validate",payload());$("diagnostics").replaceChildren(...v.diagnostics.map(d=>text("li",d.path+" · "+d.message)));$("validation-summary").textContent=v.diagnostics.length?v.diagnostics.length+" diagnostic(s)":"Graph structurally valid";$("schemas").textContent=v.outputs_json;$("order").textContent=v.order.join(" → ");return v}
async function save(){const v=await request("/api/save",payload());state.revision=v.revision;dirty=false;render();message("Saved revision "+v.revision);await revisions()}
async function revisions(){const list=await request("/api/revisions");$("revisions").replaceChildren(...list.map(r=>button(r.graph_id+" · "+r.id.slice(0,10),()=>task(async()=>{if(dirty&&!confirm("Discard unsaved draft?"))return;setState(await request("/api/revision?id="+encodeURIComponent(r.id)))}))))}
$("search").addEventListener("input",palette);$("operation").addEventListener("change",help);
$("graph-id").addEventListener("change",()=>change(()=>{state.graph_id=$("graph-id").value;state.revision=null}));
$("add-node").addEventListener("click",()=>task(async()=>{const id=$("node-id").value,operation_id=$("operation").value;if(!/^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(id)||node(id)||!ops[operation_id])throw Error("Choose a unique valid node ID and registered operation");const s=ops[operation_id].parameters,defaults={};for(const [k,v] of Object.entries(s.properties||{}))if(Object.hasOwn(v,"default"))defaults[k]=v.default;change(()=>state.nodes.push({id,operation_id,version:"1",parameters_json:JSON.stringify(defaults)}));selectNode(id)}));
$("apply-params").addEventListener("click",()=>task(async()=>{if(!node(selected))throw Error("Select a node");const raw=$("parameters").value;change(()=>node(selected).parameters_json=raw);await validate();await fields()}));
$("refresh-fields").addEventListener("click",()=>task(fields));$("apply-fields").addEventListener("click",()=>{const values=[...$("param-fields").querySelectorAll("input[data-field]")].filter(e=>e.value.trim()!=="");$("parameters").value="{"+values.map(e=>JSON.stringify(e.dataset.field)+":"+e.value).join(",")+"}";$("apply-params").click()});
for(const id of ["from-node","to-node"])$(id).addEventListener("change",renderPorts);
$("connect").addEventListener("click",()=>task(async()=>{const e={from_node:$("from-node").value,from_port:$("from-port").value,to_node:$("to-node").value,to_port:$("to-port").value};if(Object.values(e).some(v=>!v))throw Error("Select all ports");change(()=>state.edges.push(e));await validate()}));
$("validate").addEventListener("click",()=>task(validate));$("save").addEventListener("click",()=>task(save));
$("load").addEventListener("click",()=>task(async()=>{const id=$("revision-id").value;if(dirty&&!confirm("Discard unsaved draft?"))return;setState(await request("/api/revision?id="+encodeURIComponent(id)))}));
$("new").addEventListener("click",()=>{if(!dirty||confirm("Discard unsaved draft?"))setState(empty())});
$("undo").addEventListener("click",()=>{if(!undo.length)return;redo.push(clone(state));state=undo.pop();selected=null;dirty=true;render();message("Undo · unsaved draft")});
$("redo").addEventListener("click",()=>{if(!redo.length)return;undo.push(clone(state));state=redo.pop();selected=null;dirty=true;render();message("Redo · unsaved draft")});
$("refresh-revisions").addEventListener("click",()=>task(revisions));
$("file-open").addEventListener("change",()=>task(async()=>{const f=$("file-open").files[0];if(!f)return;if(f.size>2*1024*1024)throw Error("Workflow size limit");if(dirty&&!confirm("Discard unsaved draft?"))return;setState(await request("/api/open",{workflow_json:await f.text()}));dirty=true;message("Imported inert draft; not executed")}));
$("zoom-in").addEventListener("click",()=>{view.w*=.8;view.h*=.8;canvas()});$("zoom-out").addEventListener("click",()=>{view.w*=1.25;view.h*=1.25;canvas()});$("fit").addEventListener("click",fit);
const c=$("canvas");
function coords(e){const pt=c.createSVGPoint();pt.x=e.clientX;pt.y=e.clientY;return pt.matrixTransform(c.getScreenCTM().inverse())}
c.addEventListener("pointerdown",e=>{const g=e.target.closest("[data-node]"),p=coords(e);if(g){const id=g.dataset.node,n=node(id),pos=position(n,state.nodes.indexOf(n));selectNode(id);checkpoint();drag={id,x:p.x,y:p.y,px:pos[0],py:pos[1]}}else drag={id:null,x:e.clientX,y:e.clientY,px:view.x,py:view.y};c.setPointerCapture(e.pointerId)});
c.addEventListener("pointermove",e=>{if(!drag)return;if(drag.id){const p=coords(e);state.layout.node_positions[drag.id]=[drag.px+p.x-drag.x,drag.py+p.y-drag.y]}else{const r=c.getBoundingClientRect();view.x=drag.px-(e.clientX-drag.x)*view.w/r.width;view.y=drag.py-(e.clientY-drag.y)*view.h/r.height}canvas()});
c.addEventListener("pointerup",()=>{if(drag?.id){render();message("Layout changed · unsaved draft")}drag=null});
c.addEventListener("pointercancel",()=>{drag=null});
task(async()=>{token=(await request("/api/session")).token;const list=await request("/api/operations");ops=Object.fromEntries(list.map(o=>[o.id,o]));palette();render();await revisions();message("Ready · offline local session")});
