import inspect
from typing import Optional, Type, TypeVar, Union, Callable, List

import rich.repr

from asts.qafny.definitions import T, V
from parsers.qafny.utils import hasmembervariable


class qafny:
    '''qafny namespace'''
    class auto:
        '''auto namespace'''

        # A class decorator that generates the required methods for rich.repr
        def rich_repr(cls: Optional[Type[TypeVar("T")]]) -> Union[Type[TypeVar("T")], Callable[[Type[TypeVar("T")]], Type[TypeVar("T")]]]:
            '''
            Class decorator to create __repr__ from __rich_repr__.
            Copied from https://github.com/Textualize/rich/blob/master/rich/repr.py
            '''
            def do_replace(cls: Type[TypeVar("T")]) -> Type[TypeVar("T")]:
                '''Actual function that replaces the member functions of a class, could be returned as a partial from rich_repr'''
                def auto_repr(self: TypeVar("T")) -> str:
                    '''Create repr string from __rich_repr__'''
                    repr_str: List[str] = []
                    append = repr_str.append
                    for arg in self.__rich_repr__():  # type: ignore[attr-defined]
                        if isinstance(arg, tuple):
                            if len(arg) == 1:
                                append(repr(arg[0]))
                            else:
                                key, value, *default = arg
                                if key is None:
                                    append(repr(value))
                                else:
                                    if default and default[0] == value:
                                        continue
                                    append(f"{key}={value!r}")
                        else:
                            append(repr(arg))
                    return f"{self.__class__.__name__}({', '.join(repr_str)})"

                def auto_rich_repr(self: Type[TypeVar("T")]) -> rich.repr.Result:
                    '''Auto generate __rich_rep__ from signature of __init__'''
                    try:
                        signature = inspect.signature(self.__init__)
                        for name, param in signature.parameters.items():
                            if param.kind == param.POSITIONAL_ONLY:
                                if hasmembervariable(self, name):
                                    yield getattr(self, name)
                                elif hasmembervariable(self, '_' + name):
                                    yield getattr(self, '_' + name)
                            elif param.kind in (
                                param.POSITIONAL_OR_KEYWORD,
                                param.KEYWORD_ONLY,
                            ):
                                if param.default is param.empty:
                                    if hasmembervariable(self, param.name):
                                        yield getattr(self, param.name)
                                    elif hasmembervariable(self, '_' + param.name):
                                        yield getattr(self, '_' + param.name)
                                else:
                                    if hasmembervariable(self, param.name):
                                        yield param.name, getattr(self, param.name), param.default
                                    elif hasmembervariable(self, '_' + param.name):
                                        yield param.name, getattr(self, '_' + param.name), param.default
                    except Exception as error:
                        raise ValueError(
                            f"Failed to auto generate __rich_repr__; {error}"
                        ) from None
                if not hasattr(cls, "__rich_repr__"):
                    auto_rich_repr.__doc__ = "Build a rich repr"
                    cls.__rich_repr__ = auto_rich_repr  # type: ignore[assignment]
                if not hasattr(cls, "__repr__"):
                    auto_repr.__doc__ = "Return repr(self)"
                    cls.__repr__ = auto_repr  # type: ignore[assignment]
                return cls
            if cls is None:
                return partial(do_replace)
            else:
                return do_replace(cls)

        # A decorator to mark certain values as unnecessary for the auto-equality decorator
        def equality_ignore(*args: str) -> Union[Type[T], Callable[[Type[T]], Type[T]]]:
            # collect all arguments into an array
            ignored_cases = args

            def _equality_ignore(cls: Optional[Type[T]]) -> Union[Type[T], Callable[[Type[T]], Type[T]]]:
                def do_insert(cls: Type[T]) -> Type[T]:
                    '''The actual function that inserts information on the class'''
                    if not hasattr(cls, '__EQ_IGNORE_MEMBERS_oGiHKHnSCvOLx50N__'):
                        cls.__EQ_IGNORE_MEMBERS_oGiHKHnSCvOLx50N__ = ignored_cases
                    else:
                        cls.__EQ_IGNORE_MEMBERS_oGiHKHnSCvOLx50N__.append(ignored_cases)

                    return cls

                if cls is None:
                    return partial(do_insert)
                else:
                    return do_insert(cls)

            return _equality_ignore


        # A decorator that generates __eq__ and __ne__
        def equality(cls: Optional[Type[T]]) -> Union[Type[T], Callable[[Type[T]], Type[T]]]:
            '''Generates an equality (__eq__) member function for custom AST types'''
            def do_replace(cls: Type[T]) -> Type[T]:
                '''The actual function that interacts with the type to update its methods'''

                def eq(self: T, other: V) -> bool:
                    if not isinstance(other, self.__class__):
                        # classes differ
                        return False

                    # go through every property (unless marked with skip (i.e. source location information))
                    try:
                        def is_acceptable_member_variable(obj: T, name: str):
                            # check if this obj has member variables marked as ignored
                            if hasattr(obj, '__EQ_IGNORE_MEMBERS_oGiHKHnSCvOLx50N__') and name in obj.__EQ_IGNORE_MEMBERS_oGiHKHnSCvOLx50N__:
                                return False
                            return not callable(getattr(obj, name)) and not (name.startswith('__') and name.endswith('__'))

                        members = [attr for attr in dir(self) if is_acceptable_member_variable(self, attr)]
                        for member in members:
                            if not (getattr(self, member) == getattr(other, member)):
                                return False

                    except Exception as error:
                        raise ValueError(f'Failed to auto generate __eq__; {error}') from None

                    return True

                def ne(self: T, other: V) -> bool:
                    return not (self == other)

                eq.__doc__ = 'Check equality between two objects.'
                cls.__eq__ = eq # type: ignore[attr-defined]

                ne.__doc__ = 'Check inequality between two objects'
                cls.__ne__ = ne # type: ignore[attr-defined]

                return cls

            if cls is None:
                return partial(do_replace)
            else:
                return do_replace(cls)
