const PREFIJO = '#/';

export function leerTabDeHash(idsValidos) {
  const id = window.location.hash.replace(PREFIJO, '');
  return idsValidos.includes(id) ? id : null;
}

/**
 * Mantiene la pestana activa en el hash de la URL para que sobreviva a un refresh.
 * El hash no llega al servidor, por lo que no requiere reglas de reescritura.
 * Devuelve la funcion que libera los listeners.
 */
export function sincronizarTabConHash(store, idsValidos) {
  const escribirHash = ({ idActiva }) => {
    const destino = `${PREFIJO}${idActiva}`;
    if (window.location.hash !== destino) {
      window.history.replaceState(null, '', destino);
    }
  };
  const alCambiarHash = () => {
    const id = leerTabDeHash(idsValidos);
    if (id) {
      store.getState().seleccionar(id);
    }
  };

  escribirHash(store.getState());
  const cancelarSuscripcion = store.subscribe(escribirHash);
  window.addEventListener('hashchange', alCambiarHash);
  return () => {
    cancelarSuscripcion();
    window.removeEventListener('hashchange', alCambiarHash);
  };
}
