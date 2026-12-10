import logging

import numpy as np
from scipy.sparse import spmatrix
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import LabelEncoder

SEMILLA_RED_NEURONAL = 42
NEURONAS_CAPAS_OCULTAS = (128, 64)
MAXIMO_ITERACIONES_ENTRENAMIENTO = 1000

registro = logging.getLogger(__name__)


class RedNeuronalIntenciones:
    def __init__(self) -> None:
        self._modelo = MLPClassifier(
            hidden_layer_sizes=NEURONAS_CAPAS_OCULTAS,
            activation="relu",
            solver="adam",
            max_iter=MAXIMO_ITERACIONES_ENTRENAMIENTO,
            random_state=SEMILLA_RED_NEURONAL,
            alpha=0.0001,
            learning_rate_init=0.01,
        )
        self._codificador = LabelEncoder()
        self._esta_entrenada = False

    def entrenar(self, vectores: spmatrix, etiquetas: list[str]) -> None:
        self._modelo.fit(vectores, self._codificador.fit_transform(etiquetas))
        self._esta_entrenada = True
        registro.info(
            "Red de intenciones entrenada: %d intenciones, %d iteraciones, perdida %.4f",
            len(self._codificador.classes_),
            self._modelo.n_iter_,
            self._modelo.loss_,
        )

    def predecir(self, vector: spmatrix) -> tuple[str, float]:
        if not self._esta_entrenada:
            raise RuntimeError("La red neuronal de intenciones no ha sido entrenada.")
        probabilidades = self._modelo.predict_proba(vector)[0]
        indice_maximo = int(np.argmax(probabilidades))
        intencion = str(self._codificador.inverse_transform([indice_maximo])[0])
        return (intencion, float(probabilidades[indice_maximo]))
