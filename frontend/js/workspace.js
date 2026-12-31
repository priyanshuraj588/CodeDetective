"use strict";
const demo = "examples/buggy-demo-repository";
const symptom = "Why does discount_total(200, 10) return 190 instead of 180?";

document.addEventListener("DOMContentLoaded", () => {
    $("menu").onclick = () => {
        document.body.classList.toggle("compact");
        if (cy && !cy.destroyed()) cy.resize().fit(undefined, 28);
    };
    $("quick").onclick = () => {
        show("Search");
        $("term")?.focus();
    };
    document.addEventListener("keydown", e => {
        if ((e.ctrlKey || e.metaKey) && e.key === "k" && !$("modal").open) {
            e.preventDefault();
            $("quick").click()
        }
    })
});

function systemRow() {
    return `<div class="health">${icon("activity")} ${repos.length} indexed · ${health.jobs} active jobs
        <span>${health.available?"● Local AI online":"Offline mode"}</span>
        <span>Sandbox ${health.sandbox?"enabled":"off"}</span>
        ${repo.source===demo ? btn("Explore pricing.py →","source","pricing.py") : btn("Browse files →","page","Explorer")}</div>`
}
function settingsView() {
    render(`<section class="panel"><h2>Local services</h2>
        ${row("Model",tag(health.model)+" "+(health.available?"available":"offline"))}
        ${row("Embeddings",health.semantic_configured?"Local model configured · check search channels":"Off · keyword and graph available")}
        ${row("FAISS",health.faiss_installed?"Installed":"Unavailable")}
        ${row("Sandbox",btn("Check availability","page","Sandbox"))}
        ${row("Free storage",health.disk_free_mib+" MiB")}
        ${row("Index limit",health.max_files+" files")}
        ${row("Saved repositories",btn("Manage indexes","page","Repositories"))}
        <p>Configuration is read at startup from .env. Refresh the dashboard after changing local services.</p></section>`)
}
async function explorer(path) {
    const files = g.nodes.filter(n=>n.kind==="module").map(n=>n.path).sort();
    render(`<section class="browser"><div class="panel"><h2>Indexed files</h2><input id="filter" type="search" aria-label="Filter paths" placeholder="Filter paths"><div id="paths"></div></div><div class="panel" id="sourceView">Select a file</div></section>`);
    function filter(){
        const matches=files.filter(f=>f.toLowerCase().includes($("filter").value.toLowerCase()));
        $("paths").innerHTML = list(matches.slice(0,200), f=>row(btn(f,"source",f)))+(matches.length>200?"Showing 200 · refine the filter":"")
    }
    $("filter").oninput=filter;
    filter();
    path ||= files[0];
    if (!path) return;
    const file=await api(base()+"/source?path="+encodeURIComponent(path));
    if (page!=="Explorer") return;
    if (file.head!==repo.head) return notice("Index changed. Refresh before browsing.");
    $("sourceView").innerHTML=`<h2>${icon("file-code-2")}${esc(path)}</h2>${row(tag("Indexed snapshot"),btn("Trace file","impact",path))}
        ${block(file.body)}<small>SHA-256 · ${esc(file.digest)}</small><hr><h2>Definitions</h2>
        ${list(g.nodes.filter(n=>n.path===path).slice(0,200),n=>row(btn(n.id,"focus",n.id),tag(n.kind+" · "+n.start+"–"+n.end)))}
        ${btn("Investigate →","page","Investigate")}`;
    if (file.body.length<50000) hljs.highlightElement($("sourceView").querySelector("code"));
    icons()
}

function dna(focus) {
    if (!g.nodes.length) return render("<p>No indexed symbols.</p>");
    render(`<section class="panel"><form id="graphFilter" class="actions"><input type="text" id="symbol" aria-label="Find symbol" placeholder="Find a symbol or path" list="symbols" value="${esc(focus)}"><datalist id="symbols">${g.nodes.slice(0,500).map(n=>`<option value="${esc(n.id)}"></option>`).join("")}</datalist><button>Neighborhood</button>${btn("Reset","page","Code DNA","secondary")}</form>
        <small id="legend"></small><div id="network"></div><div id="details"></div><details><summary>Relationships · first 500</summary><div id="edges"></div></details></section>`);
    function detail(id) {
        const n=g.nodes.find(n=>n.id===id);
        if (!n) return;
        $("details").innerHTML=row(tag(n.kind)+" "+esc(id),btn(n.path+":"+n.start,"source",n.path)+" "+btn("Trace impact","impact",id))+
            esc((n.decorators||[]).join(" ")+" "+(n.parameters||""))
    }
    function update(q){
        const match=g.nodes.find(n=>n.id===q)||g.nodes.find(n=>(n.id+" "+n.path).toLowerCase().includes(q.toLowerCase()));
        const links=q?g.edges.filter(e=>e.source===match?.id||e.target===match?.id):g.edges;
        const ids=new Set(links.flatMap(e=>[e.source,e.target]));
        const nodes=(q?g.nodes.filter(n=>n===match||ids.has(n.id)):g.nodes).slice(0,120);
        $("edges").innerHTML=list(links.slice(0,500),e=>row(btn(e.source,"focus",e.source)+" → "+esc(e.target),tag(e.type+(e.resolved?"":" ?"))));
        $("details").innerHTML="";
        cy?.destroy();
        $("network").hidden=!nodes.length;
        if (!nodes.length) {
            $("legend").textContent="No matching symbols.";
            return
        }
        draw(nodes.map(n=>[n.id,n.kind]),links.filter(e=>e.resolved).map(e=>[e.source,e.target,e.type]),detail);
        $("legend").textContent=nodes.length+" / "+g.nodes.length+" nodes · "+cy.edges().length+" / "+g.edges.length+" links · "+repo.meta.unresolved+" unresolved · Teal modules · Violet definitions · Arrows point to targets";
        if (match) detail(match.id)
    }
    $("graphFilter").onsubmit=e=>{e.preventDefault();update($("symbol").value.trim())};
    $("graphFilter").querySelector(".secondary").type="button";
    update(focus)
}
function impactGraph(a,target) {
    const selected=g.nodes.find(n=>n.path===target)?.id||target;
    const nodes=new Map([[selected,"source"]]), edges=[];
    for (const n of a.affected.slice(0,100)) {
        const parent=n.trace.at(-2);
        nodes.set(parent,parent===n.trace[0]?"source":"indirect");
        nodes.set(n.id,n.distance===1?"direct":"indirect");
        edges.push([parent,n.id,"impact"])
    }
    draw([...nodes],edges,id=>show("Code DNA",id));
    $("network").insertAdjacentHTML("afterend","<small>Teal starting points · Violet potential impact · First 100 paths in graph, 300 in list</small>")
}

function reviewPanel(r) {
    const v=r.review;
    if (!v?.target) return "";
    return `<section class="panel"><h2>${icon("git-compare")} Counterfactuals ${tag("Predictions")}</h2>
        <div class="grid">${v.alternatives.map(a=>`<article><h3>${esc(a.cause)}</h3><p>${esc(a.change)}</p>${esc(a.expected)}<p>${esc(a.support)}</p><small>${esc(a.against)}</small></article>`).join("")}</div>
        <hr><h2>Proof Before Patch ${tag(v.status)}</h2>
        ${row(btn(v.citation,"cite",v.citation)+" "+esc(v.path),esc(r.affected.affected?.length)+" potentially affected symbols")}
        ${v.diff?block(v.diff,"diff")+"Only the pinned pricing fixture is eligible. "+btn("Compare correction","sandbox","pricing-comparison")+" · "+btn("Test fractional input","sandbox","pricing-counterfactual")+" · "+btn("Bisect fixture","sandbox","pricing-bisect")+'<details><summary>Current sandbox history for these source bytes</summary><p>Independent runs matched by SHA-256. The archived report remains unchanged.</p><div id="trialHistory"></div></details>' :"Static review only. Imported code and model proposals cannot run."}
        <details><summary>Regression skeleton · review before use</summary>${block(v.skeleton)}</details>
        <details><summary>Investigation steps</summary>${(r.actions||[]).map(esc).join(" → ")}</details></section>`
}
async function archive() {
    const rs=await api(base()+"/replay");
    if(page!=="Replay") return;
    const options=rs.map(r=>`<option value="${r.id}">#${r.id} · ${esc(r.issue)}</option>`).join("");
    render(`<section class="panel">${replayRows(rs)}${rs.length>1?`<form id="comparison" class="actions"><select aria-label="First report">${options}</select><select aria-label="Second report">${options}</select><button>Compare</button></form><div class="grid" id="comparisonResult"></div>`:""}</section>`);
    if (rs.length<2) return;
    const form=$("comparison");
    form.elements[1].selectedIndex=1;
    form.onsubmit=async e=>{
        e.preventDefault();
        const reports=await Promise.all([...form.querySelectorAll("select")].map(s=>api("/reports/"+s.value)));
        if(page==="Replay") $("comparisonResult").innerHTML=reports.map(r=>`<article>${tag(r.mode)} ${tag(r.status)}<p>${esc(r.commit_hash)}</p>${list(r.findings,h=>row(esc(h.hypothesis),tag(h.score)))}</article>`).join("")
    }
}
