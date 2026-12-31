"use strict";

function sandboxRun({id, status, result: r}) {
    const active = ["queued", "running"].includes(status);
    const label = r.comparison || (r.outcome === "failed" ? "Regression failed" : (r.outcome || status));
    const summary = "Run #" + id + " · " + (r.operation || "pricing") + " · " + label;
    const cleanup = r.cleanup === "unconfirmed"
        ? `<p class="danger">Cleanup unconfirmed. Inspect ${esc(r.container)} in Docker.</p>`
        : "";
    return `<details class="run" ${active ? "open" : ""}>
        <summary>${esc(summary)} <small>${esc(r.started || "")}</small></summary>
        ${active ? row(esc(r.message || status), btn("Cancel run", "cancel", id, "secondary")) : ""}
        ${cleanup}
        ${r.prediction ? row("Prediction",esc(r.prediction)) : ""}
        ${r.candidate ? row("Last passing",tag(r.last_good))+row("First failing",tag(r.candidate)) : ""}
        ${(r.probes||[]).map(probe=>row(tag(probe.revision.slice(0,12)),esc(probe.outcome+" · cleanup "+probe.cleanup))+block(probe.output,"plaintext")).join("")}
        ${r.comparison ? "<p>Applies only to the authored pricing fixture and tested inputs. A single trial cannot establish general correctness.</p>" : ""}
        ${r.after ? "<h3>"+(r.prediction?"Fractional input":"Correction")+" · "+esc(r.after.outcome)+" · cleanup "+esc(r.after.cleanup)+"</h3>"+block(r.after.output,"plaintext")+"<small>"+esc(r.after.source_hash)+" "+esc(r.after.container)+"</small><h3>Baseline</h3>" : ""}
        ${r.exit_code !== undefined ? `<p>Exit ${esc(r.exit_code ?? "—")} · ${esc(r.elapsed_ms)} ms · Cleanup ${esc(r.cleanup)} · Output truncated ${r.truncated ? "yes" : "no"}</p>` : ""}
        ${r.output ? block(r.output, "plaintext") : ""}
        ${r.image ? `<small>Image ${esc(r.image)}<br>Source SHA-256 ${esc(r.source_hash)}</small>` : ""}
    </details>`;
}

async function showSandbox(operation = "") {
    $("tools").innerHTML = btn("Refresh", "page", "Sandbox", "secondary");
    render('<div class="panel" role="status">Checking the local Docker daemon…</div>');
    const [s, runs] = await Promise.all([api("/sandbox/status"), api("/sandbox/runs")]);
    if (page !== "Sandbox") return;
    const limits = s.limits;
    const controls = s.ready ? `
        <form id="approveDemo" autocomplete="off">
            <p>Generate a one-time approval in the project terminal. It expires in two minutes.</p>
            <select id="operation" aria-label="Approved operation"><option value="pricing-regression">Baseline only</option><option value="pricing-comparison">Compare baseline and pinned correction · 2 runs</option><option value="pricing-counterfactual">Test fractional input · 2 runs</option><option value="pricing-bisect">Bisect pricing fixture · up to 4 runs</option></select><p id="scope"></p><pre id="command">.venv/bin/python -m backend.app.sandbox.approval</pre>
            <label for="approvalCode">One-time approval code</label>
            <input id="approvalCode" autocomplete="off" type="password" required minlength="32" maxlength="32">
            <label><input required type="checkbox" id="agree"> I approve the selected operation, including the number of isolated checks shown.</label>
            <button id="runDemo">Run demo check</button>
        </form>` : `<p>${s.enabled ? "Review the rootless Docker setup in docs/setup.md." : "Set CD_SANDBOX_ENABLED=true in .env and restart to opt in."}</p>`;
    render(`<div class="grid"><section class="panel">
        <h2>${icon("shield-check")} Pricing regression</h2>
        <p>Check whether a 10% discount on 200 returns 180. This authored example contains an intentional bug. The selected repository is never executed.</p>
        <p class="sandbox-warning">Docker shares the host kernel. Only run the bundled, hash-checked demo on a trusted machine.</p>
        ${tag(s.reason)}${controls}
        </section><section class="panel">
        <h2>Isolation and limits</h2>
        ${row("Sandbox", tag(s.enabled ? "Enabled" : "Disabled"))}
        ${row("Rootless Docker", tag(s.docker ? s.version : "Unavailable"))}
        ${row("Network / host mounts", tag("None"))}
        ${row("Filesystem", tag("Read-only root"))}
        ${row("CPU / memory", tag(limits.cpu + " CPU · " + limits.memory_mib + " MiB"))}
        ${row("Processes / workspace", tag(limits.pids + " · " + limits.workspace_mib + " MiB"))}
        ${row("Timeout / output", tag(limits.seconds + " s · " + limits.output_bytes / 1024 + " KiB"))}
        <details><summary>Approved image</summary><code>${esc(s.image)}</code></details>
        </section></div>
        <section class="panel mt-3"><h2>Execution history</h2>${list(runs, sandboxRun, "No sandbox runs recorded.")}</section>`);
    if (runs.length) document.querySelector(".run").open = true;
    if (!s.ready) return;
    $("operation").onchange=()=>{
        const index=$("operation").selectedIndex;
        $("scope").textContent=[
            "Run the original pricing assertion once.",
            "Reproduce the failure, then check the pinned correction in a new container.",
            "Compare 10 with 0.1 as the discount input. Predicted second result is 199.9.",
            "Check both endpoints and search a disposable five-commit Git history for the first failing version."
        ][index];
        $("command").textContent=s.command+[""," --compare"," --counterfactual"," --bisect"][index];
        $("agree").checked=false;
        $("approvalCode").value="";
    };
    if (operation) $("operation").value=operation;
    $("operation").onchange();
    $("approveDemo").onsubmit = async event => {
        event.preventDefault();
        if (busy) return notice("Wait for the active job to finish.");
        const code = $("approvalCode").value;
        const approved = $("agree").checked;
        const operation=$("operation").value;
        event.target.reset();
        $("operation").onchange();
        $("runDemo").disabled = true;
        try {
            await job("/sandbox/runs", {operation, approved, code});
        } finally {
            if ($("runDemo")) $("runDemo").disabled = false;
        }
    };
}
