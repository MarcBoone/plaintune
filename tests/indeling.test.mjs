// Test organize() en de zoekindex uit speler/index.html, zonder browser.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const html = readFileSync(new URL("../speler/index.html", import.meta.url), "utf8");
const deel = html.slice(html.indexOf("/* Zoektekst"), html.indexOf("const sk=s=>"));
const maak = new Function(`const coll=new Intl.Collator("nl",{numeric:true,sensitivity:"base"}),
 fold=s=>s.normalize("NFD").replace(/[\\u0300-\\u036f]/g,"").toLowerCase(),tx=nl=>nl;let T,all,albums,artists;${deel};
 return ts=>{organize(ts);return{all,albums:[...albums.values()],artists:[...artists.values()],hidden,index}}`);
test("het script is geldig en elke vertaling heeft twee teksten", () => {
  const script = html.slice(html.indexOf("<script>") + 8, html.lastIndexOf("</script>"));
  new Function("return async()=>{" + script + "}");
  for (const [, a] of script.matchAll(/\btx\(("(?:[^"\\]|\\.)*")\)/g)) assert.fail("vertaling ontbreekt: " + a);
});
let nr = 0;
const nummer = (title, artist, album, extra = {}) => ({ id: "t" + nr++, title, artist, album, albumartist: "", genre: "", year: 2000,
  track: 1, disc: 0, dur: 200, rate: 44100, bits: 0, kbps: 320, codec: "mp3", ext: "mp3", hascover: false, dir: artist, folder: album, ...extra });
const album = (artist, naam, n = 6, extra) => Array.from({ length: n }, (_, i) => nummer(`${naam} ${i}`, artist, naam, { track: i + 1, ...extra }));
const indelen = ts => maak()(ts);

test("verzamelalbum over meerdere cd's blijft één album", () => {
  const ts = [1, 2].flatMap(c => Array.from({ length: 15 }, (_, i) => nummer(`Lied ${c}-${i}`, `Artiest ${c}${i}`, `Hardlopen CD ${c}`)));
  const { albums } = indelen(ts);
  assert.equal(albums.length, 1);
  assert.deepEqual([albums[0].kind, albums[0].name, albums[0].discs, albums[0].ts.length], ["mix", "Hardlopen", 2, 30]);
});
test("gelijknamige albums blijven per artiest gescheiden", () => {
  const { albums } = indelen([...album("Queen", "Greatest Hits"), ...album("Nirvana", "Greatest Hits")]);
  assert.deepEqual(albums.map(a => a.artist).sort(), ["Nirvana", "Queen"]);
});
test("schrijfwijzen van een artiest vallen samen", () => {
  const { artists } = indelen([...album("Bløf", "Boven"), ...album("blof", "Umoja"), ...album("Acda en de Munnik", "A"), ...album("Acda & De Munnik", "B")]);
  assert.equal(artists.length, 2);
});
test("van dubbele nummers blijft de beste kwaliteit over", () => {
  const { albums, hidden } = indelen([...album("Papa Roach", "Infest"), ...album("Papa Roach", "Infest", 6, { codec: "flac", bits: 16, kbps: 900 })]);
  assert.equal(hidden, 6);
  assert.ok(albums[0].ts.every(t => t.codec === "flac"));
});
test("gastartiest splitst het album niet", () => {
  const { albums } = indelen([...album("Nelly Furtado", "Loose"), nummer("Gast", "Nelly Furtado feat. Timbaland", "Loose")]);
  assert.equal(albums.length, 1);
});
test("zoeken negeert accenten en leestekens", () => {
  const { index } = indelen([]);
  assert.ok(index("AC/DC").includes("acdc"));
  assert.ok(index("Bløf").includes("blof"));
});
