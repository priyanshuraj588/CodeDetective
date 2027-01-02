"use strict";
const $ = id => document.getElementById(id),
    esc = x => String(x ?? "").replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";"),
    icon = n => `<i data-lucide="${n}"></i>`,
    icons = () => lucide.createIcons(),
    btn = (name, action, value = "", cls = "link") => `<button type="button" class="${cls}" data-action="${action}" data-value="${esc(value)}">${esc(name)}</button>`,
    block = (body, lang = "python") => `<pre><code class="language-${lang}">${esc(body)}</code></pre>`,
    tag = x => `<span class="tag">${esc(x)}</span>`,
    row = (a, b = "") => `<div class="rowitem"><span>${a}</span><span>${b}</span></div>`,
    list = (xs, fn, msg = "No results") => xs.map(fn).join("") || `<p>${msg}</p>`;
const pages = {
    "Overview": "layout-dashboard",
    "Investigate": "scan-search",
    "Code DNA": "network",
    "Blast radius": "radar",
    "Explorer": "files",
    "Search": "search",
    "Git history": "git-commit-horizontal",
    "Static analysis": "list-checks",
    "Replay": "history",
    "Repositories": "folder-git-2",
    "Contribute": "compass",
    "Sandbox": "shield-check",
    "Settings": "settings"
};
let repos = [],
    repo, g, health, cy, chart, page = "Overview",
    busy = false;
$("nav").innerHTML = Object.entries(pages).map(([p, i], k) => ([0, 2, 8].includes(k) ? `<small>${({0:"Workspace",2:"Analysis",8:"Library"})[k]}</small>` : "") + `<button data-action="page" data-value="${p}">${icon(i)}${p}</button>`).join("");

function notice(s) {
    $("notice").hidden = !s;
    $("notice").textContent = s
}
window.onunhandledrejection = e => notice(e.reason.message);
async function api(path, data, method = data ? "POST" : "GET", metadata) {
    const res = await fetch("/api" + path, {
        method,
        headers: {
            "Content-Type": "application/json",
            "X-CodeDetective": "1"
        },
        body: JSON.stringify(data)
    });
    if (!res.ok) {
        let error = await res.json().catch(() => ({}));
        throw Error(typeof error.detail === "string" ? error.detail : "Request failed. Check your input.")
    }
    if(metadata) metadata.total=Number(res.headers.get("X-Total-Count"));
    return res.json()
}
const base = () => "/repositories/" + repo.id;
async function init(id) {
    [repos, health] = await Promise.all([api("/repositories"), api("/health")]);
    $("mode").textContent = health.available ? "Local AI available" : "Deterministic mode";
    $("folders").innerHTML = health.approved.map(p => `<option value="${esc(p)}"></option>`).join("");
    $("choices").innerHTML = health.approved.map(p => btn(p, "fill", p)).join(" ");
    repo = repos.find(r => r.id == id) || repos[0];
    $("repo").innerHTML = repos.map(r => `<option value="${r.id}">${esc(r.source.split("/").pop())}</option>`).join("") || "<option>No repository</option>";
    if (repo) {
        $("repo").value = repo.id;
        g = await api(base() + "/graph")
    }
    $("revision").textContent = repo?.head.slice(0, 12) || "";
    await show("Overview")
}
$("repo").onchange = e => init(e.target.value);
$("add").onclick = () => $("modal").showModal();
$("close").onclick = () => $("modal").close();
$("importForm").onsubmit = e => {
    e.preventDefault();
    $("modal").close();
    job("/repositories", {
        source: $("source").value.trim()
    })
};
async function job(path, data) {
    if (busy) return notice("A job is already in progress.");
    busy = true;
    try {
        const {
            job: id
        } = await api(path, data);
        const events = new EventSource("/api/jobs/" + id + "/events");
        const update = j => {
            notice(j.message || j.status);
            if (["running", "queued"].includes(j.status)) {
                $("notice").insertAdjacentHTML("beforeend", btn("Cancel", "cancel", id, "secondary"));
                return false
            }
            return true
        };
        const result = await new Promise((resolve, reject) => {
            events.onerror = async () => {
                events.close();
                // Poll only the existing job. Never repeat an approved submission.
                try {
                    for (let i = 0; i < 240; i++) {
                        const record = await api("/jobs/" + id);
                        const state = {...record.result, status:record.status};
                        if (update(state)) return resolve(state);
                        await new Promise(done => setTimeout(done, 1000))
                    }
                    reject(Error("Progress timed out. Check saved records before resubmitting."))
                } catch {
                    reject(Error("Lost contact with job #" + id + ". Check saved records after reconnecting."))
                }
            };
            events.onmessage = e => {
                const state = JSON.parse(e.data);
                if (update(state)) {
                    events.close();
                    resolve(state)
                }
            }
        });
        if (path === "/sandbox/runs") {
            notice(result.comparison || (result.outcome === "failed" ? "Demo assertion failed · Cleanup " + result.cleanup :
                "Sandbox · " + (result.outcome || result.status)));
            if (page === "Sandbox") await showSandbox()
        } else if (result.status === "done") {
            notice("");
            if (result.repository) await init(result.repository);
            else await report(result.investigation)
        }
    } finally {
        busy = false
    }
}

function render(html) {
    $("view").innerHTML = html;
    document.querySelectorAll("pre code").forEach(el => hljs.highlightElement(el));
    icons()
}
const art = `<svg viewBox="0 0 400 190" aria-hidden="true"><defs><pattern id="dots" width="15" height="15" patternUnits="userSpaceOnUse"><circle cx="5" cy="5" r="1" fill="#ffffff35"/></pattern></defs><rect width="400" height="190" fill="url(#dots)"/><g stroke="#afa1ff" stroke-width="1.5" fill="none"><path d="M55 52 H114 L155 93 H220 L280 33 H350 M95 157 L158 94 M220 94 L270 144 H360 M316 97 H260 L219 94"/><circle cx="195" cy="89" r="68" stroke-dasharray="4 6"/><circle cx="195" cy="89" r="48" fill="#5640af" stroke="#dedaff" stroke-width="6"/><path d="M231 123l40 40" stroke="#fff" stroke-width="12" stroke-linecap="round"/><path d="M181 77l-13 12 13 12m26-24 13 12-13 12m-7-31-11 38" stroke="#fff" stroke-width="4"/></g>${[[55,52],[95,157],[350,33],[360,144],[316,97]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="7" fill="#66ead0" stroke="#5446a5" stroke-width="3"/>`).join("")}</svg>`;
const hero = (title, body, action) => `<div class="hero">${art}<h2>${title}</h2><p>${body}</p>${action}</div>`;
const replayRows = rs => list(rs, r => row(btn("#"+r.id+" · "+r.issue, "report", r.id), tag(r.status)), "No investigations saved yet. Start with a symptom or traceback.");
async function show(p, value = "") {
    page = p;
    render('<p role="status">Loading workspace…</p>');
    cy?.destroy();
    chart?.destroy();
    $("title").textContent = p;
    $("tools").innerHTML = "";
    document.querySelectorAll("nav button").forEach(b => b.classList.toggle("active", b.dataset.value === p));
    if (p === "Sandbox") return showSandbox(value);
    if (p === "Settings") return settingsView();
    if (!repo) return render(hero("Investigate. Trace. Verify.", "Import a Python repository to explore its dependencies and trace bugs locally.", btn("Import repository", "add", "", "primary")) + `<div class="panel mt-3"><h2>Approved folders</h2>${list(health.approved,f=>row(esc(f),btn("Index folder","index",f)))}</div>`);
    const m = repo.meta;
    if (g.reindex_required && !["Overview","Repositories","Replay"].includes(p)) return render(btn("Re-index to apply current filtering", "index", repo.source, "primary"));
    if (p === "Overview") {
        const summary={};
        const rs = await api(base() + "/replay?limit=5",undefined,"GET",summary);
        if (page!==p) return;
        $("tools").innerHTML = btn("Re-index", "index", repo.source, "secondary");
        render(hero("Investigate a bug", "Trace symptoms through your code and inspect the evidence behind each lead.", btn("Start investigation →", "page", "Investigate", "primary")) + systemRow() + guidedSteps() +
            `<div class="stats">${[["file-code-2","Python files",m.files],["braces","Symbols",m.symbols],["workflow","Relationships",m.edges],["triangle-alert","Diagnostics",m.issues]].map(([i,t,v])=>`<div class="stat"><span class="tile">${icon(i)}</span>${t}<strong>${v}</strong></div>`).join("")}</div>
 <div class="grid"><div class="panel"><h2>${icon("history")} Recent investigations · ${summary.total}</h2>${replayRows(rs.slice(0,5))}${btn("View all →","page","Replay")}</div><div class="panel"><h2>${icon("network")} Code structure</h2><small>${g.nodes.filter(n=>["method","function"].includes(n.kind)).length} functions and methods · ${g.nodes.filter(n=>n.kind==="class").length} classes</small><div class="chart"><canvas id="chart"></canvas></div></div></div>`);
        if (g.reindex_required) $("view").insertAdjacentHTML("afterbegin", "<p>Re-index to apply the current source filtering policy.</p>");
        if (m.scan_diagnostics?.length) $("view").insertAdjacentHTML("beforeend",
            `<details class="panel"><summary>Source filtering (${m.scan_diagnostics.length})</summary>${m.scan_diagnostics.map(d=>row(esc(d.path),tag(d.action)+" "+esc(d.reason))).join("")}</details>`);
        if (page !== p) return;
        const counts = {};
        g.nodes.forEach(n => counts[n.kind] = (counts[n.kind] || 0) + 1);
        chart = new Chart($("chart"), {
            type: "doughnut",
            data: {
                labels: Object.keys(counts),
                datasets: [{
                    data: Object.values(counts),
                    backgroundColor: ["#7154e6", "#37baa4", "#f7ac58", "#6197fa"]
                }]
            },
            options: {
                animation: false,
                cutout: "70%",
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: "right",
                        labels: {
                            color: "#c6d2e3", usePointStyle: true,
                            padding: 20
                        }
                    }
                }
            }
        })
    }
    if (p === "Repositories") render(`<div class="panel">${repos.map(r=>row(esc(r.source),btn("Open","open",r.id)+btn("Delete","remove",r.id,"secondary danger"))).join("")}</div>`);
    if (p === "Replay") await archive();
    if (p === "Contribute") {
        render(`<form class="panel" id="navigate"><h2>Contribution navigator</h2><textarea id="issue" minlength="2" required placeholder="Describe an issue or paste a public GitHub issue URL"></textarea><p>Issue links contact GitHub. Descriptions are analyzed locally.</p><button>Build reading plan</button></form><div id="details"></div>`);
        $("navigate").onsubmit = async e => {
            e.preventDefault();
            const r = await api(base() + "/navigate", {
                issue: $("issue").value
            });
            $("details").innerHTML = `<div class="panel"><h2>Suggested reading order</h2>${list(r.reading,n=>row(btn(n.id,"impact",n.id),tag(n.kind+" · "+n.path+":"+n.start)))}<hr>${radar(r.tests)}<hr><ol>${r.steps.map(x=>"<li>"+esc(x)+"</li>").join("")}</ol></div>`
        }
    }
    if (p === "Investigate") {
        render(`<form class="panel" id="issueForm"><h2>Describe the failure</h2><textarea id="issue" required minlength="2" maxlength="12000" placeholder="What happened? Include expected behavior, stack traces or logs. Remove secrets first."></textarea><label><input type="checkbox" id="ai" ${health.available?"":"disabled"}> Use local AI · ${esc(health.model)} ${health.available?"":"(unavailable)"}</label><p>Source references are checked against the index. No repository code will run.</p><button>Investigate</button></form>`);
        if (repo.source === demo) $("issue").value = symptom;
        $("issueForm").onsubmit = e => {
            e.preventDefault();
            job(base() + "/investigations", {
                issue: $("issue").value,
                ai: $("ai").checked
            })
        }
    }
    if (p === "Static analysis") render(`<div class="panel"><h2>Ruff diagnostics</h2>${list(g.issues,i=>row(tag(i.code)+esc(i.message),esc(i.path+":"+i.line)),"No Ruff diagnostics in indexed files.")}</div>`);
    if (p === "Search") {
        render(`<form class="panel actions" id="search"><input id="term" type="text" placeholder="Search functions, classes and source" required maxlength="4000"><select aria-label="Retrieval mode" id="retrieval"><option value="hybrid">Hybrid</option><option value="keyword">Keyword</option><option value="semantic" ${health.semantic_configured?"":"disabled"}>Semantic ${health.semantic_configured?"":"· local encoder unavailable"}</option></select><button>Search</button></form><div id="details"></div>`);
        $("search").onsubmit = async e => {
            e.preventDefault();
            $("details").textContent="Searching local index…";
            const hits = await api(base() + "/search?mode="+$("retrieval").value+"&q=" + encodeURIComponent($("term").value)).catch(error=>{
                if (page===p) $("details").textContent="Search unavailable. Check the model or try keyword mode.";
                throw error
            });
            if (page!==p) return;
            $("details").innerHTML = list(hits, n => `<div class="panel mb-3">${row(btn(n.id,"impact",n.id),btn(n.path+":"+n.start,"source",n.path))}${tag(n.channels.join(" · "))}${block(n.excerpt)}</div>`);
            document.querySelectorAll("pre code").forEach(el => hljs.highlightElement(el))
        }
    }
    if (p === "Code DNA") dna(value);
    if (p === "Explorer") await explorer(value);

    if (p === "Blast radius" || p === "Git history") await explore(p, value)
}

function draw(nodes, edges, click) {
    const ids = new Set([...new Set(nodes.map(n => n[0]))].slice(0,120));
    if (!$("network").previousElementSibling?.classList.contains("fit")) $("network").insertAdjacentHTML("beforebegin",'<div class="fit">'+btn("Fit graph","fit","","secondary")+'</div>');
    cy?.destroy();
    cy = cytoscape({
        container: $("network"),
        elements: [...Array.from(new Map(nodes)).slice(0,120).map(([id, kind]) => ({
            data: {
                id,
                kind
            }
        })), ...edges.filter(([a, b]) => ids.has(a) && ids.has(b)).slice(0,300).map(([source, target, type]) => ({
            data: {
                source,
                target,
                type
            }
        }))],
        style: [{
                selector: "node",
                style: {
                    label: "data(id)",
                    color: "#e5edfa",
                    "font-size": 11,
                    "background-color": "#9281ff",
                    "text-margin-y": -6
                }
            },
            {
                selector: 'node[kind="module"],node[kind="source"]',
                style: {
                    "background-color": "#18af95"
                }
            },
            {
                selector: "edge",
                style: {
                    width: 1.5,
                    "curve-style": "bezier",
                    "target-arrow-shape": "triangle",
                    "line-color": "#647793",
                    "target-arrow-color": "#647793",
                    label: "data(type)",
                    "font-size": 8,
                    color: "#bfcbdf",
                    "text-background-color": "#131e30",
                    "text-background-opacity": 1
                }
            },
            {
                selector: 'edge[type="static"], edge[type="related"], edge[type="suggests"]',
                style: {"line-style":"dashed"}
            },
            {
                selector: 'node[kind="patch"], node[kind="lead"], node[kind="masked"]',
                style: {"background-color":"#efa957"}
            },
            {
                selector: 'node[kind="verified"]',
                style: {"background-color":"#38c6b0"}
            },
            {
                selector: ":selected",
                style: {
                    "background-color": "#ed903c"
                }
            }
        ],
        layout: {
            name: "breadthfirst",
            directed: true,
            spacingFactor: 1.15,
            padding: 25
        }
    });
    cy.on("tap", "node", e => click(e.target.id()))
}

function radar(tests) {
    return "<h2>Regression test radar</h2>" + list(tests, t => row(esc(t.path), esc(t.reasons.join(", "))), "No test links found. Other tests may still be relevant.")
}
async function explore(p, value) {
    const impact = p === "Blast radius";
    const folder=!impact && repo.head.startsWith("snapshot-");
    if (folder && repo.source!==demo) return render('<div class="panel">This folder snapshot has no Git history. Import an approved Git repository to see commit diffs and blame.</div>');
    const selectedRepo=repo;
    const fixture=folder?await api("/demo/history"):null;
    if (page!==p || repo!==selectedRepo) return;
    const timeline=fixture?.commits || g.commits;
    const opts = fixture ? ["pricing.py"] : impact ? [...g.nodes.map(n => n.id),...g.nodes.filter(n=>n.kind==="module").map(n=>n.path)] : g.nodes.filter(n => n.kind === "module").map(n => n.path);
    const intro=fixture ? `<section class="panel"><h2>Pricing timeline ${tag("Synthetic fixture")}</h2>
      <p>This separate five-commit Git history illustrates the pricing change. The indexed folder has no commits. Review source differences without running code.</p>
      ${btn("Review bisection authorization","sandbox","pricing-bisect")}</section>` : "";
    render(intro+`<div class="panel"><form class="actions" id="trace"><select aria-label="Target" id="target">${opts.map(o=>`<option>${esc(o)}</option>`).join("")}</select>${impact?'Depth <input type="number" id="depth" min="1" max="12" value="4">':""}<button>${impact?"Trace impact":"Inspect file"}</button></form><div id="details"></div></div>`);
    if (value) $("target").value = value;
    else if (impact && opts.includes("pricing.discount_total")) $("target").value = "pricing.discount_total";
    if (!impact) $("trace").insertAdjacentHTML("beforeend",'<select id="compare" aria-label="Compare from revision"></select>');
    function revisions(){
        if (!impact) $("compare").innerHTML = '<option value="">Compare with parent</option>'+timeline.filter(c=>fixture||c.files.includes($("target").value)).map(c=>`<option value="${esc(c.hash)}">From ${esc(c.hash.slice(0,8))} · ${esc(c.message)}</option>`).join("");
    }
    revisions();
    if(fixture) $("compare").value=timeline.at(-1).hash;
    let request=0;
    $("target").onchange = () => { revisions(); $("details").replaceChildren() };
    async function trace(rev = "") {
        const serial=++request;
        const v = encodeURIComponent($("target").value);
        const result=$("details");
        result.textContent="Loading analysis…";
        if (impact) {
            const a = await api(base() + "/impact?target=" + v + "&depth=" + $("depth").value);
            if (serial!==request||!result.isConnected||encodeURIComponent($("target").value)!==v) return;
            $("details").innerHTML = `<h2>${a.direct} direct · ${a.affected.length-a.direct} indirect</h2><p>${esc(a.limitations)}</p>${tag(a.classification)} <small>Local 0 · Linked 1–9 · Broad 10+ reachable symbols</small><div id="network"></div><p>${esc(a.files.join(" · "))}</p>${a.affected.slice(0,300).map(n=>row(btn(n.trace.join(" ← "),"source",n.path),tag(n.routes?.join(", ")||n.kind))).join("")}<hr>${radar(a.tests)}`
            impactGraph(a,$("target").value)
        } else {
            const endpoint=fixture?"/demo/history?":base()+"/history?path="+v+"&";
            const a = await api(endpoint+"revision=" + rev + "&base="+$("compare").value);
            if (serial!==request||!result.isConnected||encodeURIComponent($("target").value)!==v) return;
            const plan=a.review_plan;
            result.innerHTML=`<h2>Static revision review ${tag((rev||fixture?.head||repo.head).slice(0,9))}</h2>
              <p>${esc(plan.status)} ${plan.midpoint?"Suggested midpoint "+tag(plan.midpoint.slice(0,12)):""} No revisions executed.</p>
              <input type="search" id="filterCommits" aria-label="Filter commits" placeholder="Filter by message, date or revision">
              <div id="timeline"></div><p>Changed definitions · ${esc(a.changed_symbols?.join(", ")||"No match")}</p>
              <h2>Commit diff</h2>${block(a.diff,"diff")}<h2>HEAD blame</h2>${block(a.blame,"plaintext")}`;
            const filter=$("filterCommits");
            filter.oninput=()=>{
                const commits=a.commits.filter(c=>(c.date+" "+c.hash+" "+c.message).toLowerCase().includes(filter.value.toLowerCase()));
                $("timeline").innerHTML=list(commits,c=>row(btn(c.date+" · "+c.message,"revision",c.hash),tag(c.hash.slice(0,9))))
            };
            filter.oninput();
            hljs.highlightElement($("details").querySelector("pre code"))
        }
    }
    $("trace").onsubmit = e => {
        e.preventDefault();
        trace()
    };
    $("details").onclick = e => {
        if (e.target.dataset.action === "revision") trace(e.target.dataset.value)
    };
    await trace()
}
function evidenceCard(e) {
    const status = e.redacted ? "Redacted excerpt" : e.verification_status || "unverified";
    const location = (e.file_path || "Unknown file") + ":" + (e.start_line ?? "?") + "–" + (e.end_line ?? "?");
    return `<article id="${esc(e.evidence_id)}">
        ${row(tag(e.evidence_id)+" "+esc(e.symbol_id),esc(location))}
        ${row(tag(status), "Original verification · "+esc(e.original_verification_status || "unverified"))}
        <small>${esc(e.channels?.join(" · "))}</small>${block(e.source_excerpt)}
        <details><summary>Evidence integrity</summary>
        <p>Indexed snapshot · ${esc(e.snapshot_verification_status || "unverified")}</p>
        <p>Revision <code>${esc(e.commit_hash || "unknown")}</code></p>
        <p>Displayed SHA-256 <code>${esc(e.displayed_content_hash || "unavailable")}</code></p>
        <p>Original SHA-256 <code>${esc(e.original_content_hash || "withheld or unavailable")}</code></p></details>
    </article>`
}

async function report(id) {
    const current=$("view").firstElementChild;
    const r = await api("/reports/" + id);
    if(current && !current.isConnected) return;
    cy?.destroy();
    chart?.destroy();
    page = "Report";
    document.querySelectorAll("nav button").forEach(b=>b.classList.toggle("active",b.dataset.value==="Replay"));
    $("title").textContent = "Investigation #" + id;
    $("tools").innerHTML = `<a class="primary" href="/api/reports/${id}?download=true">Export JSON</a><a class="secondary primary" href="/api/reports/${id}/markdown">Markdown</a>`;
    render(`<div class="panel">${tag(r.status)} ${tag(r.mode)} ${tag((r.commit_hash || "unknown revision").slice(0,14))}<p>${esc(r.issue)}</p><h2>Ranked leads</h2>
 ${list(r.findings,h=>row(esc(h.hypothesis),tag(h.origin+" · "+h.score)+" "+h.support.map(k=>btn(k,"cite",k)).join(" ")+h.contradicts.map(k=>btn("Against "+k,"cite",k)).join(" ")),"Insufficient evidence. Try an exact function name.")}
 <p>Verification applies to each citation individually. Recorded checks come from a historical report. No tests ran.</p>
 ${r.rejected.length?`<details><summary>Diagnostics</summary>${esc(r.rejected.join(" "))}</details>`:""}</div>
 ${reviewPanel(r)}<div class="panel"><h2>Evidence trail</h2><small>Teal · verified excerpt　Amber · masked text or proposal　Dashed · inferred links</small><div id="network"></div>${r.records.map(evidenceCard).join("")}</div>
 <div class="panel">${radar(r.affected.tests||[])}<hr><h2>Related changes</h2>${list(r.history,c=>row(esc(c.message),tag(c.hash.slice(0,8))),"No matching commits.")}<hr><h2>Verification steps</h2>${r.next_steps.map(esc).join(" ")}${r.patch?"<h2>Unverified proposal</h2>"+block(r.patch,"diff"):""}</div>`);
    if (r.review?.baseline) {
        const proof=$("trialHistory");
        const runs=await api("/sandbox/runs");
        if (page!=="Report") return;
        const matches=runs.filter(j=>j.result.source_hash===r.review.baseline || j.result.probes?.some(x=>x.source_hash===r.review.baseline));
        proof.innerHTML=list(matches.slice(0,5),sandboxRun,"No matching sandbox checks recorded.");
    }
    let nodes = [
            ["Report", "issue"]
        ],
        edges = [];
    r.findings.forEach((h, i) => {
        let name = "Lead " + (i + 1);
        nodes.push([name, "lead"]);
        edges.push(["Report", name, "suggests"]);
        for (let k of ["support", "contradicts"]) h[k].forEach(e => edges.push([name, e, k]));
        if (h.origin === "model" && r.patch) {
            nodes.push(["Patch", "patch"]);
            edges.push([name, "Patch", "proposal"])
        }
    })
    r.records.forEach(e => {
        if (!e.evidence_id || !e.symbol_id) return;
        nodes.push([e.evidence_id, e.redacted?"masked":e.displayed_verification_status==="verified"?"verified":"historical"], [e.symbol_id, "symbol"]);
        edges.push([e.evidence_id, e.symbol_id, "cites"])
    });
    r.history.forEach(c => {
        let label = c.hash.slice(0, 9);
        nodes.push([label, "commit"]);
        r.records.filter(e => c.files.includes(e.file_path)).forEach(e => edges.push([e.symbol_id, label, "file changed"]))
    });
    for (const t of r.affected.tests || []) {
        nodes.push([t.path, "test"]);
        if (r.records[0]?.symbol_id) edges.push([r.records[0].symbol_id, t.path, "related"])
    }
    if (r.review?.diff) {
        nodes.push(["Correction","patch"]);
        edges.push([r.review.citation,"Correction","proposal"])
    }
    for (const n of (r.affected.affected||[]).slice(0,12)) {
        nodes.push([n.id,"dependency"]);
        edges.push([n.id,n.trace.at(-2),"static"])
    }
    draw(nodes, edges, k => {
        if (/^E\d+$/.test(k)) $(k)?.scrollIntoView()
    })
}
document.addEventListener("click", async e => {
    const b = e.target.closest("[data-action]");
    if (!b) return;
    const {
        action: a,
        value: v
    } = b.dataset;
    if(a==="fit" && cy && !cy.destroyed()) cy.fit(undefined,28);
    if(a==="copySketch"){
        const text=$("sketch").querySelector("code").textContent;
        try {await navigator.clipboard.writeText(text);b.textContent="Copied"}
        catch {notice("Clipboard unavailable. Select the test sketch to copy it manually.")}
    }
    if (a === "page") await show(v);
    if (a === "sandbox") await show("Sandbox",v);
    if (a === "source") await show("Explorer",v);
    if (a === "focus") await show("Code DNA",v);
    if (a === "add") $("add").click();
    if (a === "fill") $("source").value = v;
    if (a === "open") await init(v);
    if (a === "index") await job("/repositories", {
        source: v
    });
    if (a === "report" && /^\d+$/.test(v)) await report(v);
    if (a === "cite") $(v)?.scrollIntoView();
    if (a === "cancel") await api("/jobs/" + v, null, "DELETE");
    if (a === "impact") await show("Blast radius", v);
    if (a === "remove" && confirm("Delete this index, managed clone and saved reports? Original folders are untouched.")) {
        await api("/repositories/" + v, null, "DELETE");
        await init()
    }
});
init();
