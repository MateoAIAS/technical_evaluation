// Mismas reglas que trenes/serializers.py. El servidor sigue siendo la autoridad.
export const CINTAS = ["azul", "blanco", "amarillo", "verde", "café",
  "negro", "naranja", "rojo", "morado", "gris"];

export function validarTren(datos, hoy) {
  const errores = {};
  const ayer = new Date(hoy + "T12:00:00");
  ayer.setDate(ayer.getDate() - 1);
  const fechaAyer = ayer.toISOString().slice(0, 10);
  if (datos.fecha !== hoy && datos.fecha !== fechaAyer) {
    errores.fecha = "La fecha debe ser hoy o ayer.";
  }
  if (!CINTAS.includes(datos.cinta)) {
    errores.cinta = "Elija una cinta.";
  }
  if (!/^\d+$/.test(String(datos.racimos)) || datos.racimos < 1 || datos.racimos > 25) {
    errores.racimos = "Los racimos deben estar entre 1 y 25.";
  }
  if (!/^\d{6,10}$/.test(datos.cedula_cortero || "")) {
    errores.cedula_cortero = "La cédula debe tener de 6 a 10 dígitos, sin puntos ni espacios.";
  }
  return errores;
}
