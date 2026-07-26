class DbPasswordService:
    def __init__(self, secret_repository):
        self._secret_repository = secret_repository
        self._cipher = None

    def _get_cipher(self):
        if self._cipher is not None:
            return self._cipher
        try:
            from cryptography.fernet import Fernet
        except ImportError as exc:
            raise RuntimeError("缺少密码加密依赖 cryptography") from exc

        key = self._secret_repository.load_or_create(Fernet.generate_key)
        self._cipher = Fernet(key)
        return self._cipher

    def encrypt(self, password: str) -> str:
        if not password:
            return ""
        return self._get_cipher().encrypt(password.encode("utf-8")).decode("utf-8")

    def decrypt(self, encrypted_password: str) -> str:
        if not encrypted_password:
            return ""
        return self._get_cipher().decrypt(encrypted_password.encode("utf-8")).decode("utf-8")
