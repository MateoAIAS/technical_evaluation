import { validarTren } from "./validacion.js";

const $ = (id) => document.getElementById(id);
const form = $("form-tren");
const hoy = form.dataset.hoy;
let token = "";
let clave = null;

function api(url, opciones = {}) {
  return fetch(url, {
    ...opciones,
    headers: { "Authorization": `Bearer ${token}`, "Content-Type": "application/json",
      ...(opciones.headers || {}) },
  });
}

function limpiarErrores() {
  for (const campo of ["fecha", "cinta", "racimos", "cedula_cortero"]) {
    $(`error-${campo}`).textContent = "";
    const entrada = form.querySelector(`[name="${campo}"]`);
    entrada.removeAttribute("aria-invalid");
  }
}

function mostrarErrores(errores) {
  let primero = null;
  for (const [campo, mensaje] of Object.entries(errores)) {
    const nodo = $(`error-${campo}`);
    if (!nodo) continue;
    nodo.textContent = mensaje;
    const entrada = form.querySelector(`[name="${campo}"]`);
    entrada.setAttribute("aria-invalid", "true");
    primero = primero || entrada;
  }
  if (primero) primero.focus();
}

async function cargarEnPie() {
  token = $("sesion").value;
  const lote = $("lote").value;
  const fecha = form.fecha.value;
  if (!token || !lote) return;
  const r = await api(`/api/v1/lotes/${lote}/racimos-en-pie?fecha=${fecha}`);
  const cuerpo = $("tabla-en-pie");
  cuerpo.innerHTML = "";
  if (!r.ok) { $("resultado").textContent = "No se pudo cargar el lote."; return; }
  for (const c of (await r.json()).cohortes) {
    const fila = cuerpo.insertRow();
    for (const v of [c.cinta, c.semana_encinte, c.edad_semanas, c.en_pie, c.estado]) {
      fila.insertCell().textContent = v;
    }
  }
}

form.addEventListener("input", () => { clave = null; });
for (const id of ["sesion", "lote"]) $(id).addEventListener("change", cargarEnPie);
form.fecha.addEventListener("change", cargarEnPie);

form.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  limpiarErrores();
  const datos = {
    fecha: form.fecha.value,
    cinta: form.cinta.value,
    racimos: Number(form.racimos.value),
    cedula_cortero: form.cedula_cortero.value.trim(),
  };
  const errores = validarTren({ ...datos, racimos: form.racimos.value }, hoy);
  if (Object.keys(errores).length) { mostrarErrores(errores); return; }
  // La clave se conserva para los reintentos del mismo tren y cambia con cada tren nuevo.
  clave = clave || crypto.randomUUID();
  const r = await api(`/api/v1/lotes/${$("lote").value}/trenes`, {
    method: "POST", body: JSON.stringify(datos), headers: { "Idempotency-Key": clave },
  });
  const respuesta = await r.json();
  const resultado = $("resultado");
  if (r.status === 201 || r.status === 200) {
    resultado.textContent = `Tren registrado: ${respuesta.racimos} racimos, cinta ${respuesta.cinta}, ` +
      `cortero ${respuesta.cortero}. Quedan ${respuesta.en_pie_cohorte} en pie.`;
    form.cedula_cortero.value = "";
    form.racimos.value = "";
    clave = null;
    cargarEnPie();
  } else if (r.status === 400) {
    mostrarErrores(Object.fromEntries(respuesta.errores.map((e) => [e.campo, e.mensaje])));
  } else if (r.status === 409) {
    const validas = respuesta.cosechables.filter((c) => c.en_pie > 0)
      .map((c) => `${c.cinta} (${c.en_pie} en pie)`).join(", ");
    resultado.textContent = `Rechazado: ${respuesta.mensaje} Cintas válidas: ${validas}.`;
    mostrarErrores({ [respuesta.motivo === "SALDO_INSUFICIENTE" ? "racimos" : "cinta"]: respuesta.mensaje });
    clave = null;
  } else {
    resultado.textContent = respuesta.mensaje || "No se pudo registrar. Intente de nuevo.";
  }
});
