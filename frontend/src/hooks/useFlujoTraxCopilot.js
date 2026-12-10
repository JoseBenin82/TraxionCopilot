import { useCallback, useEffect, useState } from 'react';
import { ESCENARIO_DEMO_PUEBLA, RUTAS_AS_IS_DEMO_PUEBLA } from '../constantes/catalogos.js';
import {
  ajustarParadasManualApi,
  aprobarEscenarioApi,
  aprobarExcepcionPlantillaApi,
  asignarPlantillaApi,
  auditarRutasAsIsApi,
  auditarRutasAsIsArchivoApi,
  cargarDemandaApi,
  confirmarReglaIaApi,
  consultarBitacoraApi,
  consultarKpisServicioApi,
  crearEscenarioApi,
  descargarErroresDemandaCsvApi,
  descargarGeojsonApi,
  descargarManifiestoApi,
  descargarReporteImpactoApi,
  descargarResumenFlotaApi,
  explicarRutasIaApi,
  listarEscenariosApi,
  listarPlantillasApi,
  listarReglasEscenarioApi,
  listarRutasEscenarioApi,
  obtenerEscenarioApi,
  obtenerTableroImpactoApi,
  optimizarRutasApi,
  parsearReglasIaApi,
  publicarTaasApi,
  registrarDecisionRutaApi,
} from '../servicios/servicioTraxCopilot.js';
import {
  construirArchivoCsvDemoPuebla,
  descargarArchivoTexto,
} from '../utilidades/formateadores.js';

export function useFlujoTraxCopilot(token) {
  const [etapaActiva, setEtapaActiva] = useState(1);
  const [escenarios, setEscenarios] = useState([]);
  const [escenarioActivo, setEscenarioActivo] = useState(null);
  const [plantillas, setPlantillas] = useState([]);
  const [resultadoDemanda, setResultadoDemanda] = useState(null);
  const [asignacionPlantilla, setAsignacionPlantilla] = useState(null);
  const [auditoriaAsIs, setAuditoriaAsIs] = useState(null);
  const [reglasIa, setReglasIa] = useState([]);
  const [ultimaRespuestaParseo, setUltimaRespuestaParseo] = useState(null);
  const [resultadoOptimizacion, setResultadoOptimizacion] = useState(null);
  const [rutasOptimizadas, setRutasOptimizadas] = useState([]);
  const [explicacionRutas, setExplicacionRutas] = useState(null);
  const [advertenciasAjuste, setAdvertenciasAjuste] = useState([]);
  const [tableroImpacto, setTableroImpacto] = useState(null);
  const [resultadoPublicacion, setResultadoPublicacion] = useState(null);
  const [bitacoraAuditoria, setBitacoraAuditoria] = useState([]);
  const [kpisServicio, setKpisServicio] = useState(null);
  const [estaCargando, setEstaCargando] = useState(false);
  const [notificacion, setNotificacion] = useState(null);
  const [errorOperativo, setErrorOperativo] = useState(null);

  const notificarExito = useCallback((mensaje) => {
    setErrorOperativo(null);
    setNotificacion({ tipo: 'exito', mensaje });
  }, []);

  const registrarError = useCallback((error) => {
    setNotificacion(null);
    setErrorOperativo({
      mensaje: error?.message || 'Error inesperado durante la operacion.',
      detalles: error?.detalles || null,
    });
  }, []);

  const ejecutarAccion = useCallback(
    async (accion) => {
      setEstaCargando(true);
      setErrorOperativo(null);
      try {
        return await accion();
      } catch (error) {
        registrarError(error);
        return null;
      } finally {
        setEstaCargando(false);
      }
    },
    [registrarError]
  );

  const recargarCatalogosBase = useCallback(async () => {
    if (!token) {
      return;
    }
    await ejecutarAccion(async () => {
      const [listaEsc, listaPlantillas] = await Promise.all([
        listarEscenariosApi(token),
        listarPlantillasApi(token),
      ]);
      setEscenarios(listaEsc.items);
      setPlantillas(listaPlantillas);
    });
  }, [token, ejecutarAccion]);

  useEffect(() => {
    recargarCatalogosBase();
  }, [recargarCatalogosBase]);

  const seleccionarEscenario = useCallback(
    async (escenarioId) => {
      await ejecutarAccion(async () => {
        const [detalle, reglas, rutas] = await Promise.all([
          obtenerEscenarioApi(token, escenarioId),
          listarReglasEscenarioApi(token, escenarioId),
          listarRutasEscenarioApi(token, escenarioId),
        ]);
        setEscenarioActivo(detalle);
        setReglasIa(reglas);
        setRutasOptimizadas(rutas);
        setAuditoriaAsIs(null);
        setExplicacionRutas(null);
        setTableroImpacto(null);
        setResultadoPublicacion(null);
        notificarExito(`Escenario '${detalle.name}' cargado.`);
      });
    },
    [token, ejecutarAccion, notificarExito]
  );

  const crearEscenario = useCallback(
    async (carga) => {
      return ejecutarAccion(async () => {
        const creado = await crearEscenarioApi(token, carga);
        setEscenarioActivo(creado);
        setEscenarios((previos) => [creado, ...previos]);
        setResultadoDemanda(null);
        setAuditoriaAsIs(null);
        setRutasOptimizadas([]);
        setReglasIa([]);
        setTableroImpacto(null);
        notificarExito(`Escenario '${creado.name}' creado en estado BORRADOR.`);
        return creado;
      });
    },
    [token, ejecutarAccion, notificarExito]
  );

  const cargarDemanda = useCallback(
    async (archivo, proyectarNodoVial) => {
      if (!escenarioActivo) {
        return;
      }
      await ejecutarAccion(async () => {
        const resp = await cargarDemandaApi(
          token,
          escenarioActivo.scenario_id,
          archivo,
          proyectarNodoVial
        );
        const actualizado = await obtenerEscenarioApi(token, escenarioActivo.scenario_id);
        setResultadoDemanda(resp);
        setEscenarioActivo(actualizado);
        notificarExito(
          `Gate 1 completado: ${resp.valid_passengers_ingested} pasajeros anonimizados (${resp.pii_columns_dropped.length} columnas PII eliminadas).`
        );
      });
    },
    [token, escenarioActivo, ejecutarAccion, notificarExito]
  );

  const cargarDemoPueblaCompleta = useCallback(async () => {
    await ejecutarAccion(async () => {
      const creado = await crearEscenarioApi(token, ESCENARIO_DEMO_PUEBLA);
      const archivoDemo = construirArchivoCsvDemoPuebla();
      const demanda = await cargarDemandaApi(token, creado.scenario_id, archivoDemo, true);
      const plantilla = await asignarPlantillaApi(token, creado.scenario_id, {
        template_id: 'TPL-IND-01',
      });
      const auditoria = await auditarRutasAsIsApi(
        token,
        creado.scenario_id,
        RUTAS_AS_IS_DEMO_PUEBLA
      );
      const actualizado = await obtenerEscenarioApi(token, creado.scenario_id);
      setEscenarioActivo(actualizado);
      setEscenarios((previos) => [actualizado, ...previos]);
      setResultadoDemanda(demanda);
      setAsignacionPlantilla(plantilla);
      setAuditoriaAsIs(auditoria);
      setRutasOptimizadas([]);
      setReglasIa([]);
      setExplicacionRutas(null);
      setTableroImpacto(null);
      setResultadoPublicacion(null);
      setEtapaActiva(3);
      notificarExito(
        `Demo Puebla lista: ${demanda.valid_passengers_ingested} pasajeros anonimizados, ${demanda.invalid_rows_isolated} filas aisladas y Auditoria As-Is (${auditoria.standardization_score}/100).`
      );
    });
  }, [token, ejecutarAccion, notificarExito]);

  const descargarErroresCsv = useCallback(async () => {
    if (!escenarioActivo) {
      return;
    }
    await ejecutarAccion(async () => {
      const texto = await descargarErroresDemandaCsvApi(token, escenarioActivo.scenario_id);
      descargarArchivoTexto(texto, 'errores_demanda.csv', 'text/csv;charset=utf-8');
    });
  }, [token, escenarioActivo, ejecutarAccion]);

  const asignarPlantilla = useCallback(
    async (plantillaId, reglasBlandas, justificacion) => {
      if (!escenarioActivo) {
        return;
      }
      await ejecutarAccion(async () => {
        const resp = await asignarPlantillaApi(token, escenarioActivo.scenario_id, {
          template_id: plantillaId,
          soft_rule_overrides: reglasBlandas,
          exception_justification: justificacion || null,
        });
        const actualizado = await obtenerEscenarioApi(token, escenarioActivo.scenario_id);
        setAsignacionPlantilla(resp);
        setEscenarioActivo(actualizado);
        notificarExito(
          `Plantilla ${resp.template_id} v${resp.template_version} asignada (${resp.status}).`
        );
      });
    },
    [token, escenarioActivo, ejecutarAccion, notificarExito]
  );

  const resolverExcepcionPlantilla = useCallback(
    async (excepcionId, aprobada, justificacion) => {
      if (!escenarioActivo) {
        return;
      }
      await ejecutarAccion(async () => {
        const actualizada = await aprobarExcepcionPlantillaApi(
          token,
          escenarioActivo.scenario_id,
          excepcionId,
          aprobada,
          justificacion
        );
        setAsignacionPlantilla((previa) => {
          if (!previa) {
            return previa;
          }
          return {
            ...previa,
            status: aprobada ? 'APLICADA' : previa.status,
            exceptions: previa.exceptions.map((item) =>
              item.exception_id === excepcionId ? actualizada : item
            ),
          };
        });
        notificarExito(`Excepcion ${excepcionId} marcada como ${actualizada.status}.`);
      });
    },
    [token, escenarioActivo, ejecutarAccion, notificarExito]
  );

  const ejecutarAuditoriaAsIs = useCallback(
    async (archivoOJson) => {
      if (!escenarioActivo) {
        return;
      }
      await ejecutarAccion(async () => {
        const resp =
          archivoOJson instanceof File
            ? await auditarRutasAsIsArchivoApi(token, escenarioActivo.scenario_id, archivoOJson)
            : await auditarRutasAsIsApi(token, escenarioActivo.scenario_id, archivoOJson);
        const actualizado = await obtenerEscenarioApi(token, escenarioActivo.scenario_id);
        setAuditoriaAsIs(resp);
        setEscenarioActivo(actualizado);
        notificarExito(
          `Auditoria As-Is concluida: Score ${resp.standardization_score}/100 con ${resp.findings.length} hallazgos.`
        );
      });
    },
    [token, escenarioActivo, ejecutarAccion, notificarExito]
  );

  const enviarReglaCopiloto = useCallback(
    async (instruccion) => {
      if (!escenarioActivo) {
        return;
      }
      await ejecutarAccion(async () => {
        const resp = await parsearReglasIaApi(token, escenarioActivo.scenario_id, instruccion);
        const lista = await listarReglasEscenarioApi(token, escenarioActivo.scenario_id);
        setUltimaRespuestaParseo(resp);
        setReglasIa(lista);
        notificarExito(`Copiloto IA respondio con estado ${resp.status}.`);
      });
    },
    [token, escenarioActivo, ejecutarAccion, notificarExito]
  );

  const confirmarReglaIa = useCallback(
    async (reglaId) => {
      if (!escenarioActivo) {
        return;
      }
      await ejecutarAccion(async () => {
        await confirmarReglaIaApi(token, escenarioActivo.scenario_id, reglaId);
        const lista = await listarReglasEscenarioApi(token, escenarioActivo.scenario_id);
        setReglasIa(lista);
        notificarExito(`Regla ${reglaId} confirmada e incorporada al solver determinista.`);
      });
    },
    [token, escenarioActivo, ejecutarAccion, notificarExito]
  );

  const ejecutarOptimizacionVrp = useCallback(
    async (opciones) => {
      if (!escenarioActivo) {
        return;
      }
      await ejecutarAccion(async () => {
        const resp = await optimizarRutasApi(token, {
          scenario_id: escenarioActivo.scenario_id,
          cartography_provider: opciones.proveedorCartografia,
          use_historical_traffic: opciones.usarTraficoHistorico,
          social_cause_budget: opciones.presupuestoSocial || null,
        });
        const [actualizado, explicacion, tablero] = await Promise.all([
          obtenerEscenarioApi(token, escenarioActivo.scenario_id),
          explicarRutasIaApi(token, escenarioActivo.scenario_id),
          obtenerTableroImpactoApi(token, escenarioActivo.scenario_id),
        ]);
        setResultadoOptimizacion(resp);
        setRutasOptimizadas(resp.routes);
        setEscenarioActivo(actualizado);
        setExplicacionRutas(explicacion);
        setTableroImpacto(tablero);
        notificarExito(
          `Gate 3 completado en ${resp.compute_time_seconds} s: ${resp.routes.length} rutas, 100% NOM-087 y Score ${resp.avg_standardization_score}/100.`
        );
      });
    },
    [token, escenarioActivo, ejecutarAccion, notificarExito]
  );

  const moverParadaEnMapa = useCallback(
    async (rutaId, paradaId, nuevaLatitud, nuevaLongitud) => {
      if (!escenarioActivo) {
        return;
      }
      const ruta = rutasOptimizadas.find((item) => item.route_id === rutaId);
      if (!ruta) {
        return;
      }
      const paradasPayload = ruta.stops.map((parada) => ({
        stop_id: parada.stop_id,
        sequence: parada.sequence,
        name: parada.name,
        location:
          parada.stop_id === paradaId
            ? { lat: Number(nuevaLatitud.toFixed(6)), lon: Number(nuevaLongitud.toFixed(6)) }
            : parada.location,
      }));
      await ejecutarAccion(async () => {
        const resp = await ajustarParadasManualApi(
          token,
          escenarioActivo.scenario_id,
          rutaId,
          paradasPayload
        );
        setRutasOptimizadas((previas) =>
          previas.map((item) => (item.route_id === rutaId ? resp.route : item))
        );
        setAdvertenciasAjuste(resp.warnings);
        notificarExito(
          `Parada reubicada en ${rutaId}. Revalidacion en tiempo real: ${resp.warnings.length} advertencias blandas.`
        );
      });
    },
    [token, escenarioActivo, rutasOptimizadas, ejecutarAccion, notificarExito]
  );

  const decidirSobreRuta = useCallback(
    async (rutaId, decision, motivoRechazo, notas) => {
      if (!escenarioActivo) {
        return;
      }
      await ejecutarAccion(async () => {
        const resp = await registrarDecisionRutaApi(
          token,
          escenarioActivo.scenario_id,
          rutaId,
          decision,
          motivoRechazo,
          notas
        );
        const [rutas, tablero] = await Promise.all([
          listarRutasEscenarioApi(token, escenarioActivo.scenario_id),
          obtenerTableroImpactoApi(token, escenarioActivo.scenario_id),
        ]);
        setRutasOptimizadas(rutas);
        setTableroImpacto(tablero);
        notificarExito(
          `Decision ${decision} registrada en ${rutaId}. Adopcion del escenario: ${resp.scenario_adoption_rate_pct}%.`
        );
      });
    },
    [token, escenarioActivo, ejecutarAccion, notificarExito]
  );

  const aprobarEscenarioCompleto = useCallback(
    async (comentarios) => {
      if (!escenarioActivo) {
        return;
      }
      await ejecutarAccion(async () => {
        const aprobado = await aprobarEscenarioApi(token, escenarioActivo.scenario_id, comentarios);
        setEscenarioActivo(aprobado);
        notificarExito('Gate 4 completado: Escenario APROBADO y habilitado para exportacion TaaS.');
      });
    },
    [token, escenarioActivo, ejecutarAccion, notificarExito]
  );

  const cargarTableroImpacto = useCallback(async () => {
    if (!escenarioActivo) {
      return;
    }
    await ejecutarAccion(async () => {
      const tablero = await obtenerTableroImpactoApi(token, escenarioActivo.scenario_id);
      setTableroImpacto(tablero);
    });
  }, [token, escenarioActivo, ejecutarAccion]);

  const descargarArtefacto = useCallback(
    async (tipo, formato = 'json') => {
      if (!escenarioActivo) {
        return;
      }
      await ejecutarAccion(async () => {
        const id = escenarioActivo.scenario_id;
        if (tipo === 'reporte_impacto') {
          const texto = await descargarReporteImpactoApi(token, id, formato);
          descargarArchivoTexto(texto, `reporte_impacto.${formato}`, 'text/plain;charset=utf-8');
          return;
        }
        if (tipo === 'manifiesto') {
          const texto = await descargarManifiestoApi(token, id, formato);
          descargarArchivoTexto(texto, `manifiesto_paradas.${formato}`, 'text/plain;charset=utf-8');
          return;
        }
        if (tipo === 'geojson') {
          const texto = await descargarGeojsonApi(token, id);
          descargarArchivoTexto(texto, 'rutas_geocercas.geojson', 'application/geo+json');
          return;
        }
        const texto = await descargarResumenFlotaApi(token, id, formato);
        descargarArchivoTexto(texto, `resumen_flota.${formato}`, 'text/plain;charset=utf-8');
      });
    },
    [token, escenarioActivo, ejecutarAccion]
  );

  const publicarEnEcosistemaTaas = useCallback(
    async (sistemasDestino) => {
      if (!escenarioActivo) {
        return;
      }
      await ejecutarAccion(async () => {
        const resp = await publicarTaasApi(token, escenarioActivo.scenario_id, sistemasDestino);
        const actualizado = await obtenerEscenarioApi(token, escenarioActivo.scenario_id);
        setResultadoPublicacion(resp);
        setEscenarioActivo(actualizado);
        notificarExito(
          `Gate 5 completado: escenario publicado en ${resp.dispatches.length} sistemas TRAXION.`
        );
      });
    },
    [token, escenarioActivo, ejecutarAccion, notificarExito]
  );

  const cargarGobernanza = useCallback(
    async ({ soloEscenarioActivo = false } = {}) => {
      if (!token) {
        return;
      }
      await ejecutarAccion(async () => {
        const filtroEscenario = soloEscenarioActivo ? escenarioActivo?.scenario_id : null;
        const [logs, kpis] = await Promise.all([
          consultarBitacoraApi(token, filtroEscenario || null),
          consultarKpisServicioApi(token),
        ]);
        setBitacoraAuditoria(logs);
        setKpisServicio(kpis);
      });
    },
    [token, escenarioActivo, ejecutarAccion]
  );

  return {
    etapaActiva,
    setEtapaActiva,
    escenarios,
    escenarioActivo,
    plantillas,
    resultadoDemanda,
    asignacionPlantilla,
    auditoriaAsIs,
    reglasIa,
    ultimaRespuestaParseo,
    resultadoOptimizacion,
    rutasOptimizadas,
    explicacionRutas,
    advertenciasAjuste,
    tableroImpacto,
    resultadoPublicacion,
    bitacoraAuditoria,
    kpisServicio,
    estaCargando,
    notificacion,
    errorOperativo,
    limpiarMensajes: () => {
      setNotificacion(null);
      setErrorOperativo(null);
    },
    seleccionarEscenario,
    crearEscenario,
    cargarDemanda,
    cargarDemoPueblaCompleta,
    descargarErroresCsv,
    asignarPlantilla,
    resolverExcepcionPlantilla,
    ejecutarAuditoriaAsIs,
    enviarReglaCopiloto,
    confirmarReglaIa,
    ejecutarOptimizacionVrp,
    moverParadaEnMapa,
    decidirSobreRuta,
    aprobarEscenarioCompleto,
    cargarTableroImpacto,
    descargarArtefacto,
    publicarEnEcosistemaTaas,
    cargarGobernanza,
  };
}
