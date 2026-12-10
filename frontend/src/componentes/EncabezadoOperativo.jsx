import { ENTORNO } from '../configuracion/entorno.js';
import { ROLES_RBAC } from '../constantes/catalogos.js';
import { CargadorEnLinea } from './ui/Cargador.jsx';
import Icono from './ui/Icono.jsx';

function PildoraSalud({ saludSistema }) {
  if (!saludSistema) {
    return (
      <span className="pildora-salud" title="Conectando con la API">
        <CargadorEnLinea tamano={11} />
        Conectando...
      </span>
    );
  }
  const esSaludable = saludSistema.status === 'healthy';
  const { database_postgis: postgis, solver_ortools: solver } = saludSistema.components;
  return (
    <span
      className={`pildora-salud ${esSaludable ? '' : 'degradado'}`}
      title={`PostGIS ${postgis} · Solver ${solver}`}
    >
      <span className="punto-estado" aria-hidden="true" />
      API {esSaludable ? 'operativa' : 'degradada'}
    </span>
  );
}

export default function EncabezadoOperativo({
  sesion,
  saludSistema,
  rolSeleccionado,
  estaCargando,
  cargandoDemo,
  alCambiarRol,
  alCargarDemoPuebla,
  puedeCargarDemo = true,
}) {
  return (
    <header className="encabezado-operativo">
      <div className="marca-bloque">
        <h1>TraxCopilot</h1>
        <p>Estandarizador inteligente de rutas</p>
      </div>

      <div className="controles-encabezado">
        <PildoraSalud saludSistema={saludSistema} />

        {ENTORNO.habilitarSelectorRolDemo && (
          <div className="selector-rol">
            <label htmlFor="selector-rol-rbac">Rol:</label>
            <select
              id="selector-rol-rbac"
              value={rolSeleccionado}
              onChange={(evento) => alCambiarRol(evento.target.value)}
              disabled={estaCargando}
            >
              {ROLES_RBAC.map((item) => (
                <option key={item.rol} value={item.rol}>
                  {item.etiqueta}
                </option>
              ))}
            </select>
          </div>
        )}

        {puedeCargarDemo && (
          <button
            type="button"
            className="boton boton-esmeralda"
            onClick={alCargarDemoPuebla}
            disabled={estaCargando || !sesion}
            aria-busy={cargandoDemo}
          >
            {cargandoDemo ? <CargadorEnLinea /> : <Icono nombre="play-circle" />}
            Cargar Demo Puebla (300 pax)
          </button>
        )}
      </div>
    </header>
  );
}
