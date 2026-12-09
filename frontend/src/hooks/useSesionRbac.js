import { useCallback, useEffect, useState } from 'react';
import { ROLES_RBAC } from '../constantes/catalogos.js';
import { consultarSaludServicio, solicitarTokenRbac } from '../servicios/servicioTraxCopilot.js';

const fueCancelada = (senal) => Boolean(senal?.aborted);

async function obtenerSesionYSalud(perfil, senal) {
  const [respuestaToken, respuestaSalud] = await Promise.all([
    solicitarTokenRbac(perfil.usuarioId, perfil.rol, perfil.etiqueta, senal),
    consultarSaludServicio(senal),
  ]);
  return {
    sesion: {
      token: respuestaToken.access_token,
      usuarioId: respuestaToken.actor_id,
      rol: respuestaToken.role,
      nombreMostrar: respuestaToken.display_name,
    },
    salud: respuestaSalud,
  };
}

export function useSesionRbac() {
  const [sesion, setSesion] = useState(null);
  const [saludSistema, setSaludSistema] = useState(null);
  const [rolSeleccionado, setRolSeleccionado] = useState(ROLES_RBAC[0].rol);
  const [estaAutenticando, setEstaAutenticando] = useState(true);
  const [errorSesion, setErrorSesion] = useState('');

  const autenticarConRol = useCallback(async (rolObjetivo, senal = null) => {
    const perfil = ROLES_RBAC.find((item) => item.rol === rolObjetivo) || ROLES_RBAC[0];
    setEstaAutenticando(true);
    setErrorSesion('');
    try {
      const { sesion: nuevaSesion, salud } = await obtenerSesionYSalud(perfil, senal);
      setSesion(nuevaSesion);
      setSaludSistema(salud);
      setRolSeleccionado(perfil.rol);
    } catch (error) {
      // El cliente HTTP convierte AbortError en ErrorSolicitudApi; se ignora si la cancelo el efecto.
      if (!fueCancelada(senal)) {
        setErrorSesion(error?.message || 'No fue posible iniciar sesion RBAC.');
      }
    } finally {
      if (!fueCancelada(senal)) {
        setEstaAutenticando(false);
      }
    }
  }, []);

  useEffect(() => {
    const controlador = new AbortController();
    autenticarConRol(ROLES_RBAC[0].rol, controlador.signal);
    return () => controlador.abort();
  }, [autenticarConRol]);

  const cambiarRol = useCallback(
    async (nuevoRol) => {
      await autenticarConRol(nuevoRol);
    },
    [autenticarConRol]
  );

  return {
    sesion,
    saludSistema,
    rolSeleccionado,
    estaAutenticando,
    errorSesion,
    cambiarRol,
  };
}
