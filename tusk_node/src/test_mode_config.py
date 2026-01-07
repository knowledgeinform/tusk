# ----------------- Configuring Test Mode ------------------------*


class TestConfig:

    def __new__(cls):
        if not hasattr(cls, "instance"):
            cls.instance = super(TestConfig, cls).__new__(cls)
        return cls.instance

    def __init__(self) -> None:
        if not hasattr(self, "initialized"):
            self._test_mode = False
            self.log_prefix = "<red>TEST_MODE: </red>"

            self.initialized = True

    def set_test(self, test: bool = False):
        self._test_mode = test

    def get_test(self) -> bool:
        return self._test_mode


test_config = TestConfig()
