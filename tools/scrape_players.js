// Spelerdata van pdc.tv verzamelen. pdc.tv laadt zijn spelerpagina's in de browser (JavaScript), dus dit script
// draait in de browserconsole op een geopende pagina van https://www.pdc.tv. Het opent per speler de normale
// spelerpagina (/players/<slug>) in een verborgen iframe en leest af wat de pagina toont. Eenmalig vooraf draaien,
// niet per bezoek. Resultaat: copy(JSON.stringify(window.__wdres)) en opslaan als bestand, daarna
//   python tools/build_players.py <bestand>
// SLUGS: de slugs van de 128 spelers uit data/draw.json (naam in kleine letters, accenten weg, spaties -> '-').
async function wdx(slug) {
  const f = document.createElement("iframe");
  f.style.cssText = "position:fixed;left:-3000px;top:0;width:1200px;height:900px;";
  f.src = "/players/" + slug;
  document.body.appendChild(f);
  const t0 = Date.now(); let img = null, d = null;
  while (Date.now() - t0 < 15000) {
    await new Promise((r) => setTimeout(r, 400));
    d = f.contentDocument; if (!d) continue;
    const main = d.querySelector("main");
    img = main && [...main.querySelectorAll("img")].find((i) => /Profile Image$/.test(i.alt));
    if (img && /World Ranking/.test(main.innerText)) break;
    img = null;
  }
  let out = { id: slug, ok: 0 };
  if (img) {
    const tx = d.querySelector("main").innerText;
    const g = (re) => { const m = tx.match(re); return m ? m[1].trim() : null; };
    const p = d.title.split(" | ");
    out = { id: slug, ok: 1, name: img.alt.replace(/ Profile Image$/, ""), photo: img.src, nick: p.length > 3 ? p[1].trim() : null,
      country: g(/nationality\s*\n+\s*([^\n]+)/i), rank: g(/World Ranking\s*\n+\s*(\d+)/),
      artist: g(/Walk-on-Music\s*\n+\s*Artist\s*\n+\s*([^\n]+)/), song: g(/Walk-on-Music[\s\S]*?\n\s*Song\s*\n+\s*([^\n]+)/),
      tp: g(/\nTitles\s*\n+\s*Premier\s*\n+\s*(\d+)/), tw: g(/\nTitles\s*\n+\s*Premier\s*\n+\s*\d+\s*\n+\s*World Series\s*\n+\s*(\d+)/),
      tt: g(/\nTitles\s*\n+\s*Premier[\s\S]*?ProTour\s*\n+\s*(\d+)/) };
  }
  f.remove();
  return out;
}

async function scrapeAll(slugs) {
  window.__wdres = {};
  for (const s of slugs) window.__wdres[s] = await wdx(s);
  return window.__wdres;
}
