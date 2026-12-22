// Pagina di ricerca: invia le domande, mostra il risultato e la top 10.
const $ = (id) => document.getElementById(id);

// Origine della risposta: etichetta, colore del badge e icona.
const ORIGINI = {
  cache: ['dalla cache (ID)', 'success', 'bi-lightning-charge-fill'],
  testo: ['ricerca per nome', 'secondary', 'bi-search'],
  semantica:['consulta simile in cache', 'info', 'bi-diagram-3-fill'],
  ia: ["generata dall'IA", 'primary', 'bi-stars'],
};

// Sessione scaduta o utente disattivato: torna al login.
async function api(url, opzioni) {
  const r = await fetch(url, opzioni);
  if (r.status === 401) { location.href = '/login'; throw new Error('sessione scaduta'); }
  return r.json();
}

const MAGAZZINIERE = Boolean($('pagina-ricerca').dataset.magazziniere);

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g,
    c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function mostra(d, ms) {
  if (d.errore) {
    $('risultato').innerHTML = `<div class="alert alert-danger border-0 shadow-sm d-flex gap-2 align-items-start">
      <i class="bi bi-exclamation-octagon-fill fs-5"></i><div>${esc(d.errore)}</div></div>`;
    return;
  }
  const [origine, colore, icona] = ORIGINI[d.origine] ?? [d.origine, 'secondary', 'bi-question-circle'];
  const sim = d.similarita ? `<span><i class="bi bi-bullseye me-1"></i>similarità ${d.similarita.toFixed(3)}</span>` : '';
  const voci = d.voci?.length ? d.voci : [];
  const indic = voci.length
    ? `<ul class="list-unstyled indicazioni mb-0 mt-3">${voci.map(voce).join('')}</ul>`
    : d.indicazioni.length
      ? `<ul class="list-unstyled indicazioni mb-0 mt-3">${d.indicazioni.map(i =>
          `<li><i class="bi bi-geo-alt-fill"></i><span>${esc(i)}</span></li>`).join('')}</ul>`
      : '';
  const tabella = !d.indicazioni.length && d.righe.length
    ? `<div class="table-responsive mt-3"><table class="table table-sm table-hover align-middle mb-0">
        <thead class="table-light"><tr>${d.colonne.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead>
        <tbody>${d.righe.map(r => `<tr>${d.colonne.map(c => `<td>${esc(r[c])}</td>`).join('')}</tr>`).join('')}</tbody>
      </table></div>`
    : '';
  $('risultato').innerHTML = `<div class="card border-0 shadow-sm risultato-card">
    <div class="card-header bg-transparent d-flex flex-wrap align-items-center gap-2 small text-body-secondary">
      <span class="badge rounded-pill text-bg-${colore}"><i class="bi ${icona} me-1"></i>${esc(origine)}</span>
      ${sim}
      ${ms !== undefined ? `<span><i class="bi bi-clock me-1"></i>${ms} ms</span>` : ''}
      <span class="ms-auto font-monospace">#${esc(d.id_consulta)}</span>
    </div>
    <div class="card-body">
      <p class="fs-5 fw-semibold mb-0">${esc(d.messaggio)}</p>${indic}${tabella}
    </div>
  </div>`;
}

// Una posizione trovata. Il magazziniere vede anche i controlli di scarico e carico.
function voce(v) {
  const quantita = v.quantita ?? null;
  const badge = quantita === null ? '' :
    `<span class="badge rounded-pill quantita-voce ${quantita === 0 ? 'text-bg-danger' : 'bg-success-subtle text-success-emphasis'}"
           data-quantita-di="${esc(v.prodotto_id)}">${quantita === 0 ? 'Esaurito' : `${quantita} pz`}</span>`;
  const controlli = MAGAZZINIERE && v.prodotto_id != null ? `
    <form class="movimento" data-id="${esc(v.prodotto_id)}" novalidate>
      <div class="input-group input-group-sm flex-nowrap">
        <button type="button" class="btn btn-outline-danger" data-azione="diminuisci" title="Scarico (esce)">
          <i class="bi bi-box-arrow-up"></i><span class="ms-1">Esce</span></button>
        <input name="quantita" type="number" min="1" value="1" class="form-control text-center"
               aria-label="Quantità di ${esc(v.prodotto)}">
        <button type="button" class="btn btn-outline-success" data-azione="aumenta" title="Carico (entra)">
          <i class="bi bi-box-arrow-in-down"></i><span class="ms-1">Entra</span></button>
      </div>
      <div class="esito small mt-1" role="status"></div>
    </form>` : '';
  return `<li>
    <i class="bi bi-geo-alt-fill"></i>
    <div class="flex-grow-1 min-w-0">
      <div class="d-flex flex-wrap align-items-center gap-2"><span class="fw-semibold">${esc(v.prodotto)}</span>${badge}</div>
      <div class="small text-body-secondary">${esc(v.posizione)}</div>
    </div>${controlli}
  </li>`;
}

function aggiornaQuantita(id, quantita) {
  document.querySelectorAll(`[data-quantita-di="${CSS.escape(String(id))}"]`).forEach(b => {
    b.textContent = quantita === 0 ? 'Esaurito' : `${quantita} pz`;
    b.className = `badge rounded-pill quantita-voce ${quantita === 0 ? 'text-bg-danger' : 'bg-success-subtle text-success-emphasis'} aggiornata`;
  });
}

async function movimento(modulo, azione) {
  const esito = modulo.querySelector('.esito');
  const quantita = Number(modulo.quantita.value);
  if (!Number.isInteger(quantita) || quantita < 1) {
    esito.className = 'esito small mt-1 text-danger';
    esito.textContent = 'Indica una quantità intera maggiore di 0.';
    return;
  }
  const pulsanti = modulo.querySelectorAll('button');
  pulsanti.forEach(b => { b.disabled = true; });
  try {
    const d = await api(`/api/prodotti/${encodeURIComponent(modulo.dataset.id)}/stock`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ azione, quantita }),
    });
    if (d.errore) {
      esito.className = 'esito small mt-1 text-danger';
      esito.textContent = d.errore === 'permesso negato' ? 'Non hai il permesso di modificare lo stock.' : d.errore;
    } else {
      aggiornaQuantita(d.prodotto_id, d.quantita);
      esito.className = 'esito small mt-1 text-success';
      esito.textContent = d.messaggio;
      modulo.quantita.value = 1;
    }
  } catch (e) {
    esito.className = 'esito small mt-1 text-danger';
    esito.textContent = 'Errore di rete: ' + e.message;
  } finally {
    pulsanti.forEach(b => { b.disabled = false; });
  }
}

function inCaricamento(attivo) {
  $('invia').disabled = attivo;
  $('invia').querySelector('.spinner-border').classList.toggle('d-none', !attivo);
  $('invia').querySelector('.testo').classList.toggle('d-none', attivo);
  if (attivo) {
    $('risultato').innerHTML = `<div class="card border-0 shadow-sm"><div class="card-body placeholder-glow">
      <span class="placeholder col-4 mb-3 rounded-pill"></span><br>
      <span class="placeholder placeholder-lg col-8 mb-3"></span>
      <span class="placeholder col-12 mb-2" style="height:2.5rem"></span>
      <span class="placeholder col-12" style="height:2.5rem"></span>
    </div></div>`;
  }
}

async function richiedi(url, opzioni) {
  inCaricamento(true);
  const t0 = performance.now();
  try {
    const d = await api(url, opzioni);
    mostra(d, Math.round(performance.now() - t0));
  } catch (e) {
    mostra({ errore: 'Errore di rete: ' + e.message });
  } finally {
    inCaricamento(false);
    caricaTop10();
  }
}

function cerca(domanda) {
  $('domanda').value = domanda;
  richiedi('/api/cerca', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ domanda }),
  });
}

async function caricaTop10() {
  const lista = await api('/api/top10');
  if (!lista.length) return;
  const massimo = Math.max(...lista.map(c => c.contatore));
  $('top10').innerHTML = lista.map((c, i) => `
    <button type="button" class="list-group-item list-group-item-action border-0 voce-classifica" data-id="${esc(c.id)}"
            title="Ripeti questa ricerca">
      <span class="posizione posizione-${i + 1}">${i + 1}</span>
      <span class="flex-grow-1 min-w-0">
        <span class="d-block text-truncate testo-voce">${esc(c.testo)}</span>
        <span class="progress mt-1" role="presentation"><span class="progress-bar" style="width:${(c.contatore / massimo) * 100}%"></span></span>
      </span>
      <span class="badge rounded-pill text-bg-light contatore">${c.contatore}×</span>
    </button>`).join('');
}

$('modulo').addEventListener('submit', (e) => {
  e.preventDefault();
  const domanda = $('domanda').value.trim();
  if (domanda) cerca(domanda);
});

$('top10').addEventListener('click', (e) => {
  const voce = e.target.closest('[data-id]');
  if (!voce) return;
  $('domanda').value = voce.querySelector('.testo-voce').textContent;
  richiedi(`/api/consulte/${encodeURIComponent(voce.dataset.id)}`);
});

// Scarico/carico dal risultato: serve sempre un clic su «Esce» o «Entra».
// Invio nel campo quantità non fa nulla, così non si scarica merce per sbaglio.
$('risultato').addEventListener('submit', (e) => {
  if (e.target.closest('form.movimento')) e.preventDefault();
});
$('risultato').addEventListener('click', (e) => {
  const pulsante = e.target.closest('form.movimento [data-azione]');
  if (pulsante) movimento(pulsante.form, pulsante.dataset.azione);
});

document.querySelectorAll('.suggerimenti .btn-chip').forEach(b =>
  b.addEventListener('click', () => cerca(b.textContent)));

caricaTop10();
