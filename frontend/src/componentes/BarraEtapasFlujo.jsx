import { etapasVisiblesRol } from '../constantes/permisosRol.js';
import Icono from './ui/Icono.jsx';

export default function BarraEtapasFlujo({
  etapaActiva,
  escenarioActivo,
  resultadoDemanda,
  reglasIa,
  rutasOptimizadas,
  etapasCompletadas,
  alSeleccionarEtapa,
  rolActual,
}) {
  const gate1Ok = Boolean(resultadoDemanda || (escenarioActivo?.total_passengers || 0) > 0);
  const gate2Ok = reglasIa.every(
    (regla) => regla.validation_status !== 'BLOQUEADA_CONFLICTO_REGLA_DURA'
  );
  const gate3Ok =
    rutasOptimizadas.length > 0 &&
    rutasOptimizadas.every((ruta) => ruta.nom087_validation.compliant);
  const gate4Ok =
    escenarioActivo?.status === 'APROBADO' || escenarioActivo?.status === 'PUBLICADO_TAAS';
  const gate5Ok = escenarioActivo?.status === 'PUBLICADO_TAAS';

  const gates = [
    { id: 'g1', texto: 'Gate 1: ARCO / PII Drop', cumplido: gate1Ok },
    { id: 'g2', texto: 'Gate 2: Integridad Normativa', cumplido: gate2Ok },
    { id: 'g3', texto: 'Gate 3: 100% NOM-087', cumplido: gate3Ok },
    { id: 'g4', texto: 'Gate 4: Aprobacion Humana', cumplido: gate4Ok },
    { id: 'g5', texto: 'Gate 5: Publicacion TaaS', cumplido: gate5Ok },
  ];

  return (
    <nav className="barra-etapas" aria-label="Etapas del flujo operativo">
      <div className="lista-etapas">
        {etapasVisiblesRol(rolActual).map((etapa) => {
          const completada = etapasCompletadas.has(etapa.id);
          const activa = etapaActiva === etapa.id;
          return (
            <button
              key={etapa.id}
              type="button"
              className={`boton-etapa ${completada ? 'completada' : 'pendiente'} ${activa ? 'activa' : ''}`}
              aria-current={activa ? 'step' : undefined}
              aria-label={`Etapa ${etapa.id}: ${etapa.titulo}, ${completada ? 'completada' : 'pendiente'}`}
              title={etapa.subtitulo}
              onClick={() => alSeleccionarEtapa(etapa.id)}
            >
              <Icono nombre={completada ? 'check' : etapa.icono} tamano={15} />
              <span className="etapa-titulo">
                {etapa.id}. {etapa.titulo}
              </span>
              <span className="etapa-detalle" aria-hidden="true">
                <span className="etapa-subtitulo">{etapa.subtitulo}</span>
              </span>
            </button>
          );
        })}
      </div>

      <div className="barra-gates">
        {gates.map((gate) => (
          <span
            key={gate.id}
            className={`insignia-gate ${gate.cumplido ? 'aprobado' : 'bloqueado'}`}
            title={gate.cumplido ? 'Cumplido' : 'Pendiente'}
          >
            <Icono nombre={gate.cumplido ? 'check-circle' : 'clock'} tamano={13} />
            {gate.texto}
            <span className="texto-oculto">{gate.cumplido ? ' (cumplido)' : ' (pendiente)'}</span>
          </span>
        ))}
      </div>
    </nav>
  );
}
