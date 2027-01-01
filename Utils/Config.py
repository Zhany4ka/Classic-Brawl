from Utils.Settings import create_config, load_settings


class Config:
    """Backwards-compatible facade over :mod:`Utils.Settings`."""

    @staticmethod
    def create_config(path=None, overwrite=False):
        return create_config(path, overwrite=overwrite)

    @staticmethod
    def GetValue():
        return load_settings()
