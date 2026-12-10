import { Component } from 'react';

/**
 * Evita la pantalla en blanco ante un error de render o de carga de un modulo diferido
 * (p. ej. un chunk obsoleto tras publicar una nueva version).
 */
export default class LimiteErrores extends Component {
  state = { huboError: false };

  static getDerivedStateFromError() {
    return { huboError: true };
  }

  componentDidCatch(error) {
    console.error('Error de renderizado en TraxCopilot:', error);
  }

  render() {
    if (!this.state.huboError) {
      return this.props.children;
    }
    return (
      <div className="tarjeta limite-errores" role="alert">
        <h2>No se pudo mostrar esta seccion</h2>
        <p className="subtitulo-seccion">
          Ocurrio un error inesperado, posiblemente por una version nueva publicada. Recarga la
          pagina para continuar.
        </p>
        <button
          type="button"
          className="boton boton-primario"
          onClick={() => window.location.reload()}
        >
          Recargar pagina
        </button>
      </div>
    );
  }
}
