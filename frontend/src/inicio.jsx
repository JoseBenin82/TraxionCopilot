import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import 'leaflet/dist/leaflet.css';
import './estilos/globales.css';
import Aplicacion from './Aplicacion.jsx';
import LimiteErrores from './componentes/LimiteErrores.jsx';

// Tras publicar una version nueva, un chunk antiguo deja de existir en el servidor.
// Se recarga para obtener el index.html vigente, con un intervalo minimo para evitar bucles.
const CLAVE_RECARGA = 'traxcopilot:ultima-recarga-chunk';
const INTERVALO_MINIMO_MS = 30000;

window.addEventListener('vite:preloadError', () => {
  const ultima = Number(sessionStorage.getItem(CLAVE_RECARGA) || 0);
  if (Date.now() - ultima > INTERVALO_MINIMO_MS) {
    sessionStorage.setItem(CLAVE_RECARGA, String(Date.now()));
    window.location.reload();
  }
});

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <LimiteErrores>
      <Aplicacion />
    </LimiteErrores>
  </StrictMode>
);
