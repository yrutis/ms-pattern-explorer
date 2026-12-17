"""Training of the self-organizing map with MiniSom."""

import numpy as np
from minisom import MiniSom

# seed of the order in which the SOM sees the sequences
SHUFFLE_SEED = 0


class TrainSom(object):
    """Trains a MiniSom self-organizing map on the normalized sequences."""

    def __init__(self, config, model, data):
        self.config = config
        self.data = data
        self.shuffled_data = None
        if model == "som":
            self.som = MiniSom(
                config.training.som_shape_0,
                config.training.som_shape_1,
                data.shape[1],
                learning_rate=config.training.learning_rate,
                neighborhood_function=config.training.neighborhood_function,
                random_seed=config.training.random_seed,
            )

    def train_som(self):
        """Train the SOM: PCA initialization, then batch training on the sequences in a fixed shuffled order."""
        # shuffle the data, with a generator of its own: the same order every time, also with parallel requests
        self.shuffled_data = np.random.RandomState(SHUFFLE_SEED).permutation(self.data)

        # init weights with pca algo
        self.som.pca_weights_init(self.shuffled_data)

        # train
        self.som.train_batch(self.shuffled_data, self.config.training.training_iterations, verbose=False)
