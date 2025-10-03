// Validaciones y dinámicas del formulario de aviso de adopción
// Utilidades
const $ = (sel, root=document) => root.querySelector(sel);
const $$ = (sel, root=document) => Array.from(root.querySelectorAll(sel));
const setError = (field, msg) => {
  const el = document.querySelector(`[data-error-for="${field}"]`);
  if (el) el.textContent = msg || "";
};
const clearErrors = () => $$( '[data-error-for]' ).forEach(el => el.textContent = "");

// ------- COMUNAS POR REGIÓN (API) -------
async function cargarComunas(regionId, preseleccion="") {
  const comunaSel = $('#comuna');
  if (!regionId) {
    comunaSel.innerHTML = '<option value="">Seleccione una región primero</option>';
    comunaSel.setAttribute('disabled','disabled');
    return;
  }
  try {
    const resp = await fetch(API_COMUNAS_URL + regionId);
    if (!resp.ok) throw new Error('HTTP ' + resp.status);
    const data = await resp.json(); // [{id, nombre}, ...]
    comunaSel.removeAttribute('disabled');
    comunaSel.innerHTML = '<option value="">Seleccione una comuna</option>';
    for (const c of data) {
      const opt = document.createElement('option');
      opt.value = c.id;
      opt.textContent = c.nombre;
      if (preseleccion && String(preseleccion) === String(c.id)) opt.selected = true;
      comunaSel.appendChild(opt);
    }
    setError('comuna', '');
  } catch (e) {
    comunaSel.innerHTML = '<option value="">No se pudieron cargar las comunas</option>';
    comunaSel.setAttribute('disabled','disabled');
    console.error('Error comunas:', e);
  }
}

// ------- REDES DINÁMICAS -------
const MAX_REDES = 5;
function filaRed() {
  const row = document.createElement('div');
  row.className = 'row g-2 align-items-end mb-2';
  row.innerHTML = `
    <div class="col-5">
      <label class="form-label mb-1">Plataforma</label>
      <select name="contactar_por_tipo[]" class="form-select">
        <option value="">Seleccione…</option>
        <option value="whatsapp">WhatsApp</option>
        <option value="telegram">Telegram</option>
        <option value="X">X</option>
        <option value="instagram">Instagram</option>
        <option value="tiktok">TikTok</option>
        <option value="otra">Otra</option>
      </select>
    </div>
    <div class="col-6">
      <label class="form-label mb-1">Identificador</label>
      <input name="contactar_por_valor[]" type="text" class="form-control" placeholder="@usuario o número" maxlength="50" disabled>
    </div>
    <div class="col-1 d-grid">
      <button type="button" class="btn btn-outline-danger btn-sm btn-remove-red">X</button>
    </div>
  `;
  const sel = $('select', row);
  const inp = $('input', row);
  sel.addEventListener('change', () => {
    if (sel.value) { inp.disabled = false; inp.focus(); }
    else { inp.value = ''; inp.disabled = true; }
  });
  return row;
}

function initRedes() {
  const cont = $('#redesContainer');
  const btnAdd = $('#agregarRed');
  cont.addEventListener('click', e => {
    if (e.target.classList.contains('btn-remove-red')) {
      e.target.closest('.row').remove();
      setError('redes', '');
    }
  });
  btnAdd.addEventListener('click', () => {
    const filas = $$('.row', cont);
    if (filas.length >= MAX_REDES) { setError('redes','Máximo 5 formas de contacto.'); return; }
    setError('redes','');
    cont.appendChild(filaRed());
  });
  // fila inicial si está vacío
  if ($$('.row', cont).length === 0) cont.appendChild(filaRed());
}
// ------- FOTOS DINÁMICAS -------
const MAX_FOTOS = 5;
function inputFoto() {
  const wrap = document.createElement('div');
  wrap.className = 'input-group mb-2';
  wrap.innerHTML = `
    <input type="file" name="foto" accept="image/*" class="form-control">
    <button type="button" class="btn btn-outline-danger btn-remove-foto">Quitar</button>
  `;
  return wrap;
}
function initFotos() {
  const cont = $('#fotosContainer');
  const btnAdd = $('#agregarFoto');
  cont.addEventListener('click', e => {
    if (e.target.classList.contains('btn-remove-foto')) {
      e.target.closest('.input-group').remove();
      setError('fotos','');
    }
  });
  btnAdd.addEventListener('click', () => {
    const qty = $$('input[type="file"][name="foto"]', cont).length;
    if (qty >= MAX_FOTOS) { setError('fotos','Se permiten máximo 5 fotos.'); return; }
    setError('fotos','');
    cont.appendChild(inputFoto());
  });
  // input inicial si está vacío
  if ($$('input[name="foto"]', cont).length === 0) cont.appendChild(inputFoto());
}

// ------- VALIDACIONES -------
function validar() {
  clearErrors();
  let ok = true;

  const region = $('#region').value.trim();
  if (!region) { setError('region','Seleccione una región.'); ok = false; }

  const comuna = $('#comuna').value.trim();
  if (!comuna) { setError('comuna','Seleccione una comuna.'); ok = false; }

  const sector = $('#sector').value.trim();
  if (sector.length > 100) { setError('sector','Máximo 100 caracteres.'); ok = false; }

  const nombre = $('#nombre').value.trim();
  if (nombre.length < 3 || nombre.length > 200) { setError('nombre','Entre 3 y 200 caracteres.'); ok = false; }

  const email = $('#email').value.trim();
  const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) && email.length <= 100;
  if (!emailOk) { setError('email','Email inválido o muy largo (≤100).'); ok = false; }

  const cel = $('#celular').value.trim();
  if (cel) {
    const celOk = /^\+\d{3}\.\d{8,10}$/.test(cel);
    if (!celOk) { setError('celular','Formato esperado +NNN.NNNNNNNN'); ok = false; }
  }

  const tipo = $('#tipo_mascota').value.trim();
  if (!tipo) { setError('tipo_mascota','Seleccione tipo (gato o perro).'); ok = false; }

  const cantidad = parseInt($('#cantidad').value, 10);
  if (!(Number.isInteger(cantidad) && cantidad >= 1)) { setError('cantidad','Ingrese entero ≥ 1.'); ok = false; }

  const edad = parseInt($('#edad').value, 10);
  if (!(Number.isInteger(edad) && edad >= 1)) { setError('edad','Ingrese entero ≥ 1.'); ok = false; }

  const unidad = $('#unidad_medida_edad').value.trim();
  if (!unidad) { setError('unidad_medida_edad','Seleccione unidad de edad.'); ok = false; }

  const fe = $('#fecha_disponible').value; // datetime-local
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(fe)) {
    setError('fecha_disponible','Formato esperado AAAA-MM-DDTHH:MM'); ok = false;
  }

  // Fotos min 1, max 5 (max se controla al agregar)
  const fotosInputs = $$('input[type="file"][name="foto"]', $('#fotosContainer'));
  const seleccionadas = fotosInputs.filter(inp => inp.files && inp.files.length > 0).length;
  if (seleccionadas < 1) { setError('fotos','Seleccione al menos 1 foto.'); ok = false; }

  // Redes: si hay plataforma seleccionada, exige 4..50 chars
  const filas = $$('.row', $('#redesContainer'));
  for (const fila of filas) {
    const medio = $('select[name="contactar_por_tipo[]"]', fila)?.value || "";
    const val = $('input[name="contactar_por_valor[]"]', fila)?.value.trim() || "";
    if (medio && (val.length < 4 || val.length > 50)) {
      setError('redes','Cada identificador debe tener entre 4 y 50 caracteres.');
      ok = false; break;
    }
  }

  return ok;
}

// ------- CONFIRMACIÓN Y SUBMIT -------
function initFormulario() {
  // API comunas
 const regionSel = document.getElementById('region'); 
 regionSel.addEventListener('change', e => cargarComunas(e.target.value, ""));

  // Si venimos de POST con errores y hay valores previos:
  if (regionSel.value) { cargarComunas(regionSel.value, COMUNA_SELECCIONADA || ""); }

  // Redes y Fotos
  initRedes();
  initFotos();

  // Modal de confirmación
  const form = $('#formAviso');
  const backdrop = $('#confirmBackdrop');
  const btnYes = $('#confirmYes');
  const btnNo = $('#confirmNo');

// Enviar directo si pasa las validaciones
document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('formAviso');
  form.addEventListener('submit', (e) => {
    if (!validar()) {
      e.preventDefault();        // bloquea solo si hay errores
    }
    // si validar() devuelve true, NO hagas preventDefault -> el form se envía normal
  });
});


btnYes.addEventListener('click', () => {
  backdrop.classList.remove('show');
  form.submit(); // ahora sí, envío real
});
btnNo.addEventListener('click', () => backdrop.classList.remove('show'));
}

document.addEventListener('DOMContentLoaded', initFormulario);
