import { ENTORNO } from '../configuracion/entorno.js';
import { ROLES_RBAC } from '../constantes/catalogos.js';

export default function EncabezadoOperativo({
  sesion,
  saludSistema,
  rolSeleccionado,
  estaCargando,
  mostrandoGobernanza,
  alCambiarRol,
  alCargarDemoPuebla,
  alAlternarGobernanza,
}) {
  const esSaludable = saludSistema?.status === 'healthy';
  const etiquetaSalud = saludSistema
    ? `API ${esSaludable ? 'Operativa' : 'Degradada'} · PostGIS ${saludSistema.components.database_postgis}`
    : 'Conectando API...';

  return (
    <header className="encabezado-operativo">
      <div className="marca-bloque">
        <h1>TraxCopilot — LIPU by TRAXION</h1>
        <p>
          Estandarizador Inteligente de Rutas (MVP TRL 5) · Motor Determinista + Copiloto IA
          Explicable
        </p>
      </div>

      <div className="controles-encabezado">
        <span className={`pildora-salud ${esSaludable ? '' : 'degradado'}`}>{etiquetaSalud}</span>

        {ENTORNO.habilitarSelectorRolDemo && (
          <div className="selector-rol">
            <label htmlFor="selector-rol-rbac">Rol RBAC:</label>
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

        <button
          type="button"
          className="boton boton-esmeralda"
          onClick={alCargarDemoPuebla}
          disabled={estaCargando || !sesion}
        >
          Cargar Demo Puebla (300 pax)
        </button>

        <button
          type="button"
          className="boton boton-secundario"
          onClick={alAlternarGobernanza}
          disabled={estaCargando || !sesion}
        >
          {mostrandoGobernanza ? 'Volver al Flujo' : 'Gobernanza y KPIs TRL 5'}
        </button>
      </div>
    </header>
  );
}
