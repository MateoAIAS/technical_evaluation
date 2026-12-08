import assert from "node:assert/strict";
import { test } from "node:test";
import { validarTren } from "../trenes/static/trenes/validacion.js";

const HOY = "2027-01-11";
const valido = { fecha: HOY, cinta: "negro", racimos: "22", cedula_cortero: "8433210" };

test("un tren válido no tiene errores", () => {
  assert.deepEqual(validarTren(valido, HOY), {});
  assert.deepEqual(validarTren({ ...valido, fecha: "2027-01-10" }, HOY), {});
});

test("los bordes coinciden con el servidor", () => {
  assert.deepEqual(validarTren({ ...valido, racimos: "1", cedula_cortero: "123456" }, HOY), {});
  assert.deepEqual(validarTren({ ...valido, racimos: "25", cedula_cortero: "1234567890" }, HOY), {});
});

test("cada error indica su campo", () => {
  assert.deepEqual(Object.keys(validarTren({ ...valido, racimos: "26" }, HOY)), ["racimos"]);
  assert.deepEqual(Object.keys(validarTren({ ...valido, racimos: "2.5" }, HOY)), ["racimos"]);
  assert.deepEqual(Object.keys(validarTren({ ...valido, cedula_cortero: "12345" }, HOY)), ["cedula_cortero"]);
  assert.deepEqual(Object.keys(validarTren({ ...valido, cedula_cortero: "10.451.239" }, HOY)), ["cedula_cortero"]);
  assert.deepEqual(Object.keys(validarTren({ ...valido, cinta: "rosado" }, HOY)), ["cinta"]);
  assert.deepEqual(Object.keys(validarTren({ ...valido, fecha: "2027-01-09" }, HOY)), ["fecha"]);
});
