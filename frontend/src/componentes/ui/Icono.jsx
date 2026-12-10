// Iconos Feather (MIT) copiados de assets/feather. Se pintan con mascara CSS para heredar
// currentColor sin inyectar HTML.
const URLS_ICONOS = import.meta.glob('../../assets/iconos/*.svg', {
  query: '?url',
  import: 'default',
  eager: true,
});

const ICONOS = Object.fromEntries(
  Object.entries(URLS_ICONOS).map(([ruta, url]) => [ruta.split('/').pop().replace('.svg', ''), url])
);

export default function Icono({ nombre, tamano = 16, className = '' }) {
  const url = ICONOS[nombre];
  if (!url) {
    return null;
  }
  return (
    <span
      className={`icono ${className}`}
      aria-hidden="true"
      style={{
        width: tamano,
        height: tamano,
        maskImage: `url("${url}")`,
        WebkitMaskImage: `url("${url}")`,
      }}
    />
  );
}
