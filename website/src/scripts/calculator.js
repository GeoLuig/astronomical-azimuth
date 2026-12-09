const form = document.querySelector('#calculator');
const button = document.querySelector('#calculate');
const status = document.querySelector('#status');
const resultBox = document.querySelector('#results');
const angleRows = document.querySelector('#angle-rows');
const phase = document.querySelector('#phase');
const correction = document.querySelector('#limb-correction');
const warnings = document.querySelector('#warnings');
const labels = {
  azimuth: 'Azimuth from north',
  altitude: 'Altitude — without atmospheric refraction',
  zenith: 'Zenith angle — without atmospheric refraction',
  refracted_altitude: 'Altitude — with atmospheric refraction',
  refracted_zenith: 'Zenith angle — with atmospheric refraction',
  semidiameter: 'Apparent lunar semidiameter', diameter: 'Lunar angular diameter',
  lower_limb: 'Minimum-azimuth limb (− offset)', higher_limb: 'Maximum-azimuth limb (+ offset)',
};

let worker;
let sequence = 0;
const pending = new Map();

function disconnect(error) {
  worker?.terminate();
  worker = undefined;
  for (const { reject } of pending.values()) reject(error);
  pending.clear();
}

function calculate(request) {
  if (!worker) {
    worker = new Worker(new URL('./calculation.worker.js', import.meta.url), { type: 'module' });
    worker.onmessage = ({ data: { id, result, error } }) => {
      const callback = pending.get(id);
      if (!callback) return;
      pending.delete(id);
      if (error) callback.reject(new Error(error));
      else callback.resolve(result);
    };
    worker.onerror = () => disconnect(new Error('The calculation worker could not start. Try again.'));
  }
  const id = ++sequence;
  const directory = new URL(form.dataset.runtime, location.href).href;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => disconnect(new Error('Loading timed out. Check your connection and try again.')), 120000);
    pending.set(id, { resolve: (value) => { clearTimeout(timer); resolve(value); },
      reject: (error) => { clearTimeout(timer); reject(error); } });
    worker.postMessage({ id, directory, request });
  });
}

function render(result) {
  angleRows.replaceChildren();
  for (const [key, angle] of Object.entries(result.angles)) {
    const row = angleRows.insertRow();
    row.dataset.angle = key;
    const name = document.createElement('th');
    name.scope = 'row';
    name.textContent = form.dataset.mode === 'moon' && key === 'azimuth' ? 'Lunar center azimuth' : labels[key];
    row.append(name);
    if (angle) row.dataset.degrees = String(angle.degrees);
    const values = angle ? [`${angle.display_degrees}°`, angle.dms, angle.display_gon] : ['Undefined', '—', '—'];
    for (const value of values) row.insertCell().textContent = value;
  }
  phase.hidden = result.illumination === undefined;
  if (!phase.hidden) {
    const additional = result.additional_correction_arcsec;
    if (additional === null) delete correction.dataset.arcsec;
    else correction.dataset.arcsec = additional;
    correction.textContent = `Additional correction (spherical offset minus legacy) ${additional === null ? 'undefined' : `${additional.toFixed(3)}″ per limb`}.`;
    correction.hidden = false;
    phase.dataset.phase = result.phase;
    phase.dataset.illumination = result.illumination;
    phase.textContent = `Geocentric phase ${result.phase_direction} (${result.phase.toFixed(2)}°) · ${result.illumination.toFixed(2)}% illuminated`;
  }
  warnings.replaceChildren(...result.warnings.map((message) => {
    const item = document.createElement('li');
    item.textContent = message === 'The airless centre is below the horizontal plane.'
      ? 'The center is below the horizontal plane before accounting for atmospheric refraction.'
      : message;
    return item;
  }));
  warnings.hidden = result.warnings.length === 0;
  resultBox.hidden = false;
}

const preset = document.querySelector('#star-preset');
preset?.addEventListener('change', () => {
  const custom = preset.value === 'custom';
  const field = document.querySelector('#hip-field');
  const input = field.querySelector('input');
  field.hidden = !custom;
  input.disabled = !custom;
  input.required = custom;
});

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  button.disabled = true;
  resultBox.hidden = true;
  status.textContent = 'Calculating…';
  const fields = new FormData(form);
  const coordinate = (axis) => ['d', 'm', 's', 'h'].map((part) => fields.get(`${axis}-${part}`));
  const request = {
    mode: form.dataset.mode,
    latitude: coordinate('lat'), longitude: coordinate('lon'),
    utc: `${fields.get('date')}T${fields.get('time')}`,
  };
  if (request.mode === 'moon') Object.assign(request, { model: fields.get('model'), elevation: fields.get('elevation') });
  else Object.assign(request, {
    target: preset ? (preset.value === 'custom' ? fields.get('hip') : preset.value) : fields.get('target'),
    temperature: fields.get('temperature'), pressure: fields.get('pressure'),
  });
  try {
    render(await calculate(request));
    status.textContent = `Result for ${request.utc.replace('T', ' ')} UTC.`;
  } catch (error) {
    status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});
if (form.dataset.mode === 'stars') {
  status.textContent = 'Loading the Stars calculator and Hipparcos catalogue…';
  calculate(null).then(() => {
    status.textContent = 'Stars calculator ready. Enter observation details and calculate.';
  }).catch((error) => {
    status.textContent = `${error.message} Select Calculate to retry.`;
  }).finally(() => {
    button.disabled = false;
  });
} else {
  button.disabled = false;
}
