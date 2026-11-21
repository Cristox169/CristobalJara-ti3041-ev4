// Probador de la API REST (ES4). Llama a la API real y compara código esperado vs obtenido.
// El token vive solo en memoria: no se guarda en localStorage ni en cookies.
(() => {
  const salida = document.getElementById('api-salida');
  if (!salida) return;
  const estadoToken = document.getElementById('api-token-estado');
  const estado = { access: null, refresh: null, ultimoId: null, categoria: null, existente: null };

  const hoy = () => new Date().toLocaleTimeString('es-CL');

  function registrar(titulo, esperado, obtenido, cuerpo) {
    const vacio = salida.querySelector('.es4-vacio');
    if (vacio) vacio.remove();
    const lista = Array.isArray(esperado) ? esperado : [esperado];
    const ok = lista.includes(obtenido);
    const caja = document.createElement('article');
    caja.className = 'es4-resp ' + (ok ? 'es4-ok' : 'es4-falla');
    const cab = document.createElement('header');
    const t = document.createElement('strong');
    t.textContent = titulo;
    const r = document.createElement('span');
    r.textContent = `esperado ${lista.join(' o ')} · obtenido ${obtenido} · ${ok ? 'OK' : 'REVISAR'} · ${hoy()}`;
    cab.append(t, r);
    caja.append(cab);
    if (cuerpo !== undefined && cuerpo !== null) {
      const pre = document.createElement('pre');
      let texto = typeof cuerpo === 'string' ? cuerpo : JSON.stringify(cuerpo, null, 2);
      if (texto.length > 900) texto = texto.slice(0, 900) + '\n… (recortado)';
      pre.textContent = texto;
      caja.append(pre);
    }
    salida.prepend(caja);
  }

  async function llamar(metodo, ruta, { cuerpo, token = true } = {}) {
    const headers = { Accept: 'application/json' };
    if (cuerpo !== undefined) headers['Content-Type'] = 'application/json';
    if (token && estado.access) headers.Authorization = 'Bearer ' + estado.access;
    try {
      const resp = await fetch(ruta, {
        method: metodo,
        headers,
        body: cuerpo !== undefined ? JSON.stringify(cuerpo) : undefined,
      });
      const texto = await resp.text();
      let datos = texto;
      try { datos = texto ? JSON.parse(texto) : null; } catch (e) { /* respuesta no JSON */ }
      return { codigo: resp.status, datos };
    } catch (e) {
      return { codigo: 0, datos: 'No se pudo conectar con el servidor: ' + e.message };
    }
  }

  function pintarToken() {
    const activo = Boolean(estado.access);
    estadoToken.dataset.activo = activo ? 'si' : 'no';
    estadoToken.textContent = activo
      ? 'Token activo: la escritura usará Authorization: Bearer …' + estado.access.slice(-8)
      : 'Sin token: la escritura responderá 401.';
  }

  async function cargarReferencias() {
    if (estado.categoria && estado.existente) return true;
    const { codigo, datos } = await llamar('GET', '/api/productos/', { token: false });
    if (codigo !== 200 || !Array.isArray(datos) || !datos.length) {
      registrar('GET /api/productos/ (datos de referencia)', 200, codigo, datos);
      return false;
    }
    estado.categoria = datos[0].categoria;
    estado.existente = datos[0].id;
    return true;
  }

  const esperadoEscritura = (normal) => (estado.access ? normal : 401);
  const skuNuevo = () => 'WEB-' + Date.now().toString(36).toUpperCase();
  const productoBase = (extra = {}) => ({
    sku: skuNuevo(),
    nombre: 'Producto de prueba ES4',
    descripcion: 'Creado desde el probador de la página API REST',
    categoria: estado.categoria,
    punto_reorden: 3,
    precio: '12990.00',
    stock: '25.00',
    ...extra,
  });

  const acciones = {
    async token() {
      const { codigo, datos } = await llamar('POST', '/api/token/', {
        token: false,
        cuerpo: {
          username: document.getElementById('api-usuario').value,
          password: document.getElementById('api-clave').value,
        },
      });
      if (codigo === 200) { estado.access = datos.access; estado.refresh = datos.refresh; }
      pintarToken();
      registrar('POST /api/token/', 200, codigo, codigo === 200 ? { access: '…' + datos.access.slice(-12), refresh: '…' + datos.refresh.slice(-12) } : datos);
    },
    async refrescar() {
      if (!estado.refresh) { registrar('POST /api/token/refresh/', 200, 'sin refresh (obtén el token primero)'); return; }
      const { codigo, datos } = await llamar('POST', '/api/token/refresh/', { token: false, cuerpo: { refresh: estado.refresh } });
      if (codigo === 200) { estado.access = datos.access; if (datos.refresh) estado.refresh = datos.refresh; pintarToken(); }
      registrar('POST /api/token/refresh/', 200, codigo, codigo === 200 ? { access: '…' + datos.access.slice(-12) } : datos);
    },
    salir() {
      estado.access = estado.refresh = null;
      pintarToken();
      registrar('Cierre de sesión local', 'ok', 'ok', 'Token descartado de la memoria.');
    },
    async listar() {
      const { codigo, datos } = await llamar('GET', '/api/productos/', { token: false });
      const resumen = Array.isArray(datos) ? { total: datos.length, primer_producto: datos[0] } : datos;
      registrar('GET /api/productos/', 200, codigo, resumen);
    },
    async detalle() {
      if (!(await cargarReferencias())) return;
      const { codigo, datos } = await llamar('GET', `/api/productos/${estado.existente}/`, { token: false });
      registrar(`GET /api/productos/${estado.existente}/`, 200, codigo, datos);
    },
    async detalle404() {
      const { codigo, datos } = await llamar('GET', '/api/productos/999999/', { token: false });
      registrar('GET /api/productos/999999/', 404, codigo, datos);
    },
    async crear() {
      if (!(await cargarReferencias())) return;
      const { codigo, datos } = await llamar('POST', '/api/productos/', { cuerpo: productoBase() });
      if (codigo === 201) estado.ultimoId = datos.id;
      registrar('POST /api/productos/ (válido)', esperadoEscritura(201), codigo, datos);
    },
    async invalido() {
      if (!(await cargarReferencias())) return;
      const { codigo, datos } = await llamar('POST', '/api/productos/', { cuerpo: productoBase({ nombre: 'ab', precio: '-5' }) });
      registrar('POST /api/productos/ (nombre corto, precio negativo)', esperadoEscritura(400), codigo, datos);
    },
    async put() {
      if (!estado.ultimoId) { registrar('PUT /api/productos/<id>/', 200, 'primero crea un producto'); return; }
      const cuerpo = productoBase({ nombre: 'Producto actualizado ES4', precio: '9990.00', stock: '10.00' });
      const { codigo, datos } = await llamar('PUT', `/api/productos/${estado.ultimoId}/`, { cuerpo });
      registrar(`PUT /api/productos/${estado.ultimoId}/`, esperadoEscritura(200), codigo, datos);
    },
    async patch() {
      if (!estado.ultimoId) { registrar('PATCH /api/productos/<id>/', 200, 'primero crea un producto'); return; }
      const { codigo, datos } = await llamar('PATCH', `/api/productos/${estado.ultimoId}/`, { cuerpo: { precio: '8990.00' } });
      registrar(`PATCH /api/productos/${estado.ultimoId}/`, esperadoEscritura(200), codigo, datos);
    },
    async eliminar() {
      if (!estado.ultimoId) { registrar('DELETE /api/productos/<id>/', 204, 'primero crea un producto'); return; }
      const id = estado.ultimoId;
      const { codigo, datos } = await llamar('DELETE', `/api/productos/${id}/`);
      if (codigo === 204) estado.ultimoId = null;
      registrar(`DELETE /api/productos/${id}/`, esperadoEscritura(204), codigo, datos);
    },
    async sintoken() {
      if (!(await cargarReferencias())) return;
      const { codigo, datos } = await llamar('POST', '/api/productos/', { token: false, cuerpo: productoBase() });
      registrar('POST /api/productos/ SIN token', 401, codigo, datos);
    },
    limpiar() {
      salida.replaceChildren();
      const p = document.createElement('p');
      p.className = 'es4-vacio';
      p.textContent = 'Aquí aparecerá cada request con su código esperado y el obtenido.';
      salida.append(p);
    },
  };

  document.querySelectorAll('[data-accion]').forEach((boton) => {
    boton.addEventListener('click', async () => {
      const accion = acciones[boton.dataset.accion];
      if (!accion) return;
      boton.disabled = true;
      try { await accion(); } finally { boton.disabled = false; }
    });
  });
  pintarToken();
})();
