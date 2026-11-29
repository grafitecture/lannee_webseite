/* L’ANNÉE – Pop-up-Seite /popup: markiert in der Terminzeile vergangene Adventswochenenden
   (durchgestrichen, blass) und das nächste (grünes Feld, darin „heute & morgen“ / „heute“ /
   „morgen“ / „ab morgen“ statt des Monats) und schreibt darunter, wann das Pop-up als Nächstes
   offen hat. Seit 28.11.2026 Terminzeile statt Kugeln (Martin). */
(() => {
  const termine = [...document.querySelectorAll('.termin[data-samstag]')];
  const text = document.getElementById('naechstes');
  if (!termine.length || !text) return;

  const MONATE = ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember'];
  const jetzt = new Date();
  const heute = new Date(jetzt.getFullYear(), jetzt.getMonth(), jetzt.getDate());
  const gleicherTag = (a, b) => a.toDateString() === b.toDateString();
  let satz = 'Das Advent-Pop-up ist vorbei. Ab 2027 ist Austern & Bubbles regelmäßig im Hof.';
  let gefunden = false;

  for (const termin of termine) {
    const [j, m, t] = termin.dataset.samstag.split('-').map(Number);
    const samstag = new Date(j, m - 1, t);
    const sonntag = new Date(j, m - 1, t + 1);
    const ende = new Date(j, m - 1, t + 1, 22);
    if (jetzt >= ende) {
      termin.classList.add('ist-vorbei');
      continue;
    }
    if (gefunden) continue;
    gefunden = true;
    termin.classList.add('ist-naechstes');

    // Hinweis im grünen Feld (Martin, 28.11.2026: „heute und morgen sichtbar“)
    const stunde = jetzt.getHours();
    let hinweis = '';
    if (gleicherTag(heute, samstag)) hinweis = stunde < 22 ? 'heute & morgen' : 'morgen';
    else if (gleicherTag(heute, sonntag)) hinweis = 'heute';
    else if (heute.getDay() === 5 && (samstag - heute) / 864e5 === 1) hinweis = 'ab morgen';
    if (hinweis) {
      const feld = document.createElement('span');
      feld.className = 'termin-hinweis';
      feld.textContent = hinweis;
      termin.append(feld);
      termin.classList.add('hat-hinweis');
    }

    const tage = `${samstag.getDate()}. und ${sonntag.getDate()}. ${MONATE[sonntag.getMonth()]}`;
    if (gleicherTag(heute, samstag) || gleicherTag(heute, sonntag)) {
      const h = jetzt.getHours();
      if (h < 16) satz = 'Heute ab 16 Uhr geöffnet.';
      else if (h < 22) satz = 'Jetzt geöffnet, heute bis 22 Uhr.';
      else satz = 'Morgen, Sonntag, wieder ab 16 Uhr.';
    } else if (heute.getDay() >= 1 && heute.getDay() <= 5 && (samstag - heute) / 864e5 <= 5) {
      satz = `Dieses Wochenende: ${tage}, 16–22 Uhr.`;
    } else {
      satz = `Als Nächstes: ${tage}, 16–22 Uhr.`;
    }
  }

  text.textContent = satz;
  text.classList.add('ist-aktuell');
})();

/* Hero: 15 Bilder aus der Beilstraße im Wechsel (Martin, 27.11.2026). Bild 1 ist sofort da,
   jedes weitere wird erst kurz vor seinem Auftritt geladen. Pause, solange der Tab verdeckt ist.
   Bei reduzierter Bewegung wird trotzdem gewechselt, nur ohne Zoom (CSS). */
(() => {
  const box = document.querySelector('.fenster[data-bilder]');
  if (!box) return;
  const bilder = [...box.querySelectorAll('.fenster-bild')];
  if (bilder.length < 2) return;
  const STANDZEIT = 5500;
  const laden = (bild) => new Promise((fertig) => {
    if (bild.dataset.src) {
      bild.src = bild.dataset.src;
      bild.removeAttribute('data-src');
    }
    if (bild.complete && bild.naturalWidth) return fertig();
    bild.addEventListener('load', fertig, { once: true });
    bild.addEventListener('error', fertig, { once: true });
  });
  let aktuell = 0;
  laden(bilder[1]);
  const weiter = async () => {
    if (document.hidden) return setTimeout(weiter, 1000);
    const naechstes = (aktuell + 1) % bilder.length;
    await laden(bilder[naechstes]);
    bilder[naechstes].classList.add('ist-sichtbar');
    bilder[aktuell].classList.remove('ist-sichtbar');
    aktuell = naechstes;
    laden(bilder[(aktuell + 1) % bilder.length]);
    setTimeout(weiter, STANDZEIT);
  };
  setTimeout(weiter, STANDZEIT);
})();

/* Laufband im Fuß: Knopf zum Anhalten/Weiterlaufen (Martin, 28.11.2026) */
(() => {
  const zeile = document.querySelector('.laufband-zeile');
  const knopf = zeile && zeile.querySelector('.laufband-pause');
  if (!knopf) return;
  knopf.addEventListener('click', () => {
    const an = zeile.classList.toggle('angehalten');
    knopf.setAttribute('aria-pressed', String(an));
    const text = an ? 'Laufband weiterlaufen lassen' : 'Laufband anhalten';
    knopf.setAttribute('aria-label', text);
    knopf.title = text;
  });
})();

/* Aktuelles Datumsfeld pulsiert, solange geöffnet ist – Sa/So 16–22 Uhr am aktuellen Adventswochenende
   (Martin, 28.11.2026), und wirft dabei ganz leicht Goldstaub (29.11.2026). Prüft jede Minute neu, damit es um 16 Uhr anfängt und um 22 Uhr aufhört. */
(() => {
  const termin = document.querySelector('.termin.ist-naechstes[data-samstag]');
  if (!termin) return;
  const [j, m, t] = termin.dataset.samstag.split('-').map(Number);
  const staub = document.createElement('span');
  staub.className = 'goldstaub';
  staub.setAttribute('aria-hidden', 'true');
  for (let i = 0; i < 12; i++) staub.append(document.createElement('i'));
  const pruefen = () => {
    const jetzt = new Date();
    const tag = new Date(jetzt.getFullYear(), jetzt.getMonth(), jetzt.getDate()).getTime();
    const sa = new Date(j, m - 1, t).getTime();
    const so = new Date(j, m - 1, t + 1).getTime();
    const h = jetzt.getHours();
    const offen = (tag === sa || tag === so) && h >= 16 && h < 22;
    termin.classList.toggle('ist-offen', offen);
    // Goldstaub nur, solange geöffnet ist (Martin, 29.11.2026) – Aussehen und Flugbahnen in popup.css
    if (offen && !staub.isConnected) termin.append(staub);
    else if (!offen && staub.isConnected) staub.remove();
  };
  pruefen();
  setInterval(pruefen, 60000);
})();
