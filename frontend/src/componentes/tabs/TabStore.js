import { useStore } from 'zustand';
import { createStore } from 'zustand/vanilla';

/**
 * Almacen de estado de las pestanas. Solo conoce cual esta activa.
 * Es una fabrica para que cada TabTemplate tenga su propia instancia y pueda reutilizarse.
 */
export function crearTabStore(idInicial) {
  return createStore((set) => ({
    idActiva: idInicial,
    seleccionar: (id) => set({ idActiva: id }),
  }));
}

export function useTabStore(store, selector) {
  return useStore(store, selector);
}
