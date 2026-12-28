class Registry:
    def __init__(self):
        self._registry = {}
        self._field_registry = {}

    def register(self, cls):
        from .types import DjangoObjectType

        assert issubclass(
            cls, DjangoObjectType
        ), f'Only DjangoObjectTypes can be registered, received "{cls.__name__}"'
        assert cls._meta.registry == self, "Registry for a Model have to match."
        # assert self.get_type_for_model(cls._meta.model) == cls, (
        #     'Multiple DjangoObjectTypes registered for "{}"'.format(cls._meta.model)
        # )
        if not getattr(cls._meta, "skip_registry", False):
            self._registry[cls._meta.model] = cls

    def get_type_for_model(self, model):
        return self._registry.get(model)

    def register_converted_field(
        self, field, converted, convert_choices_to_enum=False
    ):
        self._field_registry[(field, convert_choices_to_enum)] = converted

    def get_converted_field(self, field, convert_choices_to_enum=False):
        return self._field_registry.get((field, convert_choices_to_enum))


registry = None


def get_global_registry():
    global registry
    if not registry:
        registry = Registry()
    return registry


def reset_global_registry():
    global registry
    registry = None
