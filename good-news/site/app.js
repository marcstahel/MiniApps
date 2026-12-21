"use strict";
const $ = (id) => document.getElementById(id);
const KEY = "good-news-progress";
let edition = null;
let index = 0; // index === items.length means finished

function load() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } }
function save() { try { localStorage.setItem(KEY, JSON.stringify({ date: edition.date, index })); } catch { /* private mode */ } }

function show(focus) {
  const items = edition.items;
  const finished = index >= items.length;
  document.body.dataset.step = finished ? 5 : Math.min(index, 4);
  $("story").hidden = $("nav").hidden = finished;
  $("done").hidden = !finished;
  $("count").textContent = finished ? "" : `${index + 1} von ${items.length}`;
  if (!finished) {
    const item = items[index];
    $("source").textContent = item.source;
    $("title").textContent = item.title;
    $("text").textContent = item.text;
    $("title").lang = $("text").lang = item.lang;
    $("link").href = item.link.startsWith("https://") ? item.link : "#";
    $("back").disabled = index === 0;
    $("next").textContent = index === items.length - 1 ? "Fertig" : "Weiter";
  }
  scrollTo(0, 0);
  if (focus) (finished ? $("done-title") : $("title")).focus();
}

function go(to) { index = to; save(); show(true); }

async function start() {
  try {
    const response = await fetch("digest.json", { cache: "no-store" });
    const fresh = await response.json();
    if (edition && edition.date === fresh.date) return;
    edition = fresh;
  } catch {
    if (edition) return;
    $("done").hidden = false;
    $("again").hidden = true;
    $("done-title").textContent = "Keine Verbindung";
    $("done-text").textContent = "Die heutige Ausgabe konnte nicht geladen werden. Öffne die App erneut, sobald du online bist.";
    return;
  }
  const saved = load();
  index = saved.date === edition.date ? Math.min(saved.index || 0, edition.items.length) : 0;
  $("again").hidden = false;
  $("done-title").textContent = "Fertig für heute";
  $("done-text").textContent = "Das waren alle guten Nachrichten. Morgen früh gibt es neue.";
  $("date").textContent = new Date(edition.date + "T12:00").toLocaleDateString("de-CH", { weekday: "long", day: "numeric", month: "long" });
  show(false);
}

$("next").addEventListener("click", () => go(index + 1));
$("back").addEventListener("click", () => go(index - 1));
$("again").addEventListener("click", () => go(0));
// An installed app stays in memory overnight: look for a new edition on return.
document.addEventListener("visibilitychange", () => { if (!document.hidden) start(); });
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
start();
