// ABOUTME: Loads the scrubbed run-history snapshot into Relate in the browser (WASM, in memory) with
// ABOUTME: the committed queries/load.cypher, then runs each committed question and shows its rows.
import init, { RelateDb } from "https://cdn.jsdelivr.net/npm/@relate/relate-wasm@1.6.0/relate.js";

const WASM = "https://cdn.jsdelivr.net/npm/@relate/relate-wasm@1.6.0/relate_bg.wasm";
const COLUMNS = ["train", "start", "end", "destination", "platform", "status", "kind", "reason", "attempt"];
const CHUNK = 5000;

const QUESTIONS = [
  {
    file: "stranded-districts",
    title: "If this line hits its usage limit, which districts lose all service?",
    params: [{ name: "line", choices: "lines" }],
  },
  { file: "stalls", title: "Where do runs stall, and of what kind?", params: [] },
  {
    file: "fail-alike",
    title: "Which districts fail alike?",
    params: [{ name: "min_runs", number: 20 }],
  },
  {
    file: "district-to-merged",
    title: "How do a district's runs reach merged?",
    params: [{ name: "district", choices: "districts", initial: "talks" }],
  },
];

const statusLine = document.getElementById("status");

function say(text) {
  statusLine.textContent = text;
}

function seconds(since) {
  return ((performance.now() - since) / 1000).toFixed(1);
}

// Fetch a file whole, reporting the share received and the time left as it arrives.
async function download(url, label) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} answered ${response.status}`);
  const total = Number(response.headers.get("content-length")) || 0;
  const reader = response.body.getReader();
  const parts = [];
  const since = performance.now();
  let received = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value);
    received += value.length;
    if (total < received) {
      // A compressed response's length counts the bytes on the wire, not the ones read here.
      say(`Fetching ${label}: ${(received / 1e6).toFixed(1)} MB`);
    } else {
      const share = received / total;
      const left = ((performance.now() - since) / 1000) * (1 / share - 1);
      say(`Fetching ${label}: ${Math.round(share * 100)}%, about ${Math.ceil(left)} s left`);
    }
  }
  const bytes = new Uint8Array(received);
  let at = 0;
  for (const part of parts) {
    bytes.set(part, at);
    at += part.length;
  }
  return bytes;
}

async function text(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} answered ${response.status}`);
  return response.text();
}

// Run one statement and return its envelope, throwing the engine's error if it reports one.
function run(db, query, params) {
  const envelope = JSON.parse(db.execute(query, JSON.stringify(params ?? {})));
  if (envelope.error) throw new Error(envelope.error);
  return envelope;
}

function statements(script) {
  return script.split(";\n").map((s) => s.trim()).filter(Boolean);
}

function nextFrame() {
  return new Promise((resolve) => requestAnimationFrame(() => resolve()));
}

async function load() {
  const since = performance.now();
  await init({ module_or_path: await download(WASM, "Relate (WASM)") });
  const snapshot = JSON.parse(new TextDecoder().decode(await download("../data/snapshot.json", "the snapshot")));
  const history = snapshot.history;
  if (JSON.stringify(history.columns) !== JSON.stringify(COLUMNS)) {
    throw new Error(`history columns ${JSON.stringify(history.columns)} are not ${JSON.stringify(COLUMNS)}`);
  }
  const [network, runs] = statements(await text("../queries/load.cypher"));
  const db = new RelateDb();
  run(db, network, { lines: snapshot.network.lines });
  const names = {};
  for (const key of ["destinations", "platforms", "statuses", "kinds", "reasons"]) names[key] = history[key];
  const rows = history.rows;
  for (let i = 0; i < rows.length; i += CHUNK) {
    say(`Loading runs into Relate: ${Math.round((i / rows.length) * 100)}% (${i.toLocaleString()} of ${rows.length.toLocaleString()})`);
    await nextFrame();
    run(db, runs, { ...names, rows: rows.slice(i, i + CHUNK) });
  }
  const count = run(db, "MATCH (r:Run) RETURN count(r) AS runs").rows[0].runs;
  const rels = run(db, "MATCH ()-[x]->() RETURN count(x) AS rels").rows[0].rels;
  say(
    `Loaded ${count.toLocaleString()} runs and ${rels.toLocaleString()} relationships into Relate ` +
      `in ${seconds(since)} s, from the snapshot of ${snapshot.generated_at}.`
  );
  return { db, count, rels };
}

function choices(db) {
  return {
    lines: run(db, "MATCH (l:Line)-[:SERVES]->() RETURN DISTINCT l.name AS name ORDER BY name").rows.map((r) => r.name),
    districts: run(db, "MATCH (d:District) RETURN d.name AS name ORDER BY name").rows.map((r) => r.name),
  };
}

function cell(value) {
  return Array.isArray(value) ? value.join(", ") : String(value ?? "");
}

function table(envelope) {
  const element = document.createElement("table");
  const head = element.createTHead().insertRow();
  for (const column of envelope.columns) head.appendChild(document.createElement("th")).textContent = column;
  const body = element.createTBody();
  for (const row of envelope.rows) {
    const line = body.insertRow();
    for (const column of envelope.columns) line.insertCell().textContent = cell(row[column]);
  }
  return element;
}

function questionPanel(db, question, query, options) {
  const section = document.createElement("section");
  section.className = "question";
  section.dataset.question = question.file;
  section.appendChild(document.createElement("h2")).textContent = question.title;
  section.appendChild(document.createElement("pre")).textContent = query.trim();
  const form = section.appendChild(document.createElement("form"));
  const inputs = {};
  for (const param of question.params) {
    const label = form.appendChild(document.createElement("label"));
    label.append(`$${param.name} `);
    let input;
    if (param.choices) {
      input = document.createElement("select");
      for (const choice of options[param.choices]) input.add(new Option(choice, choice));
      if (param.initial) input.value = param.initial;
    } else {
      input = document.createElement("input");
      input.type = "number";
      input.min = "1";
      input.value = String(param.number);
    }
    input.name = param.name;
    label.appendChild(input);
    inputs[param.name] = { input, number: param.number !== undefined };
  }
  const button = form.appendChild(document.createElement("button"));
  button.type = "submit";
  button.textContent = "Ask Relate";
  const answer = section.appendChild(document.createElement("div"));
  answer.className = "answer";
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const params = {};
    for (const [name, { input, number }] of Object.entries(inputs)) params[name] = number ? Number(input.value) : input.value;
    const since = performance.now();
    try {
      const envelope = run(db, query, params);
      const note = document.createElement("p");
      const count = envelope.rows.length;
      note.textContent = `${count} ${count === 1 ? "row" : "rows"} in ${seconds(since)} s`;
      answer.replaceChildren(note, table(envelope));
    } catch (error) {
      const note = document.createElement("p");
      note.className = "error";
      note.textContent = error.message;
      answer.replaceChildren(note);
    }
  });
  return section;
}

async function main() {
  document.body.dataset.state = "loading";
  try {
    const { db, count, rels } = await load();
    const options = choices(db);
    const questions = document.getElementById("questions");
    for (const question of QUESTIONS) {
      const query = await text(`../queries/${question.file}.cypher`);
      questions.appendChild(questionPanel(db, question, query, options));
    }
    document.body.dataset.runs = String(count);
    document.body.dataset.rels = String(rels);
    document.body.dataset.state = "ready";
  } catch (error) {
    say(`The twin did not load: ${error.message}`);
    document.body.dataset.state = "failed";
    throw error;
  }
}

main();
