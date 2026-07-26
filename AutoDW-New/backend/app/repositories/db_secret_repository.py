import os


class DbSecretRepository:
    """Persists the symmetric key used to encrypt database passwords."""

    def __init__(self, path: str):
        self._path = path

    def load_or_create(self, key_factory):
        if os.path.exists(self._path):
            with open(self._path, "rb") as handle:
                return handle.read().strip()

        key = key_factory()
        directory = os.path.dirname(self._path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(self._path, "wb") as handle:
            handle.write(key)
        return key
